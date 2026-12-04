r"""Builds the CPT580S Final / Technical Report on the official FinalReport_Template.docx.

Run from the repository root:  backend\.venv\Scripts\python docs\build_final_report.py
The template's cover page, headings, guidance lines and tables are kept; every placeholder is replaced.
Afterwards open the file in Word and update the table of contents (References > Update Table).
"""
import copy
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "FinalReport_Template.docx"
import os
OUT = Path(os.environ.get("REPORT_OUT", HERE / "220193894_Ngandana_FinalReport.docx"))
EV = HERE / "evidence"

NAVY, H3_COLOR, GREY, LINE, LABEL = "1F3864", "1F4D78", "595959", "BFBFBF", "F2F2F2"
FONT = "Arial"
W_CM = 16.5  # template table width (9360 dxa)

doc = Document(TEMPLATE)
body = doc.element.body

# ---------------------------------------------------------------- document-wide defaults (Arial, 11 pt)
styles_el = doc.styles.element
dd = styles_el.find(qn("w:docDefaults"))
rpd = dd.find(qn("w:rPrDefault"))
rpr = OxmlElement("w:rPr")
fonts = OxmlElement("w:rFonts")
for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
    fonts.set(qn(a), FONT)
sz = OxmlElement("w:sz")
sz.set(qn("w:val"), "22")
szcs = OxmlElement("w:szCs")
szcs.set(qn("w:val"), "22")
rpr.extend([fonts, sz, szcs])
rpd.append(rpr)
ppd = dd.find(qn("w:pPrDefault"))
ppr = OxmlElement("w:pPr")
sp = OxmlElement("w:spacing")
sp.set(qn("w:after"), "120")
sp.set(qn("w:line"), "264")
sp.set(qn("w:lineRule"), "auto")
ppr.append(sp)
ppd.append(ppr)

# Heading styles need outline levels for the table of contents.
for sid, lvl in (("Heading1", 0), ("Heading2", 1), ("Heading3", 2)):
    st = styles_el.find(f'.//w:style[@w:styleId="{sid}"]', {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"})
    p = st.find(qn("w:pPr"))
    if p is None:
        p = OxmlElement("w:pPr")
        st.insert(3, p)
    kn = OxmlElement("w:keepNext")
    ol = OxmlElement("w:outlineLvl")
    ol.set(qn("w:val"), str(lvl))
    p.append(kn)
    p.append(ol)

# ---------------------------------------------------------------- numbering: a fresh decimal list per use
numbering = doc.part.numbering_part.element
_abs_id = [100]


def new_numbered_list() -> str:
    _abs_id[0] += 1
    aid = str(_abs_id[0])
    a = OxmlElement("w:abstractNum")
    a.set(qn("w:abstractNumId"), aid)
    lvl = OxmlElement("w:lvl")
    lvl.set(qn("w:ilvl"), "0")
    for tag, val in (("w:start", "1"), ("w:numFmt", "decimal"), ("w:lvlText", "%1."), ("w:lvlJc", "left")):
        e = OxmlElement(tag)
        e.set(qn("w:val"), val)
        lvl.append(e)
    lp = OxmlElement("w:pPr")
    ind = OxmlElement("w:ind")
    ind.set(qn("w:left"), "720")
    ind.set(qn("w:hanging"), "360")
    lp.append(ind)
    lvl.append(lp)
    a.append(lvl)
    first_num = numbering.find(qn("w:num"))
    first_num.addprevious(a)
    n = OxmlElement("w:num")
    n.set(qn("w:numId"), aid)
    ai = OxmlElement("w:abstractNumId")
    ai.set(qn("w:val"), aid)
    n.append(ai)
    numbering.append(n)
    return aid


# ---------------------------------------------------------------- insertion cursor
class Cursor:
    """New content is created at the end of the body and moved before `anchor`."""

    def __init__(self, anchor):
        self.anchor = anchor

    def _place(self, el):
        self.anchor.addprevious(el)
        return el


cur: Cursor | None = None


def find_para(startswith: str):
    for p in doc.paragraphs:
        if p.text.strip().startswith(startswith):
            return p
    raise KeyError(startswith)


def replace_placeholder(startswith: str) -> Cursor:
    p = find_para(startswith)
    c = Cursor(p._p)
    return c


def drop(p):
    p._p.getparent().remove(p._p)


def run(p, text, bold=None, italic=None, size=None, color=None, font=None, sup=False):
    r = p.add_run(text)
    if bold is not None:
        r.bold = bold
    if italic is not None:
        r.italic = italic
    if size:
        r.font.size = Pt(size)
    if color:
        r.font.color.rgb = RGBColor.from_string(color)
    if font:
        r.font.name = font
        r._element.rPr.rFonts.set(qn("w:eastAsia"), font)
    if sup:
        r.font.superscript = True
    return r


def rich(p, text, size=None):
    """Very small markup: **bold** and *italic* spans."""
    import re
    for part in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text):
        if not part:
            continue
        if part.startswith("**"):
            run(p, part[2:-2], bold=True, size=size)
        elif part.startswith("*"):
            run(p, part[1:-1], italic=True, size=size)
        else:
            run(p, part, size=size)


def P(text="", align="j", after=None, size=None, keep=False, before=None):
    p = doc.add_paragraph()
    cur._place(p._p)
    rich(p, text, size=size)
    if align == "j":
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    elif align == "c":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if after is not None:
        p.paragraph_format.space_after = Pt(after)
    if before is not None:
        p.paragraph_format.space_before = Pt(before)
    if keep:
        p.paragraph_format.keep_with_next = True
    return p


def H3(text):
    p = doc.add_paragraph()
    cur._place(p._p)
    ps = OxmlElement("w:pStyle")
    ps.set(qn("w:val"), "Heading3")  # set by id: python-docx's name lookup misses this template's capitalised names
    p._p.get_or_add_pPr().insert(0, ps)
    run(p, text, bold=True, size=11.5, color=H3_COLOR)
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    return p


def _list_para(num_id, text):
    p = doc.add_paragraph()
    cur._place(p._p)
    pPr = p._p.get_or_add_pPr()
    numPr = OxmlElement("w:numPr")
    il = OxmlElement("w:ilvl")
    il.set(qn("w:val"), "0")
    ni = OxmlElement("w:numId")
    ni.set(qn("w:val"), str(num_id))
    numPr.extend([il, ni])
    pPr.append(numPr)
    rich(p, text)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(3)
    return p


def bullets(items):
    for t in items:
        _list_para(1, t)
    cur_space()


def numbered(items):
    nid = new_numbered_list()
    for t in items:
        _list_para(nid, t)
    cur_space()


def cur_space():
    p = doc.add_paragraph()
    cur._place(p._p)
    p.paragraph_format.space_after = Pt(2)


def caption(text):
    p = P(text, align="c", after=10, size=9)
    for r in p.runs:
        r.italic = True
        r.font.color.rgb = RGBColor.from_string(GREY)
    return p


def _shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear")
    sh.set(qn("w:color"), "auto")
    sh.set(qn("w:fill"), fill)
    tcPr.append(sh)


def _table_props(t):
    tblPr = t._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), "4")
        e.set(qn("w:color"), LINE)
        b.append(e)
    tblPr.append(b)
    m = OxmlElement("w:tblCellMar")
    for side, v in (("top", 60), ("left", 100), ("bottom", 60), ("right", 100)):
        e = OxmlElement(f"w:{side}")
        e.set(qn("w:w"), str(v))
        e.set(qn("w:type"), "dxa")
        m.append(e)
    tblPr.append(m)


def _cell_text(cell, text, size, bold=None, color=None):
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        if i:
            p = cell.add_paragraph()
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
        if bold or color:
            run(p, ln, bold=bold, size=size, color=color)
        else:
            rich(p, ln, size=size)


def table(header, rows, widths, size=9, label_col=False, bold_last=False):
    t = doc.add_table(rows=1, cols=len(header))
    cur._place(t._tbl)
    t.autofit = False
    _table_props(t)
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]
        _shade(c, NAVY)
        _cell_text(c, h, size, bold=True, color="FFFFFF")
    trPr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader")
    th.set(qn("w:val"), "true")
    trPr.append(th)
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        t.rows[-1]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for i, v in enumerate(row):
            last = bold_last and ri == len(rows) - 1
            _cell_text(cells[i], v, size, bold=True if (last or (label_col and i == 0)) else None)
            if label_col and i == 0:
                _shade(cells[i], LABEL)
    for row in t.rows:
        for i, w in enumerate(widths):
            row.cells[i].width = Cm(w)
    return t


def figure(path, width_cm, cap):
    p = doc.add_paragraph()
    cur._place(p._p)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(str(path), width=Cm(width_cm))
    caption(cap)


def formula(text):
    p = P("", align="c", after=8)
    run(p, text, size=9.5, font="Consolas")


def fill_template_table(t, rows, size=9):
    """Replace a template table's placeholder rows with real rows, copying the template's row formatting."""
    proto = t.rows[1]._tr
    for tr in list(t._tbl.tr_lst[1:]):
        t._tbl.remove(tr)
    for row in rows:
        tr = copy.deepcopy(proto)
        t._tbl.append(tr)
        from docx.table import _Row
        r = _Row(tr, t)
        for i, v in enumerate(row):
            cell = r.cells[i]
            for p in cell.paragraphs[1:]:
                p._p.getparent().remove(p._p)
            p0 = cell.paragraphs[0]
            for rr in list(p0.runs):
                rr._r.getparent().remove(rr._r)
            _cell_text(cell, v, size)


def set_cell(cell, text, size=10):
    p = cell.paragraphs[0]
    for rr in list(p.runs):
        rr._r.getparent().remove(rr._r)
    run(p, text, size=size)


# ================================================================ COVER PAGE
cover = doc.tables[0]
vals = {
    "Project Title": "Agentic AI-Based Development Tool for the South African Software Industry (LegacyGuard)",
    "Student Full Name": "Sibabalwe Ngandana",
    "Student Number": "220193894",
    "Supervisor Name": "Dr Didi",
    "Stream Category": "Application Development",
    "Academic Year": "2026",
    "Submission Date": "4 December 2026",
}
for r in cover.rows:
    k = r.cells[0].text.strip()
    if k in vals:
        set_cell(r.cells[1], vals[k])
sig = doc.tables[1]
set_cell(sig.rows[0].cells[1], "S. Ngandana")
set_cell(sig.rows[1].cells[1], "4 December 2026")

# ================================================================ ABSTRACT
ABSTRACT = (
    "Many South African organisations depend on legacy Java and Spring Boot systems that contain well-known security "
    "weaknesses, while security skills are scarce and developers distrust AI tools that change code without oversight. "
    "This project designed, built and evaluated LegacyGuard, an agentic AI tool that detects four weakness classes "
    "(CWE-798, CWE-916, CWE-89 and CWE-862), explains each finding in plain language with a POPIA relevance flag, "
    "proposes a fix and verifies it on an isolated git branch. Only a human reviewer can merge a fix, and every step is "
    "recorded in a SHA-256 hash-chained audit log. A design science approach with iterative increments was followed. "
    "The system was evaluated with 14 automated tests, a fixture of 13 injected defects and 6 decoys, and a scan of a "
    "real 127-file Spring Boot repository. After two rule corrections, detection found all 13 defects with no false "
    "positives; this result is optimistic because the rules were tuned on the same fixture. The key finding "
    "contradicted the approved design: re-scanning a patch with the same analyser accepted 12 of 12 fixes, but a "
    "compile-and-test gate showed that 9 did not build. With the gate and corrected templates, 6 of 13 fixes were "
    "verified and 7 were escalated with an explanation. A local 7-billion-parameter model verified 2 of 12 fixes "
    "against 6 for deterministic templates. On the real repository, 17 of 20 findings required design changes. "
    "LegacyGuard is therefore best used as a governed triage and review aid, not as a replacement for security engineers."
)
cur = replace_placeholder("[ Insert 200")
P(ABSTRACT)
P("**Keywords:** agentic AI; automated program repair; static analysis; human-in-the-loop; legacy modernisation; "
  "tamper-evident audit log; POPIA", align="l")
drop(find_para("[ Insert 200"))

# ================================================================ TABLE OF CONTENTS
toc_ph = find_para("[ Insert automatically generated Table of Contents")
p = toc_ph.insert_paragraph_before()
r1 = p.add_run()
for tag, txt in (("begin", None), (None, 'TOC \\o "1-3" \\h \\z \\u'), ("separate", None)):
    if tag:
        e = OxmlElement("w:fldChar")
        e.set(qn("w:fldCharType"), tag)
    else:
        e = OxmlElement("w:instrText")
        e.set(qn("xml:space"), "preserve")
        e.text = txt
    r1._r.append(e)
p.add_run("Right-click and choose Update Field to build the table of contents.")
r3 = p.add_run()
e = OxmlElement("w:fldChar")
e.set(qn("w:fldCharType"), "end")
r3._r.append(e)
drop(toc_ph)

# ================================================================ 1.1 PROBLEM, OBJECTIVES & SCOPE
cur = replace_placeholder("[ State the problem, objectives")
H3("Background and significance")
P("South African software teams maintain a large base of Java and Spring Boot back ends that were built quickly and "
  "extended for years without a dedicated security review. Such systems commonly hold customer and employee records, "
  "which places them under the Protection of Personal Information Act (POPIA), whose condition on security safeguards "
  "makes the responsible party accountable for preventing unauthorised access to personal information (Republic of "
  "South Africa, 2013). The weaknesses that expose such data are well catalogued: broken access control and injection "
  "are ranked first and third among web application risks (OWASP Foundation, 2021), and hard-coded credentials and "
  "weak password storage are standard entries in the Common Weakness Enumeration (MITRE, n.d.).")
P("The people needed to find and fix these weaknesses are scarce. The country's AI and advanced digital skills gap is "
  "widening faster than universities can respond (TechCabal, 2026), so small teams rarely have a security engineer. "
  "Large language models (LLMs) can now explain and modify code, which suggests a way to extend scarce expertise, but "
  "they also produce insecure or incorrect code with confidence (Pearce et al., 2022; Perry et al., 2023), and "
  "developers are right to be reluctant to let an opaque tool change production systems.")
H3("Problem statement")
P("Small South African development teams maintaining legacy Java systems lack the time and security expertise to "
  "remediate known, classifiable weaknesses, and the AI tools that could help act without verification of their "
  "changes, without human control over what reaches production, and without a verifiable record of what they did. "
  "The problem this project addresses is therefore not only detection, which existing static analysers already "
  "provide, but *governed* remediation: proposing fixes that are checked, approved by a person, and accountable.")
H3("Aim and measurable objectives")
P("The aim was to build and evaluate a working agentic tool that detects, explains and proposes verified fixes for four "
  "classes of weakness in legacy Java code, while keeping a human reviewer in control of every change. Table 1 lists "
  "the five objectives carried forward from the Design Phase with the measure used to judge each one in Section 3.2.")
table(["#", "Objective (from the Design Phase)", "Measure of achievement used in this report"], [
    ["1", "Build an agentic pipeline that detects and explains weaknesses in four CWE classes on a real legacy codebase",
     "Precision and recall per CWE class against labelled ground truth; an explanation and POPIA flag produced for every finding in a scan of a real repository"],
    ["2", "Propose and verify fixes iteratively, without ever merging autonomously",
     "Fixes verified, rejected and escalated per verification method; base branch unchanged until an approving reviewer decision (automated test)"],
    ["3", "Provide a transparent, immutable audit trail to address the developer trust barrier",
     "Every pipeline action recorded in order; any modification of a stored entry detected by chain verification (automated test)"],
    ["4", "Deliver a working prototype and walkthrough of the review-and-approval workflow",
     "Approve, reject and request-changes workflow executable end to end through the dashboard and API"],
    ["5", "Maintain a complete traceability matrix linking requirements to design and implementation",
     "Every Design Phase requirement linked to a design element, a code location and an executed test or experiment"],
], [0.8, 7.0, 8.7])
caption("Table 1. Project objectives and the measures used to evaluate them.")
H3("Scope as delivered, and changes since the Design Phase")
P("The delivered scope matches the Design Phase: Java and Spring Boot source and configuration files; the four CWE "
  "classes CWE-798 (hard-coded credentials), CWE-916 (weak or plaintext password storage), CWE-89 (SQL injection) and "
  "CWE-862 (missing authorisation); a POPIA relevance flag on each finding; and a single-organisation deployment with "
  "developer and reviewer roles. Six changes were made during implementation, each driven by test or evaluation "
  "evidence and traced in Section 2.2:")
bullets([
    "**Build and test gate added to verification**, because re-scanning a patch with the same analyser proved circular (Section 3.1).",
    "**Template-first fixing**, with the LLM used for explanations and unfamiliar cases, because a local 7B model was less reliable than deterministic templates.",
    "**Escalation without a patch** for findings that need a design decision, such as a missing security layer.",
    "**Findings grouped by root cause**, after the first real scan produced 15 near-identical findings (the reviewer-fatigue risk in the Design Phase risk register).",
    "**A local, free LLM option** (any OpenAI-compatible endpoint), consistent with the cost and connectivity constraints in the problem statement.",
    "**A live console** (final increment): scans run in the background and the dashboard shows each stage, each new finding and each audit entry as it happens.",
])
P("Out of scope, as in the Design Phase: other languages and frameworks, inter-procedural data-flow analysis, "
  "production-grade authentication, and a user study with external developers.")
drop(find_para("[ State the problem, objectives"))

# ================================================================ 1.2 LITERATURE REVIEW
cur = replace_placeholder("[ Provide a critical literature review")
P("The literature reviewed here was chosen because each strand informed a specific design or evaluation decision in "
  "LegacyGuard. Across the strands a consistent tension appears: automation that detects or repairs code is valuable "
  "only when its output is trustworthy, and the dominant ways of establishing trust, namely re-running the same check "
  "or passing a test suite, are weaker than they appear. The review ends by positioning LegacyGuard against the "
  "approaches compared (Table 2).")
H3("1.2.1 Legacy systems and security debt")
P("Bennett and Rajlich (2000) characterise legacy systems as software that remains valuable to the organisation but "
  "resists change because the original design knowledge has dispersed and the structure has degraded through repeated "
  "modification. Their staged model of the software life cycle places most legacy systems in a 'servicing' stage, "
  "where only small, low-risk patches are economically acceptable. This has a direct consequence for security "
  "remediation: a tool that proposes sweeping refactoring is unlikely to be accepted, whereas small, local, reviewable "
  "changes fit how such systems are actually maintained. LegacyGuard's choice to stage one minimal patch per finding "
  "on its own branch follows from this.")
P("The weaknesses in scope are not exotic. OWASP Foundation (2021) ranks broken access control as the most prevalent "
  "web application risk and injection third, and the CWE catalogue defines hard-coded credentials and weak password "
  "storage precisely enough to be detected mechanically (MITRE, n.d.). What the security literature says less about is "
  "the asymmetry between weaknesses that are *present patterns*, such as a concatenated SQL string, and weaknesses that "
  "are *absent controls*, such as a controller with no authorisation check. This distinction became central to the "
  "results of this project (Section 3.1).")
P("For South African organisations the compliance dimension sharpens this. Section 19 of POPIA requires a "
  "responsible party to secure the integrity and confidentiality of personal information through appropriate, "
  "reasonable technical and organisational measures, and section 22 requires notification when a compromise occurs "
  "(Republic of South Africa, 2013). A plaintext password store is therefore not only a technical defect but a "
  "potential compliance failure. This is why LegacyGuard attaches a POPIA relevance flag to each finding rather than "
  "treating security and privacy separately. The flag is a keyword heuristic that supports prioritisation; it is not "
  "a legal assessment.")
H3("1.2.2 Static analysis: precision, explanation and adoption")
P("Static application security testing finds many weaknesses without executing code, and it scales. Its limitation "
  "is not mainly technical. Bessey et al. (2010), reporting on the commercialisation of the Coverity analyser, found "
  "that users rejected tools whose false-positive rate was high, regardless of how many true defects they found, and "
  "that a warning a developer could not understand was treated as a false positive. Johnson et al. (2013) reached a "
  "similar conclusion through interviews: developers abandoned analysers because of false positives, poorly explained "
  "warnings and results delivered outside their workflow. Christakis and Bird (2016), surveying developers at "
  "Microsoft, found that developers wanted fewer, more actionable warnings with an explanation and, ideally, a "
  "suggested fix.")
P("Sadowski et al. (2018) show what happened when these lessons were applied at Google: analysis results were shown "
  "at code-review time, checks with a high 'not useful' rate were removed, and suggested fixes were attached to "
  "findings. The common thread is that the value of an analyser is determined by the reviewer's experience of its "
  "output. These studies are about rule-based analysers, not LLMs, but they suggest three requirements adopted here: "
  "measure false positives explicitly (Experiment A), explain every finding in plain language, and present findings "
  "with a proposed fix in a review interface, grouped so that one root cause does not appear as fifteen warnings.")
H3("1.2.3 Automated program repair and the overfitting problem")
P("Automated program repair (APR) generates candidate patches and accepts those that pass a validation step. GenProg "
  "established the generate-and-validate paradigm, using genetic programming to search for edits that make a failing "
  "test pass while preserving passing tests (Le Goues et al., 2012). Monperrus (2018) surveys the field and "
  "distinguishes behavioural repair, validated by tests, from state repair at run time; most practical systems are "
  "behavioural and therefore depend on the quality of the validation oracle.")
P("That dependence is the field's central weakness. Smith et al. (2015) showed that test-validated patches frequently "
  "*overfit*: they satisfy the tests used for validation while failing held-out tests, and some 'repairs' work by "
  "deleting functionality. The lesson transfers directly to security repair. If the oracle is the static analyser that "
  "reported the weakness, a patch that deletes the vulnerable line satisfies it. LegacyGuard's Design Phase used "
  "exactly this oracle; the implementation tested whether it was adequate and found that it was not (DEF-004 and "
  "Experiment B), which is consistent with Smith et al.'s findings in a new setting.")
H3("1.2.4 Large language models for code: capability and risk")
P("LLMs have changed what is feasible in repair. Hou et al. (2024), in a systematic review of 395 research papers, report "
  "program repair as one of the most active applications of LLMs in software engineering. Sobania et al. (2023) found "
  "that ChatGPT's bug-fixing performance on the QuixBugs benchmark was competitive with deep-learning repair approaches "
  "and notably better than standard APR approaches, and that it fixed 31 of 40 bugs once given follow-up hints in a dialogue. Iteration with feedback is therefore a "
  "recognised lever, and LegacyGuard's bounded retry loop passes each failed attempt's outcome back to the agent.")
P("The same literature documents the risk. Pearce et al. (2022) generated programs with GitHub Copilot in "
  "security-relevant scenarios and found that about 40% were vulnerable. Perry et al. (2023) found in a user study "
  "that participants with an AI assistant wrote less secure code than those without and were *more* confident that "
  "their code was secure. This is the strongest argument in the literature for keeping a human decision point and for "
  "making the tool's reasoning visible: the danger is not only wrong output but misplaced confidence in it.")
P("The two bodies of evidence are not contradictory. Benchmark studies measure whether a model *can* produce a correct "
  "patch when the task is well specified; security and user studies measure what happens when its output is accepted "
  "without an independent check. A remediation tool inherits both: the capability makes automated proposals "
  "worthwhile, and the risk makes independent verification and a human decision essential. This reasoning, rather "
  "than either result alone, motivated LegacyGuard's combination of an LLM with a verification gate that does not "
  "depend on the LLM.")
H3("1.2.5 LLM-based vulnerability repair agents")
P("Pearce et al. (2023) examined zero-shot vulnerability repair and found that LLMs could repair a substantial share of "
  "synthetic and hand-crafted vulnerabilities, but that results were highly sensitive to how the prompt framed the "
  "problem and to the surrounding code context. Real-world vulnerabilities were repaired far less reliably. More "
  "recent systems wrap the model in a loop. LLM4CVE iterates generation with automated feedback to improve repair of "
  "real vulnerabilities (Fakih et al., 2025), and SecureFixAgent pairs a static analyser with an LLM that repairs each "
  "finding and is then re-checked by the analyser (Gajjar et al., 2025). These systems are the closest related work and "
  "provided LegacyGuard's detect, repair and validate structure.")
P("Compared critically, they share one assumption that LegacyGuard's results question: that a patch is acceptable when "
  "the detecting analyser no longer reports it. That criterion measures whether the analyser is satisfied, not whether "
  "the program still works. LegacyGuard therefore adds a differential build and test gate after the re-scan. The "
  "agentic framing also matters. ReAct-style agents interleave reasoning with actions and observations (Yao et al., "
  "2023), but on SWE-bench, which asks models to resolve real GitHub issues, even strong models resolved only a small "
  "minority of tasks when it was published (Jimenez et al., 2024). Agent autonomy should therefore be bounded: a fixed "
  "number of attempts, a sandbox, and escalation to a person when the agent fails.")
H3("1.2.6 Human oversight, trust and accountability")
P("Parasuraman, Sheridan and Wickens (2000) argue that automation should be applied at different levels to different "
  "functions: information acquisition and analysis can be highly automated, while decision and action selection with "
  "serious consequences should keep a human in the loop. Lee and See (2004) add that trust in automation should be "
  "*calibrated* to its actual reliability, and that calibration requires the automation's behaviour to be observable. "
  "Together these support LegacyGuard's split: detection and analysis are automated, the merge decision is reserved "
  "for a reviewer, and the reviewer sees the evidence behind each proposed fix, including the verification result.")
P("Accountability requires a record that cannot be silently rewritten. Schneier and Kelsey (1999) describe audit logs "
  "in which each entry is cryptographically bound to its predecessors so that tampering becomes detectable, and Crosby "
  "and Wallach (2009) develop tamper-evident logging structures with efficient proofs. LegacyGuard uses the simpler "
  "hash-chain form: sufficient to detect modification of any stored entry, but tamper-*evident* rather than "
  "tamper-*proof*, a distinction evaluated honestly in Section 3.2.")
H3("1.2.7 Comparison and positioning")
P("Table 2 compares the approaches reviewed on how fixes are produced and validated, and on the weakness the "
  "literature reports for each.")
table(["Approach", "How fixes are produced", "How fixes are validated", "Main weakness reported"], [
    ["Industrial static analysis (Bessey et al., 2010; Sadowski et al., 2018)", "Rule-based checks; some suggested fixes",
     "Developer review", "False positives and unexplained warnings drive abandonment"],
    ["Generate-and-validate APR (Le Goues et al., 2012)", "Search over code edits", "Test suite",
     "Overfitting: patches pass tests without fixing the defect (Smith et al., 2015)"],
    ["AI coding assistants (Pearce et al., 2022; Perry et al., 2023)", "LLM completion", "Implicit developer acceptance",
     "Insecure output and over-confidence in it"],
    ["Zero-shot LLM repair (Pearce et al., 2023)", "Single LLM prompt", "Tests in the study",
     "Highly sensitive to prompt and context; weaker on real code"],
    ["LLM repair loops (Fakih et al., 2025; Gajjar et al., 2025)", "Iterative LLM generation with feedback",
     "Automated re-check, including re-scan by the detecting analyser", "Re-scan does not show the program still works"],
    ["**LegacyGuard (this project)**", "Deterministic templates first; LLM for explanation and unfamiliar cases",
     "Re-scan plus differential compile and test gate, then mandatory human approval",
     "Line-based detection; verification proves buildability, not security"],
], [4.2, 3.6, 4.2, 4.5], size=8.5)
caption("Table 2. Critical comparison of related approaches.")
P("LegacyGuard does not claim better repair rates than the systems compared; it was not benchmarked against them. Its "
  "contribution is the combination the literature argues for but the compared repair systems do not centre on: a bounded agent "
  "loop whose fixes are verified beyond the detecting analyser, a merge that only a person can make, a tamper-evident "
  "record of every agent action, and an architecture that runs on a local model without a paid cloud service, evaluated "
  "on a South African codebase with POPIA in view. Its evaluation also tests, and rejects, the re-scan-only validation "
  "assumption shared by the closest related work.")
drop(find_para("[ Provide a critical literature review"))

# ================================================================ 2.1 METHODOLOGY
cur = replace_placeholder("[ Describe and justify your methodology")
H3("Approach and justification")
P("The project followed design science research, in which a purposeful artefact is built to address an identified "
  "problem and is then evaluated rigorously, with evaluation results feeding back into the design (Hevner et al., "
  "2004). Peffers et al. (2007) structure this as six activities: problem identification, objectives, design and "
  "development, demonstration, evaluation and communication. This fitted the project better than the alternatives "
  "considered. A pure Scrum process assumes a team, a product owner and fixed-length sprints, none of which apply to a "
  "single developer. A linear waterfall process would have frozen the verification design before it was tested, and "
  "the most important result of the project was precisely that the approved verification design had to change. "
  "Within the design and development activity, work proceeded in short build-test-evaluate increments, an iterative "
  "and incremental life cycle.")
H3("Application across the project timeline")
table(["Phase", "Design science activity", "What was done and produced"], [
    ["Project Initiation (June 2026)", "Problem identification; objectives",
     "Problem evidenced from literature and the South African context; five objectives set"],
    ["Design Phase (July to August 2026)", "Design",
     "Requirements REQ-001 to REQ-009 and NFR-001 to NFR-004; four-tier architecture and five modules; 8-entity data model; API specification; wireframes; requirements traceability matrix; risk register"],
    ["Implementation and Testing (August to November 2026; submitted 7 November 2026)", "Development; demonstration; evaluation",
     "Each module built behind integration tests; whole pipeline run on real code; 14 defects logged and resolved; four controlled experiments; design revised from the evidence"],
    ["Presentation and demonstration", "Demonstration", "Live walkthrough of scan, review and audit verification"],
    ["Final increment (November to December 2026)", "Development; evaluation; communication",
     "Background scans with live progress, live activity feed and concurrency-safe audit writes; two new tests; this report"],
], [4.4, 3.6, 8.5])
caption("Table 3. How the methodology was applied across the project.")
H3("Evaluation design")
P("Evaluation used three levels of evidence, chosen so that each objective in Table 1 has a direct measure:")
numbered([
    "**Automated tests (14).** Integration and unit tests drive the real HTTP API against a temporary git repository with real git operations. Only Maven is stubbed in the gate tests, for speed; the real Maven gate is exercised in Experiment B.",
    "**Controlled experiments on an injected fixture.** Two Java files were added to a clone of the real repository, holding 13 defects with known line and CWE (ground truth) and 6 decoys that resemble defects but are safe. A finding is a true positive only at the exact marked line and CWE. Four experiments were run: detection accuracy (A), the effect of the build gate (B), template versus local LLM as patch author (C) and a scan of the real repository (D).",
    "**Real-world demonstration.** The complete system, including the dashboard, was run on the author's Spring Boot repository, African-Arts-Craft (Spring Boot 3.2.5, 127 Java files).",
])
P("Metrics were precision and recall for detection; the number of fixes verified, rejected or escalated for repair; "
  "patch generation time; and scan duration. All experiments are re-runnable from saved scripts (Appendix B.5). "
  "Ethical considerations are recorded in Appendix C.")
drop(find_para("[ Describe and justify your methodology"))

# ================================================================ 2.2 TRACEABILITY
trace_tbl = None
for t in doc.tables:
    if t.rows[0].cells[0].text.strip().startswith("Design Phase Artefact"):
        trace_tbl = t
cur = Cursor(trace_tbl._tbl)
P("Every artefact approved in the Design Phase was carried into the implementation. Table 4 traces each artefact to "
  "its implementation and records every deviation with its justification. Table 5 then traces each requirement to "
  "code and to the test or experiment that verifies it.")
fill_template_table(trace_tbl, [
    ["Design Phase Section 3.1, Figure 1: four-tier system architecture",
     "Implemented as designed: React dashboard, FastAPI service, five pipeline modules, relational store (Figure 1 of this report)",
     "As designed"],
    ["Module 1: Scan Orchestrator", "backend/app/orchestrator.py: start_scan, execute_scan, validate_scope, triage_and_fix",
     "Extended: scans run on a background thread with per-finding commits and progress reporting, so the dashboard is not blocked (final increment)"],
    ["Module 2: Static Analysis Wrapper", "backend/app/scanner.py: built-in rules for the four CWE classes plus configuration secrets; optional Semgrep adapter",
     "Built-in rules became the primary detector: Semgrep has no native Windows build on the development machine. Test directories are excluded after test fixtures were reported as production credentials (DEF-001)"],
    ["Module 3: LLM Triage Agent", "backend/app/triage.py: explanation, severity, POPIA flag and fix proposal; Claude API or any OpenAI-compatible endpoint",
     "Changed to template-first: the local 7B model verified 2 of 12 fixes against 6 for templates (Experiment C). Findings needing a design decision are explained and escalated, never auto-patched"],
    ["Module 4: Remediation Staging and Verification", "backend/app/staging.py (git worktree per fix, re-scan); backend/app/build.py (build and test gate)",
     "Extended: a differential compile and test gate was added because re-scan-only verification accepted fixes that did not compile (DEF-004, Experiment B)"],
    ["Module 5: Human Review and Approval", "orchestrator.decide; decision controls in the dashboard",
     "As designed. Merging exists only here; the staging module has no merge function"],
    ["Audit Trail and Logging (REQ-007)", "backend/app/audit.py: SHA-256 hash chain; ORM guards; GET /audit/verify",
     "Extended: a single write lock serialises all writers so concurrent scan and review writes cannot fork the chain"],
    ["Pipeline sequence (Design Phase Section 3.2.2)", "Detect, triage, stage and verify, review; shown live in the dashboard's pipeline tracker",
     "As designed, with a bounded loop of three attempts before escalation (REQ-008)"],
    ["Entity-relationship diagram: 8 entities in third normal form", "backend/app/models.py: User, Repository, Scan, Finding, CWECategory, Fix, Review, AuditLogEntry",
     "As designed, with added attributes: Finding.rule_id, line_hash, status; Fix.popia_flag, branch; Scan status values running, complete, failed, interrupted"],
    ["Interface specification (Design Phase Section 3.2.3)", "backend/app/main.py: all five specified endpoints",
     "Extended with /findings/groups, /audit/verify, /scans/{id} and /activity (Appendix B.4)"],
    ["Technology stack: PostgreSQL data store", "SQLite by default; PostgreSQL selectable through DATABASE_URL",
     "Deviation for zero-setup local runs and fast tests; the schema uses only portable types. PostgreSQL was not exercised"],
    ["Dashboard wireframes", "React 18, Vite and Tailwind dashboard: findings list, finding detail with diff and verification result, decision controls, audit trail",
     "Extended: root-cause grouping (reviewer-fatigue risk) and a live console with pipeline tracker and activity feed"],
    ["Risk register: reviewer fatigue", "GET /findings/groups and the Root causes view",
     "Mitigation implemented after the real scan produced 15 near-identical findings"],
], size=8.5)
cur = Cursor(trace_tbl._tbl.getnext())
caption("Table 4. Design Phase artefacts traced to the implementation, with deviations.")
table(["Requirement", "Implemented in", "Verified by", "Status"], [
    ["REQ-001 Detect four vulnerability classes", "scanner.py", "TC-001, TC-002, Exp. A", "Implemented"],
    ["REQ-002 Plain-language explanation and POPIA flag", "triage.py", "Exp. D", "Implemented"],
    ["REQ-003 Specific, testable fix per finding", "triage.py templates and LLM", "Exp. B, Exp. C", "Partially implemented: verified fixes for 3 of 5 defect types"],
    ["REQ-004 Verify fix before review", "staging.py, build.py", "TC-003, TC-009, TC-011, Exp. B", "Implemented"],
    ["REQ-005 Human approval before merge", "orchestrator.decide", "TC-005, TC-008", "Implemented"],
    ["REQ-006 Approve, reject, request changes", "POST /findings/{id}/decision", "TC-005", "Implemented"],
    ["REQ-007 Permanent, tamper-evident audit trail", "audit.py, models.AuditLogEntry, WRITE_LOCK", "TC-006, TC-012", "Implemented"],
    ["REQ-008 Bounded retries, then escalation", "orchestrator.triage_and_fix", "TC-010", "Implemented"],
    ["REQ-009 Explicit actor permissions", "Role check on decisions", "TC-005", "Partially implemented: only decisions are role-restricted"],
    ["NFR-001 No writes outside target or isolated branch", "validate_scope, staging.py", "TC-003, TC-007, TC-013", "Implemented"],
    ["NFR-002 Surface POPIA relevance", "Finding.popia_flag", "Exp. D", "Implemented"],
    ["NFR-003 Demonstrable on a real codebase", "Whole pipeline, run.ps1, dashboard", "Exp. D, TC-012", "Implemented"],
    ["NFR-004 Attributable scans and decisions", "User foreign keys in models.py", "TC-006", "Partially implemented: identity is a placeholder header"],
], [5.6, 4.4, 3.2, 3.3], size=8.5)
caption("Table 5. Requirement traceability: 10 of 13 requirements implemented, 3 partially implemented.")

# ================================================================ 2.3 TECHNICAL DEVELOPMENT
cur = replace_placeholder("[ Provide a technically detailed account")
H3("Architecture")
P("LegacyGuard is a four-tier system: a React dashboard, a FastAPI service, five pipeline modules and a relational store "
  "holding findings, fixes, reviews and the audit log (Figure 1). Each module has one responsibility and none imports a "
  "later stage, so every defect logged during development could be attributed to the single stage that caused it.")
figure(EV / "fig_pipeline.png", 15.5, "Figure 1. LegacyGuard pipeline: five modules writing to one hash-chained audit log.")
H3("Technology choices")
table(["Layer", "Technology", "Justification"], [
    ["API and orchestration", "Python 3.12, FastAPI, SQLAlchemy 2.0", "Typed request and ORM models; automatic API documentation; the test client drives the real HTTP layer"],
    ["Data store", "SQLite; PostgreSQL via DATABASE_URL", "Zero-setup local runs and fast, isolated tests; portable schema"],
    ["Detection", "Built-in pattern rules; optional Semgrep", "Runs on the target Windows environment with no native dependencies"],
    ["Reasoning", "OpenAI-compatible endpoint (local Ollama, qwen2.5-coder 7B) or the Claude API", "Local model removes per-scan cost and the need for connectivity, both named in the problem statement"],
    ["Staging", "git worktrees on isolated branches", "Each fix is applied in a separate checkout; the base branch is never written to by the pipeline"],
    ["Verification", "Re-scan plus Maven compile and test (JDK 17)", "Catches fixes that satisfy the scanner but break the program"],
    ["Dashboard", "React 18, Vite 6, Tailwind CSS 4", "Fast iteration, responsive layout, light and dark themes"],
    ["Testing", "pytest, FastAPI TestClient, pytest-cov", "Integration tests against real git repositories; measured coverage"],
], [3.4, 5.0, 8.1], size=8.5)
caption("Table 6. Technology choices and their justification.")
H3("Detection and secret handling")
P("The scanner walks the repository's Java and configuration files, excluding test directories, and applies rules for "
  "each CWE class plus committed configuration secrets. Rules are line-based regular expressions with context checks; "
  "for missing authorisation the check is class-scoped: a controller is reported when neither the class nor a request "
  "method carries an authorisation annotation (DEF-011). Two design decisions protect data. First, credential values "
  "are redacted *at the scanner*, so the redacted form is all that is ever stored, displayed, logged or sent to a "
  "model; the original line is re-read from git only when a patch is applied locally (TC-004). Second, each finding "
  "records the SHA-256 hash of its original line, and a later patch locates its target by that hash near the recorded "
  "line number, so earlier merges that shift line numbers cannot misplace a patch.")
H3("Triage and repair: a bounded agent loop")
P("For each finding the triage agent produces a plain-language explanation, a severity justification and a POPIA flag "
  "(none, possible or likely), then a fix proposal. Deterministic templates are tried first for patterns with a known "
  "safe form: a hard-coded credential becomes an environment variable, and string-concatenated SQL becomes a "
  "parameterised query that preserves the original declared result type (DEF-008). Templates check the target's "
  "declared dependencies and never propose code that needs a library the project does not include (DEF-009). The "
  "orchestrator runs the following loop (REQ-008):")
numbered([
    "Propose a fix, passing the outcomes of all earlier attempts for this finding to the agent as context.",
    "Apply it on a new branch fix/legacyguard-<finding>-a<attempt> in a separate worktree and record a fix_attempt audit entry with the verification result.",
    "If verification succeeds, stop and present the fix for review.",
    "Otherwise repeat, up to three attempts in total; then record an 'escalated' audit entry and hand the finding to the reviewer with its explanation.",
])
H3("Verification: a differential build and test gate")
P("A fix is verified only if three conditions hold: the re-scan no longer reports the finding; the patched project "
  "compiles; and, if the unmodified base commit's test suite runs, the patched project's tests still pass. The gate "
  "is *differential*: the base commit's compile and test status is measured once and cached per commit, and the "
  "patched result is compared with it. A repository whose tests are already broken therefore does not block every "
  "fix; instead the result carries an explicit warning (DEF-012). The gate applies to Java changes in Maven projects; "
  "configuration-file fixes are verified by re-scan only.")
H3("Human review")
P("The staging module contains no merge function. Merging exists only in orchestrator.decide, behind two checks: the "
  "caller holds the reviewer role, and the fix was verified. Approve merges the fix branch into the base branch; "
  "reject discards the branch; request changes sends the finding back to triage with the reviewer's feedback. An "
  "approval for an unverified fix is refused with HTTP 409 (TC-008). Human control is thus enforced by the structure of "
  "the code, not by convention.")
H3("Tamper-evident audit log")
P("Every action appends an entry whose hash covers its own fields and the previous entry's hash:")
formula("h(i) = SHA-256( h(i-1) | entity_type | entity_id | finding_id | action | detail | actor | timestamp ),   h(0) = 64 zeros")
P("Changing any stored field of any entry changes its hash and breaks every later link. GET /audit/verify recomputes "
  "the chain and reports the first broken entry (TC-006). Timestamps are canonicalised to second precision without "
  "time zone, because SQLite drops time-zone information and the hash must be recomputable. The ORM refuses updates "
  "and deletes on the audit table. Because each entry reads the latest hash before writing, two concurrent writers "
  "could otherwise both chain from the same predecessor and fork the log; in the final increment all writers (scan, "
  "triage and review) are serialised through a single re-entrant lock.")
H3("Live console (final increment)")
P("In the implementation submission a scan blocked the dashboard until every finding had been triaged, which hid the "
  "pipeline from the reviewer. The final increment made the pipeline observable while it runs:")
bullets([
    "POST /scans with background set to true validates scope, creates the scan and returns immediately; the scan runs on a worker thread with its own database session. Only one scan may run at a time; a second request receives HTTP 409 (TC-013).",
    "The orchestrator commits after each finding and publishes progress (stage, findings done and total, current file and line), served by GET /scans/{id} (TC-012).",
    "GET /activity returns audit entries newer than a given entry, newest first, so each poll transfers only what changed.",
    "On start-up, any scan left running by a server restart is marked 'interrupted' so it cannot block new scans.",
    "Timestamps are returned in UTC with an explicit 'Z' suffix; previously browsers read them as local time, two hours off.",
])
P("The dashboard polls every second while a scan runs and every four seconds when idle, and pauses while the browser tab "
  "is hidden. It shows a four-stage pipeline tracker with a progress bar, highlights each new finding as it arrives and "
  "streams the audit log in a live activity feed (Figure 2). Polling was chosen over WebSockets because it needs no "
  "additional server infrastructure and reuses the existing REST endpoints; its cost is up to one second of latency.")
figure(EV / "live_console_scanning.png", 16.0,
       "Figure 2. Live console during a scan: pipeline tracker (top), findings arriving with verification badges (left) "
       "and the live audit feed (right).")
drop(find_para("[ Provide a technically detailed account"))

# ================================================================ 3.1 RESULTS
cur = replace_placeholder("[ Present and analyse your results")
P("The results show that the pipeline works end to end and that its safety properties hold under test, but also that "
  "the approved verification design was inadequate and that most findings in a real legacy codebase cannot be fixed "
  "safely by an automated patch.")
H3("Automated tests and coverage")
P("All 14 automated tests pass: 12 from the implementation phase and 2 added for the live console. Table 7 summarises "
  "the properties they establish; the full list is in Appendix B.1. Line coverage of the application package, measured "
  "for the implementation submission, was 83% (656 statements, 112 missed). Coverage was lowest in build.py (57%) "
  "because Maven is stubbed in unit tests, and in triage.py (62%) because the LLM call paths are exercised only by the "
  "experiments; these are the paths with the least automated protection (Appendix B.2).")
table(["Property tested", "Tests", "Result"], [
    ["All four CWE classes detected and grouped by root cause", "TC-001, TC-002", "Pass"],
    ["Fixes verified on isolated branches; base branch hash unchanged", "TC-003", "Pass"],
    ["Secret values never appear in API output or the audit log", "TC-004", "Pass"],
    ["Only a reviewer can decide; approve merges, reject does not, request changes re-triages; unverified fix cannot be approved", "TC-005, TC-008", "Pass"],
    ["Audit chain valid; ORM edits blocked; raw-SQL tampering detected at the edited row", "TC-006", "Pass"],
    ["Out-of-scope and path-traversal scans rejected", "TC-007", "Pass"],
    ["Broken compile or broken tests rejected; three attempts, then escalation", "TC-009 to TC-011", "Pass"],
    ["Background scan reports progress (done = total = 5); activity newest first; chain still valid afterwards", "TC-012", "Pass"],
    ["A second scan while one is running is refused (HTTP 409)", "TC-013", "Pass"],
], [11.0, 3.3, 2.2], size=8.5)
caption("Table 7. Automated test results (pytest: 14 passed, 0 failed).")
H3("Experiment A: detection accuracy")
table(["CWE class", "Initial rules TP/FP/FN", "Precision / recall", "Final rules TP/FP/FN", "Precision / recall"], [
    ["CWE-798 Hard-coded credentials", "3 / 2 / 0", "0.60 / 1.00", "3 / 0 / 0", "1.00 / 1.00"],
    ["CWE-89 SQL injection", "3 / 0 / 0", "1.00 / 1.00", "3 / 0 / 0", "1.00 / 1.00"],
    ["CWE-916 Weak password storage", "3 / 0 / 0", "1.00 / 1.00", "3 / 0 / 0", "1.00 / 1.00"],
    ["CWE-862 Missing authorisation", "3 / 0 / 1", "1.00 / 0.75", "4 / 0 / 0", "1.00 / 1.00"],
    ["All classes", "12 / 2 / 1", "0.86 / 0.92", "13 / 0 / 0", "1.00 / 1.00"],
], [4.9, 3.0, 2.8, 3.0, 2.8], size=8.5, bold_last=True)
caption("Table 8. Detection on the injected fixture (13 defects, 6 decoys) before and after fixes DEF-010 and DEF-011.")
figure(EV / "fig_detection.png", 12.5, "Figure 3. Precision and recall by CWE class, initial versus final rules.")
P("The initial rules flagged two decoy strings ('Password', 'Bearer') as credentials and missed one class-level "
  "authorisation gap. After two corrections all 13 defects were found and no decoy was flagged. This figure must be "
  "read as an upper bound, not as the tool's accuracy: the corrections were designed after seeing the failures on "
  "this same fixture, the fixture is small, and one author wrote both the rules and the ground truth, so the result "
  "is subject to the same overfitting that Smith et al. (2015) describe for repair. The correction also has a cost: "
  "a short, purely alphabetic hard-coded password such as 'letmein' is no longer flagged, trading a false negative "
  "for fewer false positives, the trade-off that Bessey et al. (2010) suggest users prefer.")
H3("Experiment B: effect of the build gate")
table(["Verification method", "Verified", "Rejected by gate", "Escalated"], [
    ["Re-scan only (approved design)", "12 of 12", "0", "0"],
    ["Re-scan plus build gate, initial templates", "3 of 12", "9", "0"],
    ["Re-scan plus build gate, corrected templates", "6 of 13", "0", "7"],
], [8.5, 2.6, 2.9, 2.5], size=8.5)
caption("Table 9. Fixes accepted by each verification method (real Maven build on JDK 17).")
figure(EV / "fig_gate.png", 12.5, "Figure 4. Outcome of verification by method. Re-scan alone accepted every fix.")
P("This is the project's most significant result. The verification method in the approved design accepted every "
  "proposed fix. A real compile showed that 9 of the 12 did not build, which exposed three defects in the templates "
  "themselves (a missing import, a wrong result type, and a dependency on Spring Security that the project does not "
  "declare: DEF-007 to DEF-009). After correction, every hard-coded credential and SQL injection fix was verified, and "
  "the 7 cases that needed a missing dependency or a design decision were escalated with an explanation instead of "
  "being presented as fixes. The result reproduces, in security repair, the oracle weakness that Smith et al. (2015) "
  "documented for test-based repair, and it shows that the re-scan validation used by the closest related work "
  "(Gajjar et al., 2025) is insufficient on its own.")
H3("Experiment C: local LLM versus deterministic templates")
table(["Patch author", "Verified", "Rejected by gate", "Other", "Mean generation time"], [
    ["Deterministic template", "6 of 12", "6", "0", "under 0.1 s"],
    ["Local LLM (qwen2.5-coder 7B, CPU)", "2 of 12", "6", "3 no patch; 1 still flagged", "8.7 s (max 13.4 s)"],
], [4.6, 2.2, 2.6, 4.0, 3.1], size=8.5)
caption("Table 10. The same 12 findings and the same verification, two patch authors.")
figure(EV / "fig_llm.png", 12.0, "Figure 5. Verified versus rejected fixes by patch author (n = 12).")
P("The design hypothesis that an LLM would be at least as reliable as templates was not supported. For patterns with a "
  "known safe form the model was weaker and roughly 90 times slower. It did, however, verify two password-hashing "
  "fixes that the dependency-blind template could not, so it adds value behind the gate. In an earlier trial outside "
  "this experiment, its fix for a missing authorisation check deleted the route mapping and still passed re-scan "
  "verification (DEF-004), a concrete instance of the risk described by Pearce et al. (2022). The sample is small "
  "(n = 12), the model was run once at temperature 0, and neither a larger local model nor the Claude API was "
  "benchmarked, so the result concerns a small local model only.")
H3("Experiment D: the real repository")
table(["Root cause", "Findings", "Outcome"], [
    ["Secrets committed in configuration", "3", "3 fixes verified (values replaced by environment placeholders)"],
    ["Passwords stored and compared in plaintext", "2", "Explained; escalated (design change needed)"],
    ["No authorisation on controllers", "15", "Explained; escalated (no security layer in the project)"],
    ["Total", "20", "3 verified, 17 escalated; reviewer sees 3 root causes instead of 20 items"],
], [6.2, 2.0, 8.3], size=8.5, bold_last=True)
caption("Table 11. Scan of African-Arts-Craft (127 Java files): 3 s with templates only, 147 s with local-LLM explanations.")
P("Seventeen of 20 findings could not be safely auto-fixed because this codebase's dominant weakness is an *absent "
  "control*, not a faulty line: there is no authentication or authorisation layer and no password hashing. Pattern "
  "rules detect present patterns well and absences poorly; the tool can report that every controller is open but "
  "cannot design the missing security layer. Grouping reduced the reviewer's queue from 20 items to 3, addressing the "
  "reviewer-fatigue risk, although review time was not measured. The POPIA heuristic flagged 9 findings (2 likely, "
  "7 possible); with no labelled data its accuracy is unknown. Fourteen defects were logged and resolved during "
  "development, and six issues remain open (Appendix B.3).")
H3("Live console")
P("In an end-to-end browser run against a copy of the sample project, the progress bar advanced through 0, 2, 4 and 5 "
  "of 5 findings, each finding appeared in the list as it cleared triage, and each audit entry appeared in the activity "
  "feed (Figure 2). Reloading the page mid-scan resumed tracking. After the background scan, chain verification "
  "reported the log intact (TC-012). A reviewer decision made during a scan waits for the finding currently in triage; "
  "this behaviour follows from the design but was not load-tested.")
drop(find_para("[ Present and analyse your results"))

# ================================================================ 3.2 CRITICAL EVALUATION
obj_tbl = None
for t in doc.tables:
    if t.rows[0].cells[0].text.strip().startswith("Project Objective"):
        obj_tbl = t
cur = Cursor(obj_tbl._tbl)
P("Three of the five objectives were achieved and two were partially achieved (Table 12). The principal shortfalls are "
  "that verification proves a fix builds, not that it is secure, and that no developers were asked whether the tool "
  "earns their trust.")
fill_template_table(obj_tbl, [
    ["1. Detect and explain four CWE classes on a real legacy codebase", "Achieved",
     "Runs end to end on the real repository with an explanation and POPIA flag for every finding (Table 11); precision "
     "and recall measured per class (Table 8). Limitations: line-based rules with no data-flow analysis; the fixture "
     "result is optimistic because rules were tuned on it; Semgrep untested; explanation quality was not rated by developers."],
    ["2. Propose and verify fixes iteratively, without autonomous merging", "Partially Achieved",
     "No merge path exists without a reviewer (TC-003, TC-005); a bounded three-attempt loop escalates failures (TC-010); "
     "the build gate turned 9 broken fixes into rejections. Shortfalls: verified fixes exist for only 3 of 5 defect types; "
     "verification confirms that code builds and tests pass, not that the fix is secure, so a weak but compilable hash "
     "would pass; retrying a deterministic template repeats the same answer."],
    ["3. Transparent, immutable audit trail addressing the trust barrier", "Partially Achieved",
     "Ordered, hash-chained trail with tamper detection (TC-006), kept consistent under concurrent writes (TC-012) and "
     "visible live in the activity feed. Shortfalls: tamper-evident, not tamper-proof, because the database does not "
     "prevent a privileged edit; whether it increases developer trust was not tested, so the trust claim remains a design argument."],
    ["4. Working prototype and walkthrough of the review-and-approval workflow", "Achieved",
     "React dashboard with live scan progress, root-cause grouping, diff, verification result and decision controls; "
     "the full workflow is covered by API tests and was demonstrated live. Shortfalls: no usability test; "
     "authentication is a placeholder header."],
    ["5. Complete traceability from requirements to design and implementation", "Achieved",
     "Tables 4 and 5 link every Design Phase artefact and all 13 requirements to code and to executed tests. Three "
     "requirements are only partially implemented (REQ-003, REQ-009, NFR-004), and this is recorded rather than hidden."],
], size=8.5)
cur = Cursor(obj_tbl._tbl.getnext())
caption("Table 12. Critical evaluation against each project objective.")
H3("What worked")
bullets([
    "Separating detection, reasoning and action made every logged defect traceable to a single stage.",
    "The build gate was the most valuable change: it turned 9 plausible but broken fixes into rejections and exposed three template defects that the unit tests had missed.",
    "Template-first fixing with the LLM behind a gate gave predictable results, and running a local model on an ordinary laptop removed per-scan cost and the need for connectivity.",
    "The live console made the agent's actions observable as they happen, which supports the calibrated-trust argument of Lee and See (2004).",
])
H3("What did not work, or remains unproven")
bullets([
    "A 7B local model is not reliable enough to write fixes unsupervised; one of its fixes deleted a route and still passed the scanner.",
    "Seventeen of 20 real findings were not auto-fixable, which limits the effort the tool saves on a codebase whose main weakness is missing controls.",
    "No user study was conducted, so reduced reviewer fatigue and increased trust remain unmeasured.",
])
H3("Threats to validity")
bullets([
    "**Construct:** 'verified' means the scanner is clear and the project compiles (and tests pass where they run). The real repository's own tests do not compile at baseline, so no regression testing happened there.",
    "**Internal:** detection rules were corrected on the same fixture they were scored on, and one author wrote both rules and ground truth.",
    "**External:** one real repository, one fixture and one local model, each run once, so the results do not generalise to the industry.",
])
H3("What I would do differently")
P("With hindsight, the verification oracle should have been treated as the highest-risk design decision from the "
  "start: the build gate would have been designed in the Design Phase rather than discovered during testing, and the "
  "repair literature on overfitting already pointed to the problem. The evaluation fixture should have been written by "
  "a second person before the rules were tuned, giving an honest held-out accuracy. Detection should have used a Java "
  "parser rather than regular expressions, which would make class-level checks such as missing authorisation more "
  "robust and extend more easily to other frameworks. Finally, a small study with two or three practising developers, "
  "even an informal think-aloud session, would have produced evidence for Objective 3 instead of an argument.")

# ================================================================ 4.1 CONCLUSION
cur = replace_placeholder("[ Summarise achievements and provide")
P("LegacyGuard demonstrates that an agentic pipeline can detect, explain and propose fixes for common security "
  "weaknesses in legacy Java code while keeping a human in control of every change and recording every step in a "
  "tamper-evident log. The complete system runs on an ordinary laptop with a free local model. Three objectives were "
  "achieved and two partially achieved (Section 3.2).")
P("The evaluation also corrected the original design. Re-scanning a patch with the analyser that found the defect is "
  "not sufficient verification: it accepted 12 of 12 fixes, of which 9 did not compile. A differential build and test "
  "gate, deterministic templates first, and honest escalation of design-level findings produced a smaller but "
  "trustworthy set of verified fixes. On a real codebase most findings reflected missing controls rather than faulty "
  "lines. LegacyGuard is therefore most valuable as a governed triage and review aid that tells a team what is wrong, "
  "why it matters under POPIA, and which fixes are safe to merge; it does not replace a security engineer. Each "
  "recommendation in Table 13 follows from a specific finding.")
table(["Finding (section)", "Recommendation"], [
    ["Verification proves buildability, not security (3.2, Objective 2)",
     "Add security-specific checks to the gate, for example asserting that password hashing uses an approved adaptive algorithm such as bcrypt or Argon2."],
    ["Identity is a placeholder header (3.2, Objective 4; REQ-009, NFR-004)",
     "Replace it with OAuth 2.0 or the organisation's identity provider, and role-restrict scanning and audit access, before any use beyond demonstration."],
    ["Audit log is tamper-evident, not tamper-proof (3.2, Objective 3)",
     "On PostgreSQL, revoke UPDATE and DELETE on the audit table and add triggers; optionally anchor the latest hash externally."],
    ["Detection accuracy is an optimistic upper bound (3.1, Experiment A)",
     "Build a held-out fixture written by a second person, and add parser-based or taint-tracking rules (for example Semgrep) to reduce reliance on line patterns."],
    ["Trust and reviewer-fatigue benefits are unmeasured (3.2)",
     "Run a small usability and trust study with South African developers, measuring review time and decision accuracy with and without grouping."],
    ["17 of 20 real findings were missing controls (3.1, Experiment D)",
     "For escalated findings, generate a step-by-step remediation plan, such as introducing Spring Security, rather than a patch."],
    ["A 7B local model wrote unreliable fixes (3.1, Experiment C)",
     "Benchmark larger local models and the Claude API behind the same gate before widening the LLM's role."],
    ["Mid-scan decisions wait for the current finding (3.1, Live console)",
     "Use finer-grained locking per finding and push updates (server-sent events) instead of polling."],
], [6.0, 10.5], size=8.5)
caption("Table 13. Recommendations, each drawn from an evaluation finding.")
drop(find_para("[ Summarise achievements and provide"))

# ================================================================ 4.2 CONFIRMATION
cur = replace_placeholder("[ Confirm structure/formatting/referencing")
P("This report follows the prescribed CPT580S Final / Technical Report template: all template sections, headings and "
  "tables are retained and completed in order, including the Self-Assessment Checklist in Section 7. Sources are cited "
  "in the Harvard (author-date) style in the text and listed alphabetically in Section 5, which contains 27 academic, "
  "industry and legislative sources. Tables and figures are numbered consecutively and referred to in the text. "
  "Quantitative results are taken from the project's saved test and experiment outputs, which can be re-run from the "
  "repository (Appendix B.5).")
drop(find_para("[ Confirm structure/formatting/referencing"))

# ================================================================ 5 REFERENCES
REFS = [
    "Bennett, K.H. and Rajlich, V.T. (2000) 'Software maintenance and evolution: a roadmap', in *Proceedings of the Conference on the Future of Software Engineering*. Limerick: ACM, pp. 73–87.",
    "Bessey, A., Block, K., Chelf, B., Chou, A., Fulton, B., Hallem, S., Henri-Gros, C., Kamsky, A., McPeak, S. and Engler, D. (2010) 'A few billion lines of code later: using static analysis to find bugs in the real world', *Communications of the ACM*, 53(2), pp. 66–75.",
    "Christakis, M. and Bird, C. (2016) 'What developers want and need from program analysis: an empirical study', in *Proceedings of the 31st IEEE/ACM International Conference on Automated Software Engineering (ASE 2016)*. Singapore: ACM, pp. 332–343.",
    "Crosby, S.A. and Wallach, D.S. (2009) 'Efficient data structures for tamper-evident logging', in *Proceedings of the 18th USENIX Security Symposium*. Montreal: USENIX Association, pp. 317–334.",
    "Fakih, M., Dharmaji, R., Bouzidi, H., Quiros Araya, G., Ogundare, O. and Al Faruque, M.A. (2025) *LLM4CVE: enabling iterative automated vulnerability repair with large language models*. arXiv:2501.03446. Available at: https://arxiv.org/pdf/2501.03446 (Accessed: 2 August 2026).",
    "Gajjar, J., Subramaniakuppusamy, K., Puthal, R. and Ranaware, K. (2025) *SecureFixAgent: a hybrid LLM agent for automated Python static vulnerability repair*. arXiv:2509.16275. Available at: https://arxiv.org/pdf/2509.16275 (Accessed: 1 August 2026).",
    "Hevner, A.R., March, S.T., Park, J. and Ram, S. (2004) 'Design science in information systems research', *MIS Quarterly*, 28(1), pp. 75–105.",
    "Hou, X., Zhao, Y., Liu, Y., Yang, Z., Wang, K., Li, L., Luo, X., Lo, D., Grundy, J. and Wang, H. (2024) 'Large language models for software engineering: a systematic literature review', *ACM Transactions on Software Engineering and Methodology*, 33(8), Article 220.",
    "Jimenez, C.E., Yang, J., Wettig, A., Yao, S., Pei, K., Press, O. and Narasimhan, K. (2024) 'SWE-bench: can language models resolve real-world GitHub issues?', in *Proceedings of the Twelfth International Conference on Learning Representations (ICLR 2024)*. Vienna: OpenReview.",
    "Johnson, B., Song, Y., Murphy-Hill, E. and Bowdidge, R. (2013) 'Why don't software developers use static analysis tools to find bugs?', in *Proceedings of the 35th International Conference on Software Engineering (ICSE 2013)*. San Francisco: IEEE, pp. 672–681.",
    "Le Goues, C., Nguyen, T., Forrest, S. and Weimer, W. (2012) 'GenProg: a generic method for automatic software repair', *IEEE Transactions on Software Engineering*, 38(1), pp. 54–72.",
    "Lee, J.D. and See, K.A. (2004) 'Trust in automation: designing for appropriate reliance', *Human Factors*, 46(1), pp. 50–80.",
    "MITRE (n.d.) *Common Weakness Enumeration: CWE-89, CWE-798, CWE-862, CWE-916*. Available at: https://cwe.mitre.org (Accessed: 7 November 2026).",
    "Monperrus, M. (2018) 'Automatic software repair: a bibliography', *ACM Computing Surveys*, 51(1), Article 17.",
    "OWASP Foundation (2021) *OWASP Top 10:2021*. Available at: https://owasp.org/Top10/ (Accessed: 4 December 2026).",
    "Parasuraman, R., Sheridan, T.B. and Wickens, C.D. (2000) 'A model for types and levels of human interaction with automation', *IEEE Transactions on Systems, Man, and Cybernetics – Part A: Systems and Humans*, 30(3), pp. 286–297.",
    "Pearce, H., Ahmad, B., Tan, B., Dolan-Gavitt, B. and Karri, R. (2022) 'Asleep at the keyboard? Assessing the security of GitHub Copilot's code contributions', in *2022 IEEE Symposium on Security and Privacy (SP)*. San Francisco: IEEE, pp. 754–768.",
    "Pearce, H., Tan, B., Ahmad, B., Karri, R. and Dolan-Gavitt, B. (2023) 'Examining zero-shot vulnerability repair with large language models', in *2023 IEEE Symposium on Security and Privacy (SP)*. San Francisco: IEEE, pp. 2339–2356.",
    "Peffers, K., Tuunanen, T., Rothenberger, M.A. and Chatterjee, S. (2007) 'A design science research methodology for information systems research', *Journal of Management Information Systems*, 24(3), pp. 45–77.",
    "Perry, N., Srivastava, M., Kumar, D. and Boneh, D. (2023) 'Do users write more insecure code with AI assistants?', in *Proceedings of the 2023 ACM SIGSAC Conference on Computer and Communications Security (CCS '23)*. Copenhagen: ACM, pp. 2785–2799.",
    "Republic of South Africa (2013) *Protection of Personal Information Act 4 of 2013*. Pretoria: Government Printer.",
    "Sadowski, C., Aftandilian, E., Eagle, A., Miller-Cushon, L. and Jaspan, C. (2018) 'Lessons from building static analysis tools at Google', *Communications of the ACM*, 61(4), pp. 58–66.",
    "Schneier, B. and Kelsey, J. (1999) 'Secure audit logs to support computer forensics', *ACM Transactions on Information and System Security*, 2(2), pp. 159–176.",
    "Smith, E.K., Barr, E.T., Le Goues, C. and Brun, Y. (2015) 'Is the cure worse than the disease? Overfitting in automated program repair', in *Proceedings of the 10th Joint Meeting on Foundations of Software Engineering (ESEC/FSE 2015)*. Bergamo: ACM, pp. 532–543.",
    "Sobania, D., Briesch, M., Hanna, C. and Petke, J. (2023) 'An analysis of the automatic bug fixing performance of ChatGPT', in *2023 IEEE/ACM International Workshop on Automated Program Repair (APR)*. Melbourne: IEEE, pp. 23–30.",
    "TechCabal (2026) *South Africa's AI skills gap is widening faster than universities can adapt*. Available at: https://techcabal.com (Accessed: 27 July 2026).",
    "Yao, S., Zhao, J., Yu, D., Du, N., Shafran, I., Narasimhan, K. and Cao, Y. (2023) 'ReAct: synergizing reasoning and acting in language models', in *Proceedings of the Eleventh International Conference on Learning Representations (ICLR 2023)*. Kigali: OpenReview.",
]
cur = replace_placeholder("[ List all references")
for ref in REFS:
    p = P(ref, after=6)
    p.paragraph_format.left_indent = Cm(0.9)
    p.paragraph_format.first_line_indent = Cm(-0.9)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
drop(find_para("[ List all references"))

# ================================================================ APPENDICES
cur = replace_placeholder("[ Insert any diagrams not already included")
P("Figures A1 and A2 show the reviewer's view of the two outcomes of the pipeline on the real repository: a verified "
  "fix awaiting approval, and an escalated finding that needs a design change.")
figure(EV / "demo_fixed_crop.png", 15.0,
       "Figure A1. A verified fix: redacted source line, plain-language explanation, staged diff on its own branch, "
       "verification result and decision controls.")
figure(EV / "demo_escalated_crop.png", 15.0,
       "Figure A2. An escalated finding: explained, but not auto-patched because it needs a design decision.")
drop(find_para("[ Insert any diagrams not already included"))

cur = replace_placeholder("[ Insert any raw results data")
P("**B.1 Automated test cases**", align="l", keep=True)
table(["ID", "Test function (backend/tests)", "Requirement"], [
    ["TC-001", "test_detects_all_four_classes", "REQ-001"],
    ["TC-002", "test_findings_grouped_by_root_cause", "REQ-001"],
    ["TC-003", "test_fixes_verified_on_branch_and_target_untouched", "REQ-004, REQ-005, NFR-001"],
    ["TC-004", "test_secret_never_stored_or_shown", "NFR-001"],
    ["TC-005", "test_approve_merges_and_audit_trail; test_reject_does_not_merge_and_request_changes_retriages", "REQ-005, REQ-006, REQ-009"],
    ["TC-006", "test_audit_log_is_immutable_and_tamper_evident", "REQ-007, NFR-004"],
    ["TC-007", "test_scope_and_path_traversal_rejected", "NFR-001"],
    ["TC-008 to TC-010", "test_patch_that_breaks_compile_is_rejected", "REQ-004, REQ-005, REQ-008"],
    ["TC-011", "test_patch_that_breaks_tests_is_rejected; test_green_build_is_verified; test_broken_baseline_does_not_block_fixes", "REQ-004"],
    ["TC-012", "test_background_scan_reports_progress_and_feeds_activity", "REQ-007, NFR-003"],
    ["TC-013", "test_second_scan_rejected_while_one_is_running", "NFR-001"],
], [2.6, 10.4, 3.5], size=8.5)
caption("Table B1. Automated test cases and the requirements they verify.")
P("**B.2 Line coverage by module** (pytest-cov, implementation-phase run of 12 tests)", align="l", keep=True)
table(["Module (backend/app)", "Statements", "Missed", "Coverage"], [
    ["audit.py", "27", "0", "100%"], ["config.py", "13", "0", "100%"], ["models.py", "86", "1", "99%"],
    ["staging.py", "71", "3", "96%"], ["main.py", "88", "7", "92%"], ["orchestrator.py", "106", "15", "86%"],
    ["db.py", "23", "4", "83%"], ["scanner.py", "96", "24", "75%"], ["triage.py", "95", "36", "62%"],
    ["build.py", "51", "22", "57%"], ["Total", "656", "112", "83%"],
], [7.0, 3.2, 3.1, 3.2], size=8.5, bold_last=True)
caption("Table B2. Line coverage of the application package.")
P("**B.3 Defect log and open issues**", align="l", keep=True)
table(["ID", "Description", "Priority", "Resolution"], [
    ["DEF-001", "Test fixtures reported as production credentials (6 false positives on the real repository)", "M", "Fixed: test directories excluded"],
    ["DEF-002", "Secrets in application.properties not detected", "H", "Fixed: configuration-secret rule"],
    ["DEF-003", "Plaintext password comparison and missing controller authorisation not covered", "H", "Fixed: two new rules"],
    ["DEF-004", "LLM fix removed a route mapping yet passed re-scan verification", "H", "Fixed: build gate; design-level findings never auto-patched"],
    ["DEF-005", "Local 7B model failed to patch configuration secrets that a template patches", "M", "Fixed: template first"],
    ["DEF-006", "Model explained an unrelated issue (CORS)", "L", "Fixed: prompt constrained to the rule"],
    ["DEF-007", "SQL template used PreparedStatement without an import", "H", "Fixed: fully qualified type"],
    ["DEF-008", "SQL template assigned an int update result to a ResultSet", "H", "Fixed: declared type preserved"],
    ["DEF-009", "Templates assumed Spring Security, absent from the project", "H", "Fixed: dependency-aware templates"],
    ["DEF-010", "Decoy strings flagged as credentials", "M", "Fixed: label heuristic (trade-off in Section 3.1)"],
    ["DEF-011", "File-wide authorisation check missed a class with one protected method", "M", "Fixed: class-scoped check"],
    ["DEF-012", "Build gate silently skipped when the baseline does not compile", "M", "Mitigated: explicit warning"],
    ["DEF-013", "Evaluation harness inserted a dependency into the wrong POM block", "L", "Fixed"],
    ["DEF-014", "Tests failed when a leftover environment variable changed the base branch", "M", "Fixed: fixed test environment"],
    ["OPEN-01", "Real repository's own tests do not compile at baseline", "M", "Open: target defect, reported"],
    ["OPEN-02", "Verification proves buildability, not security", "H", "Open (Recommendation 1)"],
    ["OPEN-03", "Authentication is a placeholder header", "H", "Open (Recommendation 2)"],
    ["OPEN-04", "Audit immutability not enforced in the database", "M", "Open (Recommendation 3)"],
    ["OPEN-05", "Semgrep adapter and PostgreSQL untested", "L", "Open"],
    ["OPEN-06", "Committed secrets remain in the real repository's git history", "H", "Open: owner to rotate credentials"],
], [1.9, 8.2, 1.6, 4.8], size=8)
caption("Table B3. Defects found during development and issues still open.")
P("**B.4 API endpoints**", align="l", keep=True)
table(["Method and path", "Purpose", "Access"], [
    ["POST /scans", "Start a scan; with background set to true it returns at once with a scan id", "Any user"],
    ["GET /scans; GET /scans/{id}", "Recent scans; one scan's stage, progress and current file", "Any user"],
    ["GET /findings; GET /findings/{id}", "Findings with explanation, fix and verification status", "Any user"],
    ["GET /findings/groups", "Findings grouped by root cause", "Any user"],
    ["POST /findings/{id}/decision", "Approve, reject or request changes", "Reviewer only"],
    ["GET /activity?after=", "Audit entries newer than a given entry, newest first", "Any user"],
    ["GET /audit/{finding_id}; GET /audit/verify", "One finding's audit trail; recompute and check the hash chain", "Any user"],
], [5.2, 8.6, 2.7], size=8.5)
caption("Table B4. API endpoints.")
P("**B.5 Setup and reproduction**", align="l", keep=True)
numbered([
    "Prerequisites: Python 3.12, Node.js and Git; for the build gate, JDK 17 and Maven with JAVA_HOME and MAVEN_HOME set; optionally Ollama with qwen2.5-coder:7b.",
    "Back end and tests: in backend, create a virtual environment, install requirements.txt and run python -m pytest -q (expects 14 passed).",
    "Dashboard: in frontend, run npm install.",
    "Run: from the repository root run .\\run.ps1, open http://localhost:5173, paste the target repository path and select Trigger scan.",
    "LLM: set LLM_BASE_URL and LLM_MODEL for a local model, or ANTHROPIC_API_KEY for Claude; without either, templates are used.",
    "Experiments: from backend, python -m eval.run_eval after --llm, python -m eval.run_eval before, and python -m eval.real_repo [--llm]; outputs are saved in backend/eval/results_*.json, real_template.json and real_llm.json.",
])
drop(find_para("[ Insert any raw results data"))

cur = replace_placeholder("[ Insert ethics clearance")
P("No ethics clearance was required. The project involved no human participants, surveys or interviews, and no personal "
  "data was collected. The only codebase scanned is the author's own repository. Credential values found during "
  "scanning are redacted at the scanner, so they are never stored, logged, displayed or sent to a language model; the "
  "committed secrets found in the author's repository were reported to the owner (the author) for rotation and were not "
  "published (OPEN-06).")
drop(find_para("[ Insert ethics clearance"))

# ================================================================ 7 SELF-ASSESSMENT
score_tbl = check_tbl = None
for t in doc.tables:
    h = t.rows[0].cells[0].text.strip()
    if h == "Section Reference":
        score_tbl = t
    elif h == "Criterion":
        check_tbl = t
scores = {"Section 1": "21 / 25", "Section 2": "22 / 25", "Section 3": "25 / 30", "Section 4": "17 / 20"}
for r in score_tbl.rows[1:]:
    k = r.cells[0].text.strip()
    if k in scores:
        set_cell(r.cells[3], scores[k], size=10)
    elif r.cells[1].text.strip() == "TOTAL":
        set_cell(r.cells[3], "85 / 100", size=10)
answers = ["Yes", "Yes", "Yes", "Yes", "Yes", "Yes", "Yes (27 sources, Harvard style)", "Yes"]
for r, a in zip(check_tbl.rows[1:], answers):
    set_cell(r.cells[1], a, size=10)

# ================================================================ justify body text; footer with page numbers
for p in doc.paragraphs:
    pPr = p._p.pPr
    if p.alignment is not None or not p.text.strip():
        continue
    if pPr is not None and (pPr.numPr is not None or (pPr.pStyle is not None and pPr.pStyle.val.startswith("Heading"))):
        continue
    if p._p.getparent() is not body:  # cover/declaration cells keep their template layout
        continue
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

sec = doc.sections[0]
fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
run(fp, "220193894  |  LegacyGuard Final / Technical Report  |  Page ", size=8.5, color="808080")
r = fp.add_run()
r.font.size = Pt(8.5)
for tag, txt in (("begin", None), (None, "PAGE"), ("end", None)):
    if tag:
        e = OxmlElement("w:fldChar")
        e.set(qn("w:fldCharType"), tag)
    else:
        e = OxmlElement("w:instrText")
        e.set(qn("xml:space"), "preserve")
        e.text = txt
    r._r.append(e)

# Remove the template's reviewer comments, if any remain anchored in the body.
for tag in ("w:commentRangeStart", "w:commentRangeEnd"):
    for el in body.iter(qn(tag)):
        pass
for el in list(body.iter(qn("w:commentRangeStart"))) + list(body.iter(qn("w:commentRangeEnd"))):
    el.getparent().remove(el)
for el in list(body.iter(qn("w:commentReference"))):
    rr = el.getparent()
    rr.getparent().remove(rr)

# Remove the template's italic instruction lines (grey 444444 italic guidance), keeping captions and the declaration.
removed = 0
for p_ in list(doc.paragraphs):
    rs = [r for r in p_.runs if r.text.strip()]
    if p_._p.getparent() is body and rs and all(r.italic and r.font.color is not None and r.font.color.type is not None
                                                 and str(r.font.color.rgb) == "444444" for r in rs):
        if p_.text.strip().startswith("I declare"):
            continue
        drop(p_)
        removed += 1
print("guidance lines removed:", removed)
for p_ in doc.paragraphs:
    if 'End of Final / Technical Report Template' in p_.text:
        drop(p_)

doc.save(OUT)

# ---------------------------------------------------------------- word counts for the checks in the template
import re as _re


def words(s):
    return len(_re.findall(r"\b[\w'-]+\b", s))


lit_start = lit_end = None
texts = [p.text for p in doc.paragraphs]
for i, t in enumerate(texts):
    if t.startswith("1.2 Literature Review"):
        lit_start = i
    if t.startswith("2. Methodology"):
        lit_end = i
lit = " ".join(texts[lit_start + 2:lit_end])
lit_tables = 0
print("saved", OUT)
print("abstract words:", words(ABSTRACT))
print("literature review words (prose, excl. guidance and Table 2):", words(lit))
print("references:", len(REFS))
