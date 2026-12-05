"""Split a job description into units and label each unit's requirement context.

A unit is one bullet or one sentence. Each unit gets:

  section  the kind of section it sits in: "req" (requirements), "pref"
           (nice to have), "resp" (responsibilities), "stack" (the team's tech),
           "other" (company, benefits, logistics) or "none" (no heading seen)
  context  "mandatory", "preferred" or "unspecified", tracked as spans so that
           "Python is required, Spark is a plus" labels each tool separately

The context comes from an inline marker when there is one, otherwise from the
section heading ("Nice to have: ..."). A unit with neither keeps "unspecified".
The labels are deliberately conservative: a posting with no recognizable
structure reports every mention as unspecified rather than guessing.

Known limit: a trailing predicate applies to the whole clause since the previous
marker, so "Ideally you know Airflow, GCP is required" labels both as mandatory.
Only a contrast word (but, while, ...) starts a new scope. The hand-check in
validation/ measures how often this happens in the collected postings.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

MANDATORY, PREFERRED, UNSPECIFIED = "mandatory", "preferred", "unspecified"


@dataclass
class Unit:
    text: str
    section: str
    # (start, end, context) spans covering the whole text, in order
    spans: list[tuple[int, int, str]] = field(default_factory=list)

    @property
    def context(self) -> str:
        """Coarse label of the unit: the context of its last span."""
        return self.spans[-1][2] if self.spans else UNSPECIFIED

    def context_at(self, pos: int) -> str:
        """Context of a mention that starts at character `pos`."""
        for start, end, ctx in self.spans:
            if start <= pos < end:
                return ctx
        return self.context


# --- headings -----------------------------------------------------------------------
# Specific words decide between a requirements and a nice-to-have section; generic
# words (qualifications, skills, ...) only count when no specific word is present.
_PREF_SPECIFIC = re.compile(
    r"(?i)\bnice[- ]to[- ]haves?\b|\bpreferred\b|\bbonus(?:es)?\b|\bpluses\b|\bgood to have\b|\bdesir(?:ed|able)\b"
    r"|\badvantages?\b|\bbeneficial\b|\bwould be (?:a )?(?:plus|advantage|benefit)\b|\bwish ?list\b|\boptional\b"
    r"|\bnot (?:required|essential|mandatory)\b|\blove\b|\bextra credit\b|\bif you have\b"
)
_MAND_SPECIFIC = re.compile(
    r"(?i)\brequired\b|\brequires\b|\bmust(?:[- ]have)?\b|\bminimum\b|\bbasic\b|\bnecessary\b"
    r"|\bessential(?! (?:duties|functions|job functions))\b|\beligibility\b|\bprerequisites?\b"
    r"|\bwhat you(?:'ll| will|) need\b|\blooking for\b|\bwe (?:expect|need)\b|\byou (?:have|bring|possess|offer)\b"
    r"|\bwhat you bring\b|\bwho you are\b|\byou are\b|\bwhat it takes\b|\bprofile\b|\babout you\b"
    r"|\bkey (?:skills|requirements)\b|\bsuccessful candidates?\b|\bideal (?:candidate|profile|person|fit|applicant)\b"
    r"|\bis this you\b"
)
_MAND_GENERIC = re.compile(
    r"(?i)\bqualifications?\b|\brequirements?\b|\bskills?\b|\bexperience\b|\bbackground\b|\bcriteria\b"
    r"|\bcompetenc(?:y|ies)\b|\btech(?:nical)?\b|\bexpertise\b|\bcapabilit|\byou:\s*$"
)
_RESP = re.compile(
    r"(?i)\bresponsibilit(?:y|ies)\b|\bduties\b|\bwhat you(?:'ll| will|) (?:do|be doing)\b|\bwhat you do\b"
    r"|\b(?:the|this|about the) (?:role|job|position)\b|\brole (?:description|overview|summary)\b"
    r"|\byour (?:mission|day-to-day|tasks|impact|focus|role|work|opportunity)\b|\bday.to.day\b|\btasks\b"
    r"|\bkey (?:tasks|activities)\b|\bjob (?:description|duties|summary)\b|\byou will\b"
    r"|\byou'?ll (?:own|work on|be responsible|lead|build|design|develop)\b|\byour responsibilities\b"
    r"|\bkey responsibilities\b|\bmission\b|\bwhat awaits you\b|\bwhat you(?:'ll| will) own\b|\brole overview\b"
    r"|\bwhat the job\b|\bexpectations\b|\bopportunity\b"
)
_STACK = re.compile(
    r"(?i)\bstack\b|\btooling\b|\btools we (?:use|work with)\b|\btools you(?:'ll| will) (?:use|work with)\b|\bour tech\b"
    r"|\btechnology stack\b|\btech(?:nology)? (?:we|you)\b|\bwhat you(?:'ll| will) work with\b"
    r"|\bour (?:data )?platform\b|\bour tools\b|\bwhat we use\b|\bwe use\b|\btech we use\b"
)
_OTHER = re.compile(
    r"(?i)\babout\b|\bwho we are\b|\bwhy\b|\bbenefits\b|\boffer\b|\bperks\b|\bcompensation\b|\bsalary\b"
    r"|\bculture\b|\bvalues\b|\bvision\b|\bequal\b|\bdiversity\b|\bvisa\b|\brelocat"
    r"|\bhow to apply\b|\bapply\b|\bprocess\b|\binterview\b|\bpackage\b|\blocation\b|\bremote\b"
    r"|\bhybrid\b|\boverview\b|\bsummary\b|\bcompany\b|\bteam\b|\binformation\b"
)
_KNOWN = (_PREF_SPECIFIC, _MAND_SPECIFIC, _MAND_GENERIC, _RESP, _STACK, _OTHER)

_HEADING_MAX = 70
_BULLET = re.compile(r"^\s*(?:[-*\u2022\u25aa\u25e6\u00b7\u2013\u2014\u2713\u2714\u00d8o]|\d{1,2}[.)]|[a-z][.)])\s+")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'\u201c(\[])")
# Abbreviations whose period must not end a sentence.
_ABBREV = re.compile(r"\b(?:e\.g\.|i\.e\.|etc\.|vs\.|cf\.)")
_ABBREV_MARK = "\ue000"
_CONTRAST = re.compile(r"(?i)\b(?:but|while|whereas|although|though|yet|however)\b")

# --- inline markers -------------------------------------------------------------------
# A "forward" marker labels the text after it ("Ideally you know Airflow"). A
# "back" marker labels the text before it ("Airflow is a plus"), and then
# continues forward like a forward marker until the next marker.
_LEAD_LIST = (
    r"nice[- ]to[- ]haves?|bonus(?:es| points)?|pluses|preferred|preferably|ideally|optional|desired"
    r"|advantages?|good to have|a plus|a bonus|would be a plus|extra credit|wish ?list"
)
_FWD: tuple[tuple[str, re.Pattern], ...] = (
    (PREFERRED, re.compile(r"(?i)^\W*(?:" + _LEAD_LIST + r")\b[\w\s/&(),']{0,30}:")),
    (PREFERRED, re.compile(r"(?i)\bpreferably\b|\bideally\b|\boptional(?:ly)?\b")),
    (PREFERRED, re.compile(r"(?i)\bit (?:would|'?d|will) be (?:great|nice|good|helpful|useful|awesome|amazing|wonderful|a bonus|a plus|beneficial)\b")),
    (PREFERRED, re.compile(r"(?i)\b(?:if|when) you (?:have|had|know|are familiar with|'re familiar with|bring)\b")),
    (PREFERRED, re.compile(r"(?i)\bwe'?d (?:also |really |also really )?(?:love|like|appreciate)\b")),
    (MANDATORY, re.compile(r"(?i)^\W*(?:requirements?|required|must[- ]haves?|minimum|basic qualifications|key requirements|essential)\b[\w\s/&(),']{0,30}:")),
    (MANDATORY, re.compile(r"(?i)\b(?:must|need to|has to|have to)\b")),
    (MANDATORY, re.compile(r"(?i)\bwe (?:require|need|expect)\b")),
    (MANDATORY, re.compile(r"(?i)\byou (?:must|need to|are expected to|should have|will have)\b")),
    (MANDATORY, re.compile(r"(?i)\b(?:at least|minimum of|a minimum of)\s+(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)\b")),
)
_BACK: tuple[tuple[str, re.Pattern], ...] = (
    (PREFERRED, re.compile(r"(?i)\b(?:is|are|was|were|would be|will be|'?s|'?re)\s+(?:a |an |not a )?(?:\w+[- ]){0,2}(?:plus|bonus|advantage|asset|benefit|pre)\b")),
    (PREFERRED, re.compile(r"(?i)\b(?:is|are|would be|will be|'?s|'?re)\s+(?:preferred|desired|desirable|beneficial|appreciated|welcome[ds]?|helpful|useful|nice[- ]to[- ]have|good to have|optional)\b")),
    (PREFERRED, re.compile(r"(?i)\b(?:a|an|the|added|big|huge|real|great|major|strong|definite|nice|massive|welcome)\s+(?:plus|bonus|advantage|asset)\b")),
    (PREFERRED, re.compile(r"(?i)\bpreferred\b")),
    (PREFERRED, re.compile(r"(?i)\b(?:nice|good)[- ]to[- ]have\b")),
    (PREFERRED, re.compile(r"(?i)\bnot (?:required|necessary|essential|mandatory)\b")),
    (PREFERRED, re.compile(r"(?i)\b(?:optional|desirable|desired|beneficial|appreciated)\b")),
    (PREFERRED, re.compile(r"(?i)\bconsidered an? (?:asset|advantage|plus|bonus)\b|\bcome in handy\b")),
    (MANDATORY, re.compile(r"(?i)\b(?:is|are|would be|will be|'?s|'?re)\s+(?:required|essential|mandatory|necessary|a must|needed|expected|non[- ]negotiable)\b")),
    (MANDATORY, re.compile(r"(?i)\b(?:required|mandatory|prerequisite|non[- ]negotiable)\b")),
    (MANDATORY, re.compile(r"(?i)\bmust[- ]have\b|\bis a must\b")),
    (MANDATORY, re.compile(r"(?i)\bessential\b(?! (?:duties|functions|job functions))")),
    (MANDATORY, re.compile(r"(?i)\bnecessary\b")),
)

_OPENS_WITH_REQUIREMENTS = re.compile(
    r"^(?:key |basic |minimum |must[- ]have |job |role |technical |core |main |essential )?requirements?\b")
_CLAUSE_START = re.compile(r"[;:]")
_SECTION_CONTEXT = {"req": MANDATORY, "pref": PREFERRED}


def classify_heading(text: str) -> str:
    """Map a heading to a section kind."""
    t = " ".join(text.strip().rstrip(":").split()).lower()
    pref, mand = _PREF_SPECIFIC.search(t), _MAND_SPECIFIC.search(t)
    if mand:
        return "req"
    if pref:
        # "Requirements and nice to haves" lists requirements first; "Preferred
        # qualifications" does not
        return "req" if _OPENS_WITH_REQUIREMENTS.match(t) else "pref"
    if _STACK.search(t):
        return "stack"
    if _MAND_GENERIC.search(t):
        return "req"
    if _RESP.search(t):
        return "resp"
    return "other"


def _is_heading(block: list[str]) -> bool:
    """A block is a heading when it is one short unpunctuated line, or when a
    multi-line block opens with a recognized section label."""
    first = block[0].strip()
    if not first or _BULLET.match(first) or len(first) > _HEADING_MAX:
        return False
    if len(block) == 1:
        # a short line is a heading only when it reads like one; a bare job title
        # or an opening line without a period stays part of the text
        return not first.endswith((".", "!", "?", ";", ",")) and any(rx.search(first) for rx in _KNOWN)
    return first.endswith(":") or any(rx.search(first) for rx in _KNOWN)


def _blocks(text: str) -> list[list[str]]:
    blocks: list[list[str]] = []
    current: list[str] = []
    for raw in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if raw.strip():
            current.append(raw)
        elif current:
            blocks.append(current)
            current = []
    if current:
        blocks.append(current)
    return blocks


def _items(block: list[str]) -> list[str]:
    """Join a block into items: a bullet or an unindented line starts an item, an
    indented line continues the previous one."""
    items: list[str] = []
    for raw in block:
        line = raw.strip()
        if not line:
            continue
        continuation = raw.startswith("  ") and items and not _BULLET.match(line)
        if continuation:
            items[-1] += " " + line
        else:
            m = _BULLET.match(line)
            items.append(line[m.end():].strip() if m else line)
    return items


def _split_sentences(item: str) -> list[str]:
    flat = " ".join(item.split())
    flat = _ABBREV.sub(lambda m: m.group(0).replace(".", _ABBREV_MARK), flat)
    parts = [p.replace(_ABBREV_MARK, ".").strip() for p in _SENTENCE_END.split(flat)]
    return [p for p in parts if p]


def context_spans(text: str, inherited: str) -> list[tuple[int, int, str]]:
    """Context spans of one unit, from its inline markers and the inherited one."""
    events: list[tuple[int, int, int, str]] = []  # (start, end, direction, kind); 0 forward
    for kind, rx in _FWD:
        events.extend((m.start(), m.end(), 0, kind) for m in rx.finditer(text))
    for kind, rx in _BACK:
        events.extend((m.start(), m.end(), 1, kind) for m in rx.finditer(text))
    events.sort(key=lambda e: (e[0], e[2]))

    spans: list[tuple[int, int, str]] = []
    state = inherited
    pos = 0
    for start, end, direction, kind in events:
        if start < pos:  # inside a marker already applied
            continue
        if direction == 0:
            if start > pos:
                spans.append((pos, start, state))
            pos = start
        else:
            scope = pos
            for m in _CLAUSE_START.finditer(text, pos, start):  # "Must have Python; Spark is a bonus"
                scope = max(scope, m.end())
            contrast = None
            for m in _CONTRAST.finditer(text, scope, start):
                contrast = m
            if contrast:
                scope = contrast.start()
            if scope > pos:
                spans.append((pos, scope, state))
            pos = scope
        spans.append((pos, end, kind))
        pos = end
        state = kind
    if pos < len(text):
        spans.append((pos, len(text), state))
    return spans or [(0, len(text), inherited)]


def _mid_heading(line: str, next_line: str | None) -> bool:
    """A heading that follows a paragraph without a blank line. Trusted only
    with a colon, or as a short label that a bullet list follows, so that a
    wrapped line of prose is not mistaken for one."""
    if len(line) > _HEADING_MAX or line.endswith((".", "!", "?", ";", ",")):
        return False
    if line.endswith(":"):
        return True
    if next_line is not None and _BULLET.match(next_line) and any(rx.search(line) for rx in _KNOWN):
        return True
    return len(line) <= 40 and any(rx.search(line) for rx in (_PREF_SPECIFIC, _MAND_SPECIFIC, _STACK, _OTHER))


def split_units(text: str) -> list[Unit]:
    """Split a description into labeled units."""
    units: list[Unit] = []
    section = "none"

    def add(block: list[str]) -> None:
        inherited = _SECTION_CONTEXT.get(section, UNSPECIFIED)
        for item in _items(block):
            for sentence in _split_sentences(item):
                units.append(Unit(sentence, section, context_spans(sentence, inherited)))

    for block in _blocks(text):
        if _is_heading(block):
            section = classify_heading(block[0])
            block = block[1:]
            if not block:
                continue
        run: list[str] = []
        for i, raw in enumerate(block):
            line = raw.strip()
            following = next((b.strip() for b in block[i + 1:] if b.strip()), None)
            if (not raw.startswith("  ")) and line and not _BULLET.match(line) and _mid_heading(line, following):
                add(run)
                run = []
                section = classify_heading(line)
            else:
                run.append(raw)
        add(run)
    return units


def has_section(units: list[Unit], kind: str) -> bool:
    return any(u.section == kind for u in units)
