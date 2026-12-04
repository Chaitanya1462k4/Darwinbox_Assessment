"""Each check owns its evidence and its remaining ask."""
from dataclasses import dataclass
import re


@dataclass(frozen=True)
class Check:
    label: str
    status: str
    evidence: str = ""
    ask: str = ""
    assumption: str = ""


@dataclass(frozen=True)
class Analysis:
    kind: str
    checks: tuple[Check, ...]

    @property
    def missing(self) -> list[Check]:
        return [c for c in self.checks if c.status == "Missing"]

    @property
    def verdict(self) -> str:
        return "BLOCKED" if self.missing else "READY"


BUG = r"wrong|incorrect|broken|not working|fix|errors?|fails?|failing|bug|outage|crashes|asap"
GOAL = r"build|need|want|show|display|look up|track|automate|answer|report|provide|retrieve|check|fetch|allow|enable|help us|design|set up|develop|send|summari[sz]e|integrate"
USERS = r"HR team members|employees?|staff|new (?:hires?|joiners?)|managers?|recruiters?|candidates?|contractors?|associates?|team leads?|admins?|supervisors?|interns?|workers?|applicants?|HRBPs?|HR (?:team|partners?|ops|operations|reps?)|payroll team|end users?"
SYSTEM = r"Workday|Darwinbox|SAP(?: SuccessFactors)?|SuccessFactors|BambooHR|Oracle(?: HCM)?|ServiceNow|Jira|Slack|Microsoft Teams|(?-i:Teams)|SharePoint|Salesforce|Zoho People|ADP|Greenhouse|Okta|Google Sheets|Excel|PeopleSoft|UKG|HiBob|HRIS|(?-i:(?!The |Via |Use |Our |REST |Read |Using )[A-Z][\w-]+ (?:API|portal|database))"
ACCESS = r"api keys?|API access (?:is )?(?:available|granted)|REST API|test account|API credentials?|tokens?|OAuth2?|service accounts?|sandbox|credentials?|SSO|SFTP|exports?|CSV|read[- ]only (?:API|access|account)|(?:via|using|through) (?:the )?[\w -]{0,30}API|(?:grant|provide|arrange|has|have|share|give)\w* (?:\w+ ){0,3}access|access (?:via|through|provided|available|granted)"
WRITE = r"(?:update|edit|modify|write|change|create|approve|submit|delete|remove|cancel|add|save|post|register|book|apply for|apply|file|raise|reset|issue|assign|revoke|insert|sync)(?:s|d|ing)?"
DATE = r"(?:(?:mon|tue|wed|thu|fri|sat|sun)(?:day|sday|nesday|rsday|urday)?|today|tomorrow|next (?:week|month)|end of (?:week|month)|EOW|EOD|\d{1,4}[-/]\d{1,2}(?:[-/]\d{1,4})?|\d{1,2}(?:st|nd|rd|th)? (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w*|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w* \d{1,2}(?:st|nd|rd|th)?)"
NAME = r"(?-i:[A-Z][a-z'-]+(?: [A-Z][a-z'-]+)?)"
TESTER = rf"(?:tester|UAT(?: owner| lead)?|test owner|tested by|testing by)\s*(?:is|:|-|=)?\s*{NAME}|{NAME} (?:from \w+ )?(?:(?:will|can|to|shall) (?:do |handle |run )?(?:test|validate|verify|UAT|sign off)|is (?:our |the )?tester)"


def find(pattern: str, text: str) -> str:
    match = re.search(rf"\b(?:{pattern})\b", text, re.I)
    return match[0] if match else ""


def join(*parts: str) -> str:
    return " · ".join(dict.fromkeys(p for p in parts if p))


def check(label: str, evidence: str, question: str) -> Check:
    return Check(label, "Present", evidence) if evidence else Check(label, "Missing", ask=question)


def systems(text: str) -> Check:
    names = join(*(m[0] for m in re.finditer(rf"\b(?:{SYSTEM})\b", text, re.I)))
    access = find(ACCESS, text)
    if find(r"no (?:API |sandbox )?access|access (?:TBD|unknown|pending|not available)", text):
        access = ""
    if find(r"no (?:external )?(?:systems?|integrations?|API) (?:required|needed)", text):
        return Check("Systems & access", "Present", find(r"no (?:external )?(?:systems?|integrations?|API) (?:required|needed)", text))
    if names and access:
        return Check("Systems & access", "Present", join(names, access))
    if names or access:
        gap = "access method" if names else "source system"
        return Check("Systems & access", "Partial", names or access, assumption=f"Confirm the {gap}.")
    return check("Systems & access", "", "Which system should we request access to?")


def approvals(text: str) -> Check:
    # Building a bot and discussing changes are not data mutations.
    action = ""
    for part in re.split(r"[.;\n,]|\bbut\b", text, flags=re.I):
        clean = re.sub(r"\b(?:create|add|write) (?:an? |the )?(?:new )?(?:onboarding |leave |HR |policy )?(?:bot|assistant|tool|dashboard|report|chatbot|feature|script)\b|(?:recent|last|any|no) changes?|policy change|(?:recent|after|since|last) (?:the |a )?(?:policy |system )?update|write access|change history", "", part, flags=re.I)
        if find(r"do not|never|must not|don't|cannot|without (?:changing|writing|updating|creating|deleting)|no (?:writes?|updates?|changes?)", clean):
            continue
        if find(WRITE, clean) or find(r"writing|updating|creating|deleting|submitting|applying for|approving", clean):
            action = part.strip()
            break
    if not action:
        return Check("Write approvals", "N/A", find(r"read[- ]only|no writes?", text))
    policy = find(r"(?:manager|HR|supervisor|director) (?:sign[- ]off|authorization)|(?:no|without|requires?|needs?|with|after|pending|before|following|only with|subject to) (?:\w+ ){0,3}approvals?|approval (?:by|from|is required|not required|is not needed|required)|(?:manager|HR|supervisor|lead|admin|director|approver) (?:must |will |can )?approves?|approved by \w+|approver\s*:\s*\w+|(?:manager|HR|supervisor) approval", text)
    # An explicitly unresolved approver overrides a general approval requirement.
    unresolved = find(
        r"(?:approver|approval(?: process)?)(?:\s*:\s*| (?:is )?(?:still )?)"
        r"(?:TBD|unknown|pending|unclear|not (?:yet )?(?:known|assigned|confirmed))"
        r"|no approval (?:mentioned|details)", text)
    if policy and not unresolved:
        return Check("Write approvals", "Present", join(action, policy if policy not in action else ""))
    evidence = join(action, unresolved if unresolved not in action else "")
    return Check("Write approvals", "Missing", evidence, "Who must authorize the change before it is saved?")


def timeline(parts: list[str]) -> Check:
    tester = next((find(TESTER, p) for p in parts if find(TESTER, p)), "")
    dates = [p for p in parts if find(DATE, p)]
    # Incident onset alone is not a delivery deadline.
    date = next((p for p in dates if find(r"by|due|deadline|target|test|UAT|launch|deliver|needed|go live|go-live", p)), "")
    if not date:
        date = next((p for p in dates if not find(r"since|started|began|changed|happens|after|first seen", p)), "")
    soft = find(r"no rush|no hurry|whenever|not urgent|no deadline", " ".join(parts))
    evidence = join(tester if tester not in date else "", date, soft)
    if tester and date and not soft:
        return Check("Tester & dates", "Present", evidence)
    if tester or date:
        gaps = []
        if not tester:
            gaps.append("the named tester")
        if not date:
            gaps.append("the target date")
        elif soft:
            gaps.append("whether the date is firm")
        gap = " and ".join(gaps)
        return Check("Tester & dates", "Partial", evidence, assumption=f"Confirm {gap}.")
    return check("Tester & dates", "", "Who will test the result?")


def examples(text: str, parts: list[str], bug: bool) -> Check:
    # Generic complaints don't count as observed outputs.
    observed = r"actual(?: answer| output| result)?|wrong answer|returns?|shows?|says?|replies|gives?|gave|got|responds|displays?|answered|returned|showed|said"
    desired = r"expected(?: answer| output| result)?|should(?: be| say| return| show| display)?|instead of|correct answer"
    if not bug:
        desired += "|output"

    def example_line(pattern: str) -> str:
        for part in parts:
            # A marker must be followed by a value, not a generic complaint.
            match = re.search(rf"\b(?:{pattern})\b(?:\s*[:=-]\s*|\s+)(.+)", part, re.I)
            if match and not re.match(r"(?:wrong|incorrect|errors?|unknown|TBD|missing|not provided|be correct)\b", match[1], re.I):
                return part
        return ""

    actual = example_line(observed)
    expected = example_line(desired)
    pair = re.search(r"[^.;\n]{1,90}(?:->|=>|→)[^.;\n]+", text)
    if bug and pair and find("wrong|actual", pair[0]) and find("expected|correct answer", pair[0]):
        return Check("Examples", "Present", pair[0].strip())
    if pair and not bug:
        return Check("Examples", "Present", pair[0].strip())
    if bug:
        if actual and expected:
            return Check("Examples", "Present", join(actual, expected))
        ask = "What answer should the bot have given?" if actual else "What exact incorrect response did you see?"
        if not actual and not expected:
            ask = "Could you share one example comparing the incorrect and expected answers?"
        return Check("Examples", "Missing", actual or expected, ask)
    sample = next((p for p in parts if find(r"example|e\.g|sample|input|asks?|query|prompt", p) or "?" in p), "")
    output = expected or actual
    if sample and output and (sample != output or find(r"input|asks?|query|prompt", sample) or "?" in sample):
        return Check("Examples", "Present", join(sample, output))
    if sample or output:
        return Check("Examples", "Partial", sample or output, assumption="Confirm the corresponding " + ("output." if sample else "input."))
    return check("Examples", "", "Could you share one example of a request and its ideal result?")


def analyze(raw: str) -> Analysis:
    text = re.sub(r"[ \t]+", " ", raw.strip())
    parts = [p.strip() for p in re.split(r"(?<=[.!?;])\s+|\n+", text) if p.strip()]
    # A reported output comparison can describe a bug without saying "wrong".
    comparison = next((p for p in parts if re.search(
        r"\b(?:gives|gave|shows|returns|displays|says)\s+.+?\s+instead of\s+\S+", p, re.I)), "")
    bug = bool(comparison or find(BUG.removesuffix("|asap"), text) or (find("asap", text) and not find(GOAL, text)))
    goal = comparison or next((p for p in parts if find(f"{GOAL}|{WRITE}|{BUG}", p)
                 and len(p.split()) >= 3
                 and not re.fullmatch(r"(?i)(?:please )?(?:fix (?:it )?asap|(?:we |i )?need help(?: asap)?)[.!]?", p)), "")
    # An approver alone is not evidence of who uses the workflow.
    audience = ""
    for part in parts:
        if re.search(r"\b(?:users|audience|affected)\s*:\s*\w+", part, re.I):
            audience = part
            break
        people = [m[0] for m in re.finditer(rf"\b(?:{USERS})\b(?! (?:approval|sign-off|must approve|approves))", part, re.I)]
        if people:
            audience = join(*people)
            break
    checks = [
        check("Problem & goal", goal, "What outcome do you need?"),
        check("Affected users" if bug else "Users", audience, "Who is affected?" if bug else "Who will use this?"),
        examples(text, parts, bug),
        systems(text),
        approvals(text),
        timeline(parts),
    ]
    if bug:
        for label, pattern, ask in [
            ("When it happens", r"since|whenever|every|started|began|always|intermittently|daily|on login|when|after login|yesterday|each time|only on|first seen|at \d+|after (?:the |a )?(?:release|update|deployment)", "When does the issue occur?"),
            ("Recent changes", r"recent (?:\w+ ){0,2}(?:changes?|updates?|deployments?|releases?)|nothing changed|no (?:known )?changes?|changed|deployed|rolled out|after (?:the |a )?(?:release|update|migration|deployment)|last release", "Has anything changed recently?"),
        ]:
            evidence = next((p for p in parts if find(pattern, p)), "")
            checks.append(check(label, evidence, ask))
    return Analysis("Bug/fix" if bug else "New build", tuple(checks))
