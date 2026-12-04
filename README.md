# Client Request → Solution Brief Builder

[Open the live app on Streamlit](https://client-brief-builder.streamlit.app/)

Turn an HR email or chat message into an evidence checklist, a client reply and a compact Markdown brief. The local engine works without a key. There is no database, authentication or deployment step.

## Run locally

Use Python 3.11 or newer. In PowerShell, open the extracted project folder and run

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

On macOS or Linux, create the environment with `python3 -m venv .venv` and substitute `.venv/bin/python` in the remaining commands. To run the tests from the project folder, use the environment's Python with `-m pytest -q`.

Choose **Leave submission with approval** and click **Analyze** for a complete request. Try **Incorrect balance, expected value absent** next. Append “Expected answer: 7 days.” and analyze again to clear the only blocker. A two-minute captioned walkthrough is included in this repository: [demo.mp4](https://drive.google.com/file/d/1C2pf3_qaFOK3UUfE6urLJ9F3Gxmps14n/view?usp=sharing).

Edit either draft, then click outside the editor or press Ctrl+Enter to commit the edit. Expand **Copy text** for the copy icon or download the current draft. Both extensions preserve the same source text. Changing the request, loading a sample or analyzing again replaces the drafts. Save any edits first.

## How the problem was broken down

1. `engine/analyzer.py` classifies the request, then builds independent checks with source snippets. A middle dot separates snippets. A dash means there is no supporting quote. A missing check can still show evidence of the part supplied.
2. A missing applicable check blocks engineering. A system without an access method, one half of a new-build example or an incomplete testing plan is Partial. A soft deadline such as “by Friday ... no rush” also needs confirmation. These uncertainties stay in the brief. READY means engineering can begin, not that production changes are authorized.
3. Read-only requests skip approval. For writes, authorization needs evidence. Bug reports use affected users in the users row and add timing and recent changes. Both observed and expected answers are required. An explicit report of no recent changes counts as evidence.
4. `engine/reply.py` selects up to five missing checks in priority order. A READY reply proposes the next step. `engine/brief.py` keeps every blocker and assumption, including items beyond the reply limit. The proposed scope and acceptance criteria are drafts for human review.
5. `app.py` manages the interface and per-session edits. No message is sent to the client.

## Optional wording

Set GROQ_API_KEY or GEMINI_API_KEY in the environment before starting Streamlit and enable **Polish reply opening**. Groq takes precedence if both are set. Only the request type and a fixed prompt are sent. Keep credentials out of the request and repository. The reply is immediately available while a background worker requests one sentence. Pydantic rejects unexpected fields or invalid wording. If the provider fails or exceeds the six-second UI deadline, the app keeps the local draft and shows a small notice. Provider access, quotas and model availability can vary.

## Section 3 acceptance checks

| Criterion | Verification |
| --- | --- |
| Engineering readiness | Ten sample verdicts and exact missing lists, six write verbs, read-only behavior and a complete bug report. |
| Missing information | Source snippets checked against input. Tests isolate approval-only and expected-answer-only cases, tester without date, mixed urgency, and named systems without access in a long email. |
| Client reply | Tests cap bullets and word count, restrict asks to missing checks, and require zero questions when ready. |
| Brief and export | Key-free Streamlit test exercises empty input, sample switching, editable text and copy view. Local Chrome smoke test verified edited Markdown and text downloads against the editor. |

The ten original cases also cover both vague requests and the one-word “help” input. Additional tests cover a provider timeout, generic complaints, an approver who is not the audience, and incident timing without a deadline.

## Limitations and next steps

English phrase matching can miss unfamiliar products, names, shorthand dates or indirect approvals. It can mistake a mention for a requirement. Dates are quoted, not resolved to a calendar. Review the evidence before sharing, especially for long emails or mixed requests. Page length varies by Markdown renderer and user edits. Use anonymized examples.

Next I would collect reviewer corrections, expand the regression cases for ambiguous wording, and let reviewers override a status with a supporting quote before regenerating drafts.

## Edge cases tested
- Vague two-line requests and a one-word "help" input
- A fully detailed request: READY with zero questions
- Writes with no approval mentioned (blocked only on approval) vs. read-only requests (approval skipped)
- Bug report with an observed answer but no expected answer
- Named tester without a date; "by Friday ... no rush" (soft deadline)
- Long email naming systems without access details
- Approver who is not the audience; generic complaints; incident timing without a deadline
- Empty input, sample switching, and an LLM provider timeout

## Verification notes
All 27 automated tests passed, including the key-free Streamlit workflow. The tests cover an unknown approver and a bug described as “gives 9 days instead of 7 days.” Chrome runs also covered sample loading, analysis, editing and both downloads.

Optional wording: tested live against Groq (model: openai/gpt-oss-120b, December 2026). The live test caught one integration bug that the simulated-failure test could not: Groq's firewall rejected Python's default urllib User-Agent (HTTP 403, error 1010). Fixed by sending an explicit User-Agent. If the provider fails, is slow, or returns text that fails validation, the app keeps the local draft.

Not tested: live Gemini calls.

## Project layout
- app.py: Streamlit interface and session state
- engine/analyzer.py: request classification and the six evidence checks
- engine/reply.py and engine/brief.py: follow-up reply and Solution Brief
- engine/llm.py: optional wording polish with fallback
- data/test_requests.json: ten self-made test requests
- tests/: automated tests (test_engine.py, test_app.py)
