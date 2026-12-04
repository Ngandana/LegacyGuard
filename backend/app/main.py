"""FastAPI backend: the interface from design Section 3.2.3."""
import logging
import threading
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session, sessionmaker

from . import audit, config, orchestrator
from .db import SessionLocal, get_db, init_db
from .models import AuditLogEntry, Finding, Repository, Scan, User

log = logging.getLogger("legacyguard")


def iso(ts) -> str:
    """UTC ISO-8601 with an explicit offset. SQLite drops tzinfo, and a bare timestamp reads as local time in JS."""
    return ts.isoformat() + ("Z" if ts.tzinfo is None else "")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    with SessionLocal() as db:
        orchestrator.mark_interrupted(db)
    yield


app = FastAPI(title="LegacyGuard", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"])


def current_user(x_user_id: int = Header(...), db: Session = Depends(get_db)) -> User:
    user = db.get(User, x_user_id)
    if not user:
        raise HTTPException(401, "unknown user")
    return user


class ScanIn(BaseModel):
    repo_path: str
    background: bool = False  # True: return at once and let the client follow GET /scans/{id}


class DecisionIn(BaseModel):
    decision: Literal["approve", "reject", "request_changes"]
    feedback: str = ""


def finding_out(f: Finding, detail: bool = False) -> dict:
    last = f.fixes[-1] if f.fixes else None
    out = {"id": f.finding_id, "cwe_id": f.cwe_id, "cwe_name": f.cwe.name, "severity": f.severity,
           "file_path": f.file_path, "line_number": f.line_number, "status": f.status,
           "verification": last.verification_result if last else None}
    if detail:
        out.update(snippet=f.snippet, attempts=[
            {"attempt": x.attempt_number, "explanation": x.explanation, "popia_flag": x.popia_flag,
             "patch_diff": x.patch_diff, "branch": x.branch, "verification": x.verification_result}
            for x in f.fixes])
        out["latest"] = out["attempts"][-1] if out["attempts"] else None
    return out


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/users")
def users(db: Session = Depends(get_db)):
    return [{"id": u.user_id, "name": u.name, "role": u.role} for u in db.query(User).all()]


@app.post("/scans")
def trigger_scan(body: ScanIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    try:
        if not body.background:
            scan = orchestrator.run_scan(db, user, body.repo_path)
            return {"scan_id": scan.scan_id, "status": scan.status, "findings": len(scan.findings)}
        scan, root = orchestrator.start_scan(db, user, body.repo_path)
    except orchestrator.Forbidden as e:
        raise HTTPException(403, str(e))
    except orchestrator.Conflict as e:
        raise HTTPException(409, str(e))

    # The worker gets its own session on the same engine (also correct under test overrides).
    factory = sessionmaker(bind=db.get_bind(), expire_on_commit=False)
    scan_id = scan.scan_id

    def work():
        with factory() as wdb:
            try:
                orchestrator.execute_scan(wdb, wdb.get(Scan, scan_id), root)
            except Exception:  # already recorded as scan_failed in the audit log
                log.exception("background scan %s failed", scan_id)

    threading.Thread(target=work, name=f"scan-{scan_id}", daemon=True).start()
    return {"scan_id": scan_id, "status": "running", "findings": 0}


def scan_out(scan: Scan, db: Session) -> dict:
    progress = orchestrator.PROGRESS.get(scan.scan_id, {})
    repo = db.get(Repository, scan.repo_id)
    return {"scan_id": scan.scan_id, "status": scan.status, "repo": repo.name if repo else None,
            "started_at": iso(scan.started_at), "findings": len(scan.findings),
            "stage": progress.get("stage", scan.status), "total": progress.get("total", len(scan.findings)),
            "done": progress.get("done", len(scan.findings)), "current": progress.get("current"),
            "error": progress.get("error")}


@app.get("/scans")
def list_scans(limit: int = 10, _: User = Depends(current_user), db: Session = Depends(get_db)):
    scans = db.query(Scan).order_by(Scan.scan_id.desc()).limit(min(max(limit, 1), 100)).all()
    return [scan_out(s, db) for s in scans]


@app.get("/scans/{scan_id}")
def get_scan(scan_id: int, _: User = Depends(current_user), db: Session = Depends(get_db)):
    scan = db.get(Scan, scan_id)
    if not scan:
        raise HTTPException(404, "scan not found")
    return scan_out(scan, db)


@app.get("/activity")
def activity(after: int = 0, limit: int = 30, _: User = Depends(current_user), db: Session = Depends(get_db)):
    """Newest audit entries across every finding: the console's live feed. `after` returns only newer ones."""
    rows = db.query(AuditLogEntry).filter(AuditLogEntry.log_id > after)         .order_by(AuditLogEntry.log_id.desc()).limit(min(max(limit, 1), 200)).all()
    return [{"log_id": r.log_id, "timestamp": iso(r.timestamp), "action": r.action, "detail": r.detail,
             "actor": r.actor, "finding_id": r.finding_id} for r in rows]


@app.get("/findings")
def list_findings(status: str | None = None, _: User = Depends(current_user), db: Session = Depends(get_db)):
    q = db.query(Finding)
    if status:
        q = q.filter(Finding.status == ("awaiting_review" if status == "pending" else status))
    return [finding_out(f) for f in q.order_by(Finding.finding_id).all()]


ROOT_CAUSES = {
    "lg-controller-no-authz": "No authorization layer on the web API (one design gap, many endpoints)",
    "lg-plaintext-password-lookup": "Passwords stored and compared in plaintext",
    "lg-config-secret": "Secrets committed in configuration files",
    "lg-hardcoded-credential": "Credentials hard-coded in source",
    "lg-weak-password-storage": "Weak password hashing",
    "lg-sql-injection": "SQL built by string concatenation",
    "lg-missing-authz": "Sensitive endpoint without an authorization check",
}


@app.get("/findings/groups")
def finding_groups(_: User = Depends(current_user), db: Session = Depends(get_db)):
    """Reviewer-fatigue mitigation: one entry per root cause instead of one per occurrence."""
    groups: dict[str, dict] = {}
    for f in db.query(Finding).order_by(Finding.finding_id):
        g = groups.setdefault(f.rule_id, {"rule_id": f.rule_id, "cwe_id": f.cwe_id,
                                           "root_cause": ROOT_CAUSES.get(f.rule_id, f.rule_id), "severity": f.severity,
                                           "count": 0, "verified_fixes": 0, "locations": [], "finding_ids": []})
        g["count"] += 1
        g["verified_fixes"] += bool(f.fixes and f.fixes[-1].verification_result == "resolved")
        g["locations"].append(f"{f.file_path}:{f.line_number}")
        g["finding_ids"].append(f.finding_id)
    return sorted(groups.values(), key=lambda g: (g["severity"] != "High", -g["count"]))


@app.get("/findings/{finding_id}")
def get_finding(finding_id: int, _: User = Depends(current_user), db: Session = Depends(get_db)):
    f = db.get(Finding, finding_id)
    if not f:
        raise HTTPException(404, "finding not found")
    return finding_out(f, detail=True)


@app.post("/findings/{finding_id}/decision")
def decide(finding_id: int, body: DecisionIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    try:
        f = orchestrator.decide(db, finding_id, user, body.decision, body.feedback)
    except orchestrator.Forbidden as e:
        raise HTTPException(403, str(e))
    except LookupError as e:
        raise HTTPException(404, str(e))
    except orchestrator.Conflict as e:
        raise HTTPException(409, str(e))
    return finding_out(f, detail=True)


@app.get("/audit/verify")
def verify(_: User = Depends(current_user), db: Session = Depends(get_db)):
    return audit.verify_chain(db)


@app.get("/audit/{finding_id}")
def get_audit(finding_id: int, _: User = Depends(current_user), db: Session = Depends(get_db)):
    f = db.get(Finding, finding_id)
    if not f:
        raise HTTPException(404, "finding not found")
    scan_entry = (AuditLogEntry.entity_type == "scan") & (AuditLogEntry.entity_id == f.scan_id)
    rows = db.query(AuditLogEntry).filter((AuditLogEntry.finding_id == finding_id) | scan_entry) \
        .order_by(AuditLogEntry.log_id).all()
    return [{"log_id": r.log_id, "timestamp": iso(r.timestamp), "action": r.action, "detail": r.detail,
             "actor": r.actor} for r in rows]
