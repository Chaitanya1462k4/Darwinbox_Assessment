from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_local_workflow(monkeypatch) -> None:
    for key in ("GROQ_API_KEY", "GEMINI_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    app = AppTest.from_file(str(Path(__file__).parents[1] / "app.py"), default_timeout=20).run()
    assert app.toggle[0].disabled
    app.button[0].click().run()
    assert app.warning
    for index in (1, 3, 6):
        app.selectbox[0].select_index(index).run()
        app.button[0].click().run()
        assert not app.exception
        assert ("READY" if index == 3 else "BLOCKED") in app.subheader[0].value
        assert len(app.get("download_button")) == 4
        app.text_area(key="brief").set_value("Edited draft").run()
        assert app.code[1].value == "Edited draft"


def test_provider_failure_keeps_local_draft(monkeypatch) -> None:
    from concurrent.futures import Future
    from engine import llm
    from engine.analyzer import analyze
    from engine.reply import reply

    failed = Future()
    failed.set_exception(TimeoutError())
    monkeypatch.setattr(llm, "available", lambda: True)
    monkeypatch.setattr(llm, "suggest", lambda kind: failed)
    app = AppTest.from_file(str(Path(__file__).parents[1] / "app.py"), default_timeout=20).run()
    app.toggle[0].set_value(True).run()
    app.text_area[0].set_value("help").run()
    app.button[0].click().run()
    assert not app.exception
    assert app.text_area(key="reply").value == reply(analyze("help"))
    assert any("local draft" in c.value for c in app.caption)
