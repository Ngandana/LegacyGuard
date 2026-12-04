r"""Builds the presentation deck (with speaker notes) and a short presenter's guide.

Format from the lecturer (Dr Hendricks): about 10 minutes per student on MS Teams =
5-7 minutes presenting + live demo, then 3 minutes of questions.
Structure follows the recommended template: Introduction/Problem, Design choices,
Live demo, Results, Reflection, Conclusion/Shortcomings/Next steps.

Run: backend\.venv\Scripts\python docs\build_presentation.py
"""
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor as PC
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt as PPt

HERE = Path(__file__).resolve().parent
EV = HERE / "evidence"
NAVY, BLUE, GREEN, AMBER, RED, INK, MUTE, BG, WHITE = (
    "1F3864", "2E75B6", "2E7D32", "B26A00", "B3261E", "1B1F27", "5B6472", "F4F6FA", "FFFFFF")

# ------------------------------------------------------------------ the script (single source of truth)
# Spoken text is in plain English, short sentences. [Square brackets] are actions, not words.
SLIDES = [
    dict(t="Title", time="0:15", say=(
        "Good day. I am Sibabalwe Ngandana. My project is LegacyGuard. It helps small South African software teams "
        "find and fix security problems in old Java code, with a person always in control.")),
    dict(t="The problem", time="0:40", say=(
        "Many small South African teams look after old Java systems. These systems often have the same weaknesses: "
        "passwords written in the code, unsafe database queries, and pages with no access check. "
        "These teams have no security expert. Cloud AI costs money. And an AI that changes code by itself is hard to trust. "
        "So my question was: can an AI help fix these problems safely, cheaply, and with a person approving every change?")),
    dict(t="Design and architecture", time="0:50", say=(
        "I built LegacyGuard as a pipeline of five steps. One: scan the project. Two: find the weaknesses. "
        "Three: the AI explains each one and proposes a fix. Four: the fix is tested on a separate git branch. "
        "Five: a person approves or rejects it. Only this last step can merge code. "
        "I chose a pipeline because each step can be tested alone, and the human step cannot be skipped. "
        "Everything is saved in a tamper-evident audit log. "
        "I worked in short cycles: build one part, test it, fix the defects, repeat. "
        "That suited a one-person project, because the testing kept changing my design.")),
    dict(t="Live demonstration", time="2:00", say=(
        "Now the live demonstration. [Switch to the dashboard.] "
        "I paste the path of my real project and click Trigger scan. [Click.] "
        "In about three seconds it finds twenty problems. [Click the Root causes tab.] "
        "These twenty come from only three causes, so a reviewer makes three decisions, not twenty. "
        "[Go back to Findings. Open the password finding in application.properties.] "
        "The tool explains why it matters and shows the exact change. The green tick means the fix was tested on its own "
        "branch. The secret value is hidden. "
        "[Click Approve and Merge.] I am the reviewer, so I approve. Only now does the code merge. "
        "[Click View audit trail.] Every step is recorded, and the log checks itself. It says valid. "
        "[Open a Missing Authorization finding.] Here there is no fix. The tool says honestly that a person must decide, "
        "because adding access control is a design decision. [Switch back to the slides.]")),
    dict(t="Results and evaluation", time="1:15", say=(
        "How did I test it? Twelve automated tests all pass. I also ran four experiments. "
        "First, detection. On a test set with thirteen planted defects, I found all thirteen with no false alarms. "
        "But I tuned the rules on that same set, so this score is optimistic. "
        "Second, and most important. My first check was circular. It used the same scanner to check the fix, "
        "and it accepted all twelve fixes. When I added a real build and test step, only six of thirteen passed. "
        "That made the tool more honest. "
        "Third, on my real project, seventeen of twenty findings need a design change. "
        "So the tool sends them to a person instead of guessing.")),
    dict(t="Objectives", time="0:45", say=(
        "Against my five objectives, three are met and two are partly met. "
        "Detecting and explaining on real code is met, but the detection is pattern based. "
        "Verified fixes are partly met: verified means the fix builds, not that it is secure. "
        "The audit log is partly met: it is tamper-evident, not tamper-proof. "
        "The working prototype and the traceability matrix are met. "
        "Of thirteen requirements, ten are fully done and three are partly done.")),
    dict(t="Reflection, next steps, conclusion", time="0:45", say=(
        "What I learned: checking a fix with the same tool that found the problem is not real checking. "
        "Testing found my biggest mistakes, so next time I would test earlier. "
        "The limits: the login is a placeholder, and no developers have tested it yet. "
        "Next steps: a real login, a protected audit log, a fair test set from another person, "
        "and a user test with South African developers. "
        "To conclude: an AI can help fix legacy code safely when the AI explains, a build step checks, and a person decides. "
        "Thank you. I am happy to take questions.")),
]

# Short answers for the 3-minute question time (the lecturer said to expect architecture and methodology).
QA = [
    ("Why this architecture and not something else?",
     "A pipeline lets me test each step alone, and it makes the human approval step impossible to skip. "
     "The staging code has no merge function at all."),
    ("Why this development method?",
     "I used short build, test and fix cycles. With one person, the experiments kept changing the design. "
     "For example, they showed my first check was circular, so I added the build gate. "
     "A fixed Waterfall plan could not have reacted to that. [Check this matches your Design Phase document.]"),
    ("Does 'verified' mean the fix is secure?",
     "No. It means the finding is gone, the project still builds, and the tests pass. "
     "A weak but compilable fix could still pass. That is why a person must approve."),
    ("How accurate is the detection?",
     "13 of 13 on my test set, but I tuned on the same set, so it is optimistic. "
     "Before tuning it was 0.86 precision and 0.92 recall. It needs a test set from another person."),
    ("Why a local AI model, and why templates first?",
     "Cost, privacy and weak internet. In my test the local model verified 2 of 12 fixes, and templates verified 6 of 12. "
     "So templates write the fixes and the AI explains."),
    ("Is it ready for real use?",
     "No. It is a prototype. The login is a placeholder and there was no user test. "
     "It proves the design works and measures how it behaves."),
    ("What was your biggest lesson?",
     "Do not verify a fix with the same tool that found the problem. "
     "The build gate changed the result from 12 of 12 accepted to 6 of 13."),
]

NUMBERS = [
    "Tests: 12 of 12 pass, 83% coverage. 14 defects logged, 6 open issues.",
    "Detection: 13 of 13 after tuning (optimistic). Before tuning: 0.86 precision, 0.92 recall.",
    "Build gate: scanner-only check accepted 12 of 12. With the gate, 6 of 13 verified.",
    "Local AI vs templates: 2 of 12 versus 6 of 12 verified.",
    "Real project: 20 findings, 3 root causes, 3 verified fixes, 17 sent to a person.",
    "Requirements: 13 total, 10 done, 3 partly done. Objectives: 3 met, 2 partly met.",
]

# ------------------------------------------------------------------ backup screenshots (cropped to the real page)
for src, dst in (("demo_finding_fixed.png", "demo_fixed_crop.png"), ("demo_finding_escalated.png", "demo_escalated_crop.png")):
    im = Image.open(EV / src)
    # Keep only the finding panel (right of the list, below the summary tiles) so the text is readable on a slide.
    im.crop((368, 290, 1600, min(1098, im.height))).save(EV / dst)

# ------------------------------------------------------------------ pptx helpers
prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
SW, SH = 13.333, 7.5


def col(h):
    return PC.from_string(h)


def box(slide, x, y, w, h, fill=None, line=None, shape=MSO_SHAPE.RECTANGLE, radius=None):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill:
        s.fill.solid()
        s.fill.fore_color.rgb = col(fill)
    else:
        s.fill.background()
    if line:
        s.line.color.rgb = col(line)
        s.line.width = PPt(1)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    if radius is not None and shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    return s


def text(slide, x, y, w, h, content, size=18, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         shape=None, spacing=1.05):
    tf = (shape or slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))).text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.08)
    tf.margin_top = tf.margin_bottom = Inches(0.04)
    lines = content if isinstance(content, list) else [content]
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        runs = ln if isinstance(ln, list) else [(ln, bold)]
        for t_, b_ in runs:
            r = p.add_run()
            r.text = t_
            r.font.size, r.font.bold, r.font.name = PPt(size), b_, "Calibri"
            r.font.color.rgb = col(color)
    return tf


def new_slide(i, title, notes):
    s = prs.slides.add_slide(BLANK)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = col(BG)
    box(s, 0, 0, SW, 1.05, NAVY)
    box(s, 0, 1.05, SW, 0.06, BLUE)
    text(s, 0.55, 0.12, 11.6, 0.85, title, size=30, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, SW - 1.4, SH - 0.45, 1.0, 0.3, f"{i}", size=11, color=MUTE, align=PP_ALIGN.RIGHT)
    text(s, 0.55, SH - 0.45, 9, 0.3, "LegacyGuard  |  S. Ngandana  |  220193894  |  PGDip ICT Capstone", size=11, color=MUTE)
    s.notes_slide.notes_text_frame.text = notes
    return s


def card(slide, x, y, w, h, head, body, accent=BLUE, head_size=22, body_size=18):
    box(slide, x, y, w, h, WHITE, "D5DAE3", MSO_SHAPE.ROUNDED_RECTANGLE, 0.06)
    box(slide, x, y, 0.1, h, accent)
    text(slide, x + 0.3, y + 0.12, w - 0.5, 0.5, head, size=head_size, color=NAVY, bold=True)
    text(slide, x + 0.3, y + 0.75, w - 0.5, h - 0.85, body, size=body_size, color=INK)


def bullets(slide, x, y, w, items, size=19, dot=BLUE, step=0.62):
    for k, it in enumerate(items):
        box(slide, x, y + k * step + 0.14, 0.12, 0.12, dot, shape=MSO_SHAPE.OVAL)
        text(slide, x + 0.25, y + k * step, w - 0.25, step, it, size=size, color=INK)


def pill(slide, x, y, w, label, fill, size=14, h=0.4):
    s = box(slide, x, y, w, h, fill, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    text(slide, 0, 0, 0, 0, label, size=size, color=WHITE, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
         shape=s)


def stat(slide, x, y, w, big, small, color=NAVY, h=1.7):
    box(slide, x, y, w, h, WHITE, "D5DAE3", MSO_SHAPE.ROUNDED_RECTANGLE, 0.08)
    text(slide, x, y + 0.12, w, 0.85, big, size=40, color=color, bold=True, align=PP_ALIGN.CENTER)
    text(slide, x + 0.12, y + 0.98, w - 0.24, h - 1.0, small, size=15, color=MUTE, align=PP_ALIGN.CENTER)


# ------------------------------------------------------------------ slides
# 1 Title
s = prs.slides.add_slide(BLANK)
s.background.fill.solid()
s.background.fill.fore_color.rgb = col(NAVY)
box(s, 0.7, 2.2, 0.12, 2.4, BLUE)
text(s, 1.05, 1.6, 11, 1.0, "LegacyGuard", size=60, color=WHITE, bold=True)
text(s, 1.05, 2.75, 11, 1.4, "An agentic AI tool that finds and fixes security weaknesses in legacy Java code, "
     "with a human always in control", size=26, color="D6E4F7")
text(s, 1.05, 4.6, 11, 1.4, [[("Sibabalwe Ngandana", True), ("  |  220193894", False)],
                              "Supervisor: Dr Didi  |  Stream: Application Development",
                              "Postgraduate Diploma in ICT: Capstone Project, 2026"], size=18, color=WHITE)
text(s, 1.05, 6.6, 11, 0.4, "Agentic AI-Based Development Tool for the South African Software Industry", size=14,
     color="9FB6D6")
s.notes_slide.notes_text_frame.text = SLIDES[0]["say"]

# 2 Problem
s = new_slide(2, "The problem", SLIDES[1]["say"])
card(s, 0.6, 1.5, 3.95, 3.5, "Known weaknesses",
     ["Passwords in the code", "Unsafe database queries", "Pages with no access check"])
card(s, 4.7, 1.5, 3.95, 3.5, "No expert, little money",
     ["No security specialist on the team", "Cloud AI is paid per use", "Power and internet can fail"])
card(s, 8.8, 1.5, 3.95, 3.5, "Trust",
     ["Developers will not accept an AI that edits code on its own"])
box(s, 0.6, 5.4, 12.15, 1.3, NAVY, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.12)
text(s, 0.8, 5.4, 11.75, 1.3, "Can an AI help fix these weaknesses safely, cheaply, and with a person approving every change?",
     size=24, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.CENTER)

# 3 Design
s = new_slide(3, "Design: a five-step pipeline", SLIDES[2]["say"])
mods = [("1", "Scan", "Accept the project, check it is allowed", BLUE),
        ("2", "Find", "Static analysis: 4 weakness types", BLUE),
        ("3", "Explain", "AI explains and proposes a fix", BLUE),
        ("4", "Test", "Fix on its own git branch; re-scan; build and test", BLUE),
        ("5", "Decide", "Person approves or rejects. The only merge step", GREEN)]
bw, gap = 2.25, 0.225
for k, (n, h, b, c) in enumerate(mods):
    x = 0.6 + k * (bw + gap)
    box(s, x, 1.55, bw, 2.9, WHITE, c, MSO_SHAPE.ROUNDED_RECTANGLE, 0.06)
    box(s, x, 1.55, bw, 0.6, c, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.2)
    text(s, x, 1.57, bw, 0.56, n, size=24, color=WHITE, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 0.05, 2.3, bw - 0.1, 0.6, h, size=24, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
    text(s, x + 0.12, 3.0, bw - 0.24, 1.4, b, size=16, color=INK, align=PP_ALIGN.CENTER)
    if k < 4:
        box(s, x + bw + 0.01, 2.85, gap - 0.02, 0.3, MUTE, shape=MSO_SHAPE.RIGHT_ARROW)
box(s, 0.6, 4.7, 12.15, 0.75, NAVY, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.15)
text(s, 0.6, 4.7, 12.15, 0.75, "Audit trail: every action saved in a tamper-evident hash chain", size=20, color=WHITE,
     bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.6, 5.7, 12.15, 1.1, [[("Why a pipeline: ", True), ("each step can be tested alone, and the human step cannot be skipped.", False)],
                               [("Method: ", True), ("short cycles of build, test, fix, repeat. ", False),
                                ("Tools: ", True), ("FastAPI, React, git worktrees, Maven.", False)]],
     size=18, color=INK, spacing=1.2)

# 4 Demo
s = new_slide(4, "Live demonstration", SLIDES[3]["say"])
steps = ["Scan my real project",
         "20 findings become 3 root causes",
         "Open the password finding: explanation, change, green tick",
         "Approve and merge (reviewer only)",
         "View the audit trail: chain is valid",
         "Open a controller finding: honestly not auto-fixed"]
for k, st_ in enumerate(steps):
    y = 1.5 + k * 0.9
    c = box(s, 0.7, y, 0.62, 0.62, BLUE, shape=MSO_SHAPE.OVAL)
    text(s, 0, 0, 0, 0, str(k + 1), size=20, color=WHITE, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, shape=c)
    text(s, 1.55, y - 0.02, 7.2, 0.7, st_, size=21, color=INK, anchor=MSO_ANCHOR.MIDDLE)
box(s, 9.1, 1.5, 3.65, 4.5, NAVY, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06)
text(s, 9.3, 1.65, 3.3, 0.5, "Watch for", size=22, color=WHITE, bold=True)
text(s, 9.3, 2.25, 3.3, 3.7, ["Secret value is hidden", "Green tick = fix tested", "Only the reviewer merges",
                              "No fake fixes"], size=18, color="D6E4F7", spacing=1.35)

# 5 Results
s = new_slide(5, "Results and evaluation", SLIDES[4]["say"])
stat(s, 0.6, 1.5, 2.9, "12 / 12", "automated tests pass (83% coverage)", h=1.95)
stat(s, 3.67, 1.5, 2.9, "13 / 13", "planted defects found (optimistic: tuned on the same set)", AMBER, h=1.95)
stat(s, 6.74, 1.5, 2.9, "12 \u2192 6", "fixes accepted once a real build gate was added", RED, h=1.95)
stat(s, 9.81, 1.5, 2.94, "17 / 20", "real findings sent to a person, not guessed", GREEN, h=1.95)
box(s, 0.6, 3.75, 12.15, 1.3, NAVY, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.1)
text(s, 0.8, 3.75, 11.75, 1.3, [[("Key finding: ", True), ("checking a fix with the same scanner that found the problem is circular. "
                                  "The build gate rejected fixes that did not compile.", False)]],
     size=22, color=WHITE, anchor=MSO_ANCHOR.MIDDLE, spacing=1.1)
bullets(s, 0.7, 5.3, 12.0, ["Tested at three levels: unit and integration, four system experiments, a defect log",
                            "Not done: a user test with developers"], size=19, step=0.6)

# 6 Objectives
s = new_slide(6, "Were the objectives met?", SLIDES[5]["say"])
objs = [("1. Detect and explain on real code", "Met", GREEN, "Pattern-based detection"),
        ("2. Verified fixes, no automatic merge", "Partly met", AMBER, "Verified means builds, not secure"),
        ("3. Tamper-evident audit trail", "Partly met", AMBER, "Not tamper-proof; trust not tested"),
        ("4. Working prototype and review flow", "Met", GREEN, "Placeholder login"),
        ("5. Requirements traceability", "Met", GREEN, "10 of 13 done, 3 partly")]
for k, (o, v, c, why) in enumerate(objs):
    y = 1.5 + k * 1.05
    box(s, 0.6, y, 12.15, 0.92, WHITE, "D5DAE3", MSO_SHAPE.ROUNDED_RECTANGLE, 0.1)
    text(s, 0.85, y, 5.6, 0.92, o, size=20, color=NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    pill(s, 6.55, y + 0.26, 1.9, v, c, size=15)
    text(s, 8.65, y, 4.0, 0.92, why, size=16, color=MUTE, anchor=MSO_ANCHOR.MIDDLE)

# 7 Reflection / next steps / conclusion
s = new_slide(7, "Reflection, next steps, conclusion", SLIDES[6]["say"])
cols = [("What I learned", BLUE, ["Do not check a fix with the tool that found it", "Testing found my biggest mistakes: test earlier"]),
        ("Limits", RED, ["Placeholder login", "No test with developers", "Verified is not the same as secure"]),
        ("Next steps", GREEN, ["Real login", "Protected audit log", "Test set from another person", "User test with SA developers"])]
for k, (h, c, items) in enumerate(cols):
    x = 0.6 + k * 4.1
    box(s, x, 1.5, 3.95, 3.7, WHITE, "D5DAE3", MSO_SHAPE.ROUNDED_RECTANGLE, 0.04)
    box(s, x, 1.5, 3.95, 0.6, c, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.2)
    text(s, x, 1.5, 3.95, 0.6, h, size=22, color=WHITE, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    for j, it in enumerate(items):
        text(s, x + 0.25, 2.3 + j * 0.72, 3.5, 0.7, "\u2022  " + it, size=17, color=INK)
box(s, 0.6, 5.5, 12.15, 1.0, NAVY, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.12)
text(s, 0.8, 5.5, 11.75, 1.0, "An AI can help fix legacy code safely when the AI explains, a build step checks, and a person decides.",
     size=22, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.CENTER)
text(s, 0.6, 6.6, 12.15, 0.5, "Thank you. Questions?   |   github.com/Ngandana/LegacyGuard", size=20, color=NAVY, bold=True,
     align=PP_ALIGN.CENTER)

# 8-9 Backup screenshots (not spoken)
backup = [("Backup: a fix that passed verification", "demo_fixed_crop.png",
           ["1  Root cause and POPIA flag", "2  Exact change, staged on its own branch", "3  Green tick: re-scan and build passed",
            "4  Approve is enabled only after the tick"]),
          ("Backup: a finding sent to a person", "demo_escalated_crop.png",
           ["1  Explained, but no fix is produced", "2  Honest message instead of a guess", "3  Approve stays disabled"])]
for k, (title, img, notes) in enumerate(backup):
    s = new_slide(8 + k, title, "BACKUP ONLY. Use if the live demo fails. Say: 'Here is the same screen from my rehearsal.'")
    s.shapes.add_picture(str(EV / img), Inches(0.55), Inches(1.3), height=Inches(5.55))
    box(s, 9.3, 1.3, 3.5, 5.55, WHITE, "D5DAE3", MSO_SHAPE.ROUNDED_RECTANGLE, 0.04)
    text(s, 9.45, 1.4, 3.2, 0.5, "What to point at", size=20, color=NAVY, bold=True)
    text(s, 9.45, 2.0, 3.25, 4.7, notes, size=17, color=INK, spacing=1.35)

deck = HERE / "LegacyGuard_Presentation_v2.pptx"  # v2: the v1 file may be open in PowerPoint
prs.save(deck)
print("saved", deck)

# ------------------------------------------------------------------ presenter's guide (docx): short, plain English
d = Document()
sec = d.sections[0]
sec.left_margin = sec.right_margin = Cm(2.0)
sec.top_margin = sec.bottom_margin = Cm(1.6)
stl = d.styles["Normal"]
stl.font.name, stl.font.size = "Calibri", Pt(13)
stl.paragraph_format.space_after = Pt(4)
for n, sz, c in (("Heading 1", 17, NAVY), ("Heading 2", 13, BLUE)):
    h = d.styles[n]
    h.font.name, h.font.size, h.font.bold = "Calibri", Pt(sz), True
    h.font.color.rgb = RGBColor.from_string(c)
    h.paragraph_format.space_before = Pt(10)
    h.paragraph_format.space_after = Pt(3)


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear")
    sh.set(qn("w:fill"), fill)
    tcPr.append(sh)


def para(t, bold=False, italic=False, color=None, size=None):
    p = d.add_paragraph()
    r = p.add_run(t)
    r.bold, r.italic = bold or None, italic or None
    if color:
        r.font.color.rgb = RGBColor.from_string(color)
    if size:
        r.font.size = Pt(size)
    return p


def bl(t, lead=None):
    p = d.add_paragraph(style="List Bullet")
    if lead:
        p.add_run(lead + " ").bold = True
    p.add_run(t)
    p.paragraph_format.space_after = Pt(1)


t = d.add_paragraph()
r = t.add_run("LegacyGuard: Presenter's Guide")
r.bold, r.font.size = True, Pt(22)
r.font.color.rgb = RGBColor.from_string(NAVY)
para("Your slot on MS Teams: about 10 minutes. 5 to 7 minutes to present and demo, then 3 minutes of questions. "
     "Join 5 minutes early. Sessions run back to back, so do not be late. Read the SCRIPT aloud. "
     "Words in [brackets] are actions.", italic=True, color=MUTE)

d.add_heading("1. Before you join", level=1)
for lead, txt in [
    ("Start the system:", "open PowerShell in the project folder and run .\\run.ps1. Wait for 'Uvicorn running'."),
    ("Start clean:", "reset the clone and the database (commands below)."),
    ("Open two things:", "the dashboard at localhost:5173 and the slides in PowerPoint. Role stays on Reviewer."),
    ("Copy the path:", "C:\\Users\\USER-PC\\OneDrive\\projects\\legacyguard\\targets\\african-arts-craft"),
    ("Test Teams:", "camera, microphone, and share your whole screen, so you can switch between slides and the dashboard."),
    ("Backup plan (the lecturer asks for one):", "slides 8 and 9 are real screenshots. Also record the demo once with Win+Alt+R."),
    ("Leave Ollama off.", "The scan takes 3 seconds without it and 2.5 minutes with it."),
    ("Silence notifications. Rehearse the demo end to end once.", ""),
]:
    bl(txt, lead)
para("Reset commands (run before each attempt, and after rehearsing):", bold=True)
for c in ["git -C C:\\Users\\USER-PC\\OneDrive\\projects\\legacyguard\\targets\\african-arts-craft reset --hard b529997",
          "Remove-Item C:\\Users\\USER-PC\\OneDrive\\projects\\legacyguard\\backend\\legacyguard.db   (stop run.ps1 first, then start it again)"]:
    p = para(c, size=10.5)
    p.paragraph_format.left_indent = Cm(0.6)
para("If a fix/ branch was left behind, delete it with: git branch -D fix/legacyguard-3-a1 (inside the clone).", italic=True, color=MUTE, size=11)

d.add_heading("2. Timing (aim for about 6:30)", level=1)
tb = d.add_table(rows=1, cols=3)
tb.style = "Table Grid"
for i, h in enumerate(("Slide", "Topic", "Time")):
    c = tb.rows[0].cells[i]
    c.text = h
    c.paragraphs[0].runs[0].bold = True
    c.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
    shade(c, NAVY)
total = 0
for k, sl in enumerate(SLIDES, 1):
    row = tb.add_row().cells
    row[0].text, row[1].text, row[2].text = str(k), sl["t"], sl["time"]
    m, s_ = sl["time"].split(":")
    total += int(m) * 60 + int(s_)
row = tb.add_row().cells
row[1].text, row[2].text = "Total", f"{total // 60}:{total % 60:02d}"
for c in row:
    for p in c.paragraphs:
        for run in p.runs:
            run.bold = True
para("If you run late, skip the controller finding at the end of the demo. Do not rush the results.", italic=True, color=MUTE)

d.add_heading("3. Script", level=1)
for k, sl in enumerate(SLIDES, 1):
    d.add_heading(f"Slide {k}: {sl['t']}  ({sl['time']})", level=2)
    p = d.add_paragraph(sl["say"])
    p.paragraph_format.left_indent = Cm(0.3)
    if k == 4:
        para("If the demo fails: stay calm. Say 'Let me show the same screen from my rehearsal.' Go to slides 8 and 9, "
             "then jump to slide 5. You can also open localhost:8000/docs.", italic=True, color=RED, size=12)

d.add_heading("4. Questions (3 minutes)", level=1)
para("Answer in two or three sentences. It is fine to say 'that is a limit, and my report records it'. "
     "The lecturer said to expect questions on architecture and method.", italic=True, color=MUTE)
for q, a in QA:
    p = d.add_paragraph()
    p.add_run("Q: " + q).bold = True
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.keep_with_next = True
    pa = d.add_paragraph()
    pa.add_run("A: ").bold = True
    pa.add_run(a)
    pa.paragraph_format.left_indent = Cm(0.3)

d.add_heading("5. Numbers to remember", level=1)
for n_ in NUMBERS:
    lead, _, rest = n_.partition(":")
    bl(rest.strip(), lead + ":")

guide = HERE / "LegacyGuard_Presenter_Guide_v2.docx"
d.save(guide)
print("saved", guide, f"total {total // 60}:{total % 60:02d}")
