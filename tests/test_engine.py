import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from engine.analyzer import analyze
from engine.brief import brief
from engine.llm import Wording
from engine.reply import reply

CASES = json.loads((Path(__file__).parents[1] / "data/test_requests.json").read_text(encoding="utf8"))


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["name"])
def test_contract(case: dict) -> None:
    result = analyze(case["request"])
    assert result.verdict == case["verdict"]
    assert [c.label for c in result.missing] == case["missing"]
    message, document = reply(result), brief(result)
    bullets = [line[2:] for line in message.splitlines() if line.startswith("- ")]
    assert len(bullets) == min(5, len(result.missing))
    assert len(message.split()) <= 120
    assert all(q in {c.ask for c in result.missing} for q in bullets)
    if not result.missing:
        assert "?" not in message
    for c in result.checks:
        if c.status in ("Present", "Partial"):
            assert c.evidence and not c.ask
        for snippet in c.evidence.split(" · "):
            assert snippet in case["request"]
        if c.status == "Partial":
            assert c.assumption in document
        if c.status == "Missing":
            assert c.ask in document
    assert len(document.split()) < 360


def test_no_repeat_questions() -> None:
    message = reply(analyze(CASES[3]["request"]))
    assert message.split("- ")[1:] == ["Who must authorize the change before it is saved?"]
    assert reply(analyze(CASES[5]["request"])).split("- ")[1:] == ["What answer should the bot have given?"]
    assert "Friday" in reply(analyze(CASES[0]["request"]))
    assert "date?" not in reply(analyze(CASES[0]["request"]))
    assert analyze(CASES[4]["request"]).checks[4].status == "N/A"
    assert "access method" in brief(analyze(CASES[8]["request"]))
    assert "whether the date is firm" in brief(analyze(CASES[7]["request"]))
    assert "target date" in brief(analyze(CASES[6]["request"]))


def test_complete_bug() -> None:
    result = analyze(CASES[5]["request"] + " Expected answer: 7 days.")
    assert result.kind == "Bug/fix"
    assert result.verdict == "READY"
    assert "?" not in reply(result)
    assert "7 days" in brief(result)


@pytest.mark.parametrize("action", ["create tickets", "delete records", "approve claims",
                                     "submit requests", "apply leave", "update addresses"])
def test_write_gating(action: str) -> None:
    assert analyze("Employees can " + action).checks[4].status == "Missing"
    assert analyze("Employees can " + action + " with HR approval").checks[4].status == "Present"


def test_strict_json() -> None:
    with pytest.raises(ValidationError):
        Wording.model_validate_json('{"opening":"Thanks for the details.", "verdict":"READY"}')


def test_bug_without_values_and_incident_date() -> None:
    result = analyze("Leave bot shows wrong answers for managers since Monday after the update.")
    assert result.checks[2].status == "Missing"
    assert not result.checks[2].evidence
    assert result.checks[4].status == "N/A"
    assert result.checks[5].status == "Missing"
    assert all(c.status == "Present" for c in result.checks[6:])


def test_approver_is_not_a_user() -> None:
    result = analyze("Build a bot to submit claims with manager approval.")
    assert result.checks[1].status == "Missing"
    assert result.checks[4].status == "Present"


def test_expected_only() -> None:
    result = analyze("Broken leave bot for employees. Expected: 5 days.")
    assert result.checks[2].ask == "What exact incorrect response did you see?"


def test_unknown_approver_blocks_a_write() -> None:
    result = analyze(CASES[3]["request"] + " Approval is required but the approver is unknown.")
    assert [c.label for c in result.missing] == ["Write approvals"]
    assert "approver is unknown" in result.missing[0].evidence
    assert "Who must authorize" in reply(result)


def test_natural_balance_comparison() -> None:
    issue = "The leave bot gives 9 days instead of 7 days."
    result = analyze(issue + " Contractors see this every morning. No recent changes. "
                     "Workday via OAuth. Anita will test by Friday.")
    assert result.kind == "Bug/fix"
    assert result.checks[0].evidence == result.checks[2].evidence == issue
    assert result.verdict == "READY"
    assert "?" not in reply(result)
    assert analyze(issue).checks[2].status == "Present"


def test_new_build_alternative_is_not_a_bug() -> None:
    assert analyze("Build a bot for employees to use Slack instead of email.").kind == "New build"
