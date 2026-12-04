# LegacyGuard — Testing & Demo Guide

A practical guide for running the system yourself, checking that it works, and
demonstrating it to someone else.

Everything below was run end-to-end on 12 November 2026 and produced the results
quoted in the "what you should see" boxes.

---

## 1. One-time setup

You only do this once. If you have already run the project, skip to section 2.

```powershell
# From the project root: C:\Users\USER-PC\OneDrive\projects\legacyguard

# Backend dependencies
cd backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt

# Frontend dependencies
cd ..\frontend
npm install
cd ..
```

**If PowerShell blocks `npm`** with a "running scripts is disabled" error, run this
once and then try again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

---

## 2. Running the system

From the **project root** (not from `backend\`):

```powershell
.\run.ps1
```

That one command does three things:

1. Points LegacyGuard at the cloned target repo.
2. Opens a second PowerShell window running the dashboard (`npm run dev`).
3. Starts the API in the current window.

Then open **http://localhost:5173**.

The window prints the path you need to paste into the dashboard. It is:

```
C:\Users\USER-PC\OneDrive\projects\legacyguard\targets\african-arts-craft
```

To stop everything, press `Ctrl+C` in the API window and close the dashboard window.

> **Common mistake:** running `.\run.ps1` from inside `backend\` gives
> "not recognized". Type `cd ..` first.

---

## 3. Testing it yourself

### 3.1 The automated test suite

```powershell
cd backend
.\.venv\Scripts\python -m pytest -q
```

**What you should see:** `12 passed`.

The 12 tests cover detection, staging, the merge path, the audit chain, path-scope
enforcement and role-based access control.

For the coverage figures quoted in the report:

```powershell
.\.venv\Scripts\python -m pytest --cov=app --cov-report=term-missing
```

> If tests fail with a branch-name error, close and reopen PowerShell. An older
> version of `run.ps1` left a setting behind in the shell; the current one cleans
> up after itself, but an already-open window may still be holding the old value.

### 3.2 Testing the API directly

With the system running (section 2), these commands check each part. The
`X-User-Id` header is how the prototype identifies the actor: **1 = developer,
2 = reviewer**.

```powershell
# Is the API alive?
curl http://localhost:8000/health

# Who is seeded?
curl -H "X-User-Id: 1" http://localhost:8000/users

# Is the audit log intact?
curl -H "X-User-Id: 2" http://localhost:8000/audit/verify
```

**What you should see:** `{"ok":true}`, the two users, and
`{"valid":true,"entries":...}`.

You can also open **http://localhost:8000/docs** for the interactive API browser —
useful as a fallback if the dashboard misbehaves during a demo.

### 3.3 Proving that access control works

This is worth testing because it is a claim the report makes. Try to approve a fix
**as the developer** (user 1) instead of the reviewer:

```powershell
curl -X POST http://localhost:8000/findings/3/decision `
  -H "X-User-Id: 1" -H "Content-Type: application/json" `
  -d '{\"decision\":\"approve\",\"feedback\":\"\"}'
```

**What you should see:** `403 Forbidden`. Only a reviewer can decide.

### 3.4 Proving the audit log cannot be edited

Each audit entry stores the hash of the entry before it. Change any row in
`backend\legacyguard.db` with a SQLite editor, then call `/audit/verify` again — it
will return `{"valid": false, "broken_at": <id>}` and the dashboard's top-bar badge
turns red. Delete the database afterwards to start clean.

---

## 4. Demonstrating the system (the 2-minute demo)

Your Teams slot is about 10 minutes: 5 to 7 minutes to present and demo, then 3 minutes
of questions. The live demo is only about 2 minutes of that, so keep it to the path
below. The full word-for-word script is in `LegacyGuard_Presenter_Guide_v2.docx`.

### Before you start

- [ ] **Reset the target repo** (a previous merge is still in it otherwise):
      ```powershell
      cd targets\african-arts-craft
      git reset --hard b529997
      git branch | Select-String "fix/" | ForEach-Object { git branch -D $_.ToString().Trim() }
      cd ..\..
      ```
- [ ] **Start fresh.** Stop `run.ps1`, delete `backend\legacyguard.db`, start it again,
      so the dashboard opens empty and the scan is live.
- [ ] **Do not start Ollama.** A scan takes about 3 seconds without it and about
      2.5 minutes with it.
- [ ] **Teams:** test camera, microphone and screen share. Share your whole screen so
      you can switch between the slides and the dashboard.
- [ ] **Backup:** slides 8 and 9 are real screenshots. Also record the demo once
      (Win+Alt+R) in case the live demo fails.
- [ ] Zoom the browser to about 110% so the code is readable on a shared screen.

### The demo path (about 2 minutes)

1. **Scan.** Paste the path, click **Trigger scan**. About 3 seconds. Result: 20 findings.
2. **Root causes.** Click the **Root causes** tab: 20 findings, only 3 causes.
3. **A fixed finding.** Back on **Findings**, open the *Use of Hard-coded Credentials*
   finding in `application.properties`. Point at: the explanation, the diff, the green
   tick ("Re-scan passed"). The secret value is hidden.
4. **Approve & merge** as Reviewer. The status becomes *Merged*.
5. **Audit trail.** Click **View audit trail for this finding**. The top-bar badge says
   the chain is intact.
6. **An escalated finding.** Open a *Missing Authorization* finding: "No automated fix
   was produced", and Approve stays disabled. Say: this is a design decision for a person.

### If the demo breaks

Do not debug in front of the assessor. Say *"Let me show the same screen from my
rehearsal"*, go to slides 8 and 9, then continue with the results slide. You can also
open **http://localhost:8000/docs** to show the same data.

---

## 5. Things worth knowing

**Share a specific finding.** The URL carries the selection, so
`http://localhost:5173/?finding=3` opens straight to that finding — useful for
sending a colleague or an assessor to the exact case you mean.

**Keyboard shortcuts.** Press `?` in the dashboard for the full list. The useful
ones in a demo are `j` / `k` to move between findings and `t` to toggle the audit
trail.

**Dark mode.** Press `d`, or use the toggle in the top bar. The dashboard follows
your operating system's setting by default. Light mode usually projects better.

**Approving changes your local clone, not GitHub.** The merge goes into
`targets\african-arts-craft` on your machine. Nothing is pushed anywhere. That is
why the reset in section 4 is needed before each run.

**The LLM is optional.** Set these before `run.ps1` to use the local model:

```powershell
$env:LLM_BASE_URL="http://localhost:11434/v1"
$env:LLM_MODEL="qwen2.5-coder:7b"
```

Without them the system uses template explanations and fixes, which is what the
timings in the report are based on.
