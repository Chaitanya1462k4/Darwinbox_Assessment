from textwrap import shorten
from .analyzer import Analysis


def reply(result: Analysis) -> str:
    goal = result.checks[0].evidence.replace("?", ".")
    intro = f'Thanks for sharing “{shorten(goal, 95, placeholder="…")}”' if goal else "Thanks for reaching out."
    if not result.missing:
        step = "reproduce the issue and verify the correction" if result.kind == "Bug/fix" else "draft a prototype for review"
        return f"{intro}\n\nWe have enough to start. We’ll {step} and share the results with you."
    # Ask for the most useful blockers first. Keep the full list in the brief.
    priority = ["Problem & goal", "Examples", "Affected users", "Users", "When it happens",
                "Write approvals", "Systems & access", "Recent changes", "Tester & dates"]
    asks = sorted(result.missing, key=lambda c: priority.index(c.label))
    return intro + "\n\nTo get started, could you help with the following?\n\n" + "\n".join(
        f"- {c.ask}" for c in asks[:5])
