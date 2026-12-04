from textwrap import shorten
from .analyzer import Analysis


def brief(result: Analysis) -> str:
    bug = result.kind == "Bug/fix"
    goal, users, examples, systems, approvals, tester, *context = result.checks

    def excerpt(value: str, limit: int = 105) -> str:
        return shorten(value, limit, placeholder="…") if value else "To be confirmed"

    def field(label: str, value: str) -> str:
        return f"**{label}**  \n{value}"

    scope = ("Reproduce the reported response, correct the failing case and add a regression test."
             if bug else "Prototype one end-to-end workflow for the stated audience using one verified example.")
    if approvals.status != "N/A":
        scope += " Simulate writes until authorization is verified."
    details = [f"{c.label} — {excerpt(c.evidence, 76)}" for c in context if c.evidence]
    assumptions = [c.assumption for c in result.checks if c.assumption]
    risks = []
    if systems.status != "Present":
        risks.append("Integration may stall until access is confirmed.")
    if approvals.status != "N/A":
        risks.append("Unauthorized changes could affect employee records.")
    if examples.status != "Present":
        risks.append("Unclear expected results may lead to rework.")
    summary = "Ready for a first review." if not result.missing else "Resolve the open questions before starting."
    sections = [
        "# " + ("Response correction" if bug else "Workflow prototype") + " — " + excerpt(goal.evidence, 64).rstrip("."),
        field("Request type", f"{result.kind} · {result.verdict}"),
        field("Summary", summary + " " + ("Investigate the reported behavior." if bug else "Validate a narrow first release.")),
        field("Problem & goal", excerpt(goal.evidence, 145)),
        field("Users", excerpt(users.evidence)),
        field("Systems & access", excerpt(systems.evidence)),
        field("Proposed MVP scope", scope),
        field("Out of scope", "Unrelated fixes, additional workflows and production rollout."),
        field("Example inputs/outputs", excerpt(examples.evidence, 175)),
        field("Write actions & approvals", "N/A — no data change identified." if approvals.status == "N/A"
              else excerpt(approvals.evidence) + (" — approval unresolved." if approvals.status == "Missing" else "")),
        field("Success criteria", "Tester verifies the expected response and an unaffected case still passes." if bug
              else "Tester completes the sample workflow and verifies the agreed output."),
        field("Owner/tester & timeline", excerpt(tester.evidence, 130)),
        field("Blocked items / open questions", "\n".join("- " + c.ask for c in result.missing) or "None."),
        field("Assumptions to confirm", " ".join(assumptions) or "None."),
        field("Risks", " ".join(risks) or "Use anonymized test data to avoid exposing employee information."),
        field("Next steps", "Resolve blockers and reassess before implementation." if result.missing else
              "Review assumptions, then " + ("reproduce and test the fix." if bug else "share the prototype for testing.")),
    ]
    if details:
        sections.insert(4, field("Incident context", " / ".join(details)))
    return "\n\n".join(sections)
