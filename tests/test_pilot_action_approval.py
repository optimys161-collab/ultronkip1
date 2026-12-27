"""Strict Pilot approval tests: no Windows action runs before a one-shot yes."""

from ultron.server import pilot_mode
from ultron.server import ultron_brain


def test_confirmation_prompt_does_not_echo_typed_content():
    prompt = pilot_mode._confirmation_text("type", {"text": "private@example.com"}, "Mail")
    assert "private@example.com" not in prompt
    assert "19 characters" in prompt
    assert "single action" in prompt


def test_pilot_draft_is_announced_without_email_fields():
    draft = {
        "kind": "pilot",
        "say": 'Pilot wants to click "Save". Allow this single action?',
        "pilot_cmd": "click",
        "pilot_args": {"name": "Save"},
    }
    assert ultron_brain._announce(draft) == draft["say"]


def test_pilot_action_requires_explicit_yes(monkeypatch):
    called = []
    monkeypatch.setattr(pilot_mode, "execute_approved", lambda conv, draft: called.append((conv, draft)) or "done")
    draft = {"kind": "pilot", "pilot_cmd": "click", "say": 'Pilot wants to click "Save".'}
    assert ultron_brain._approved("test", draft, "maybe") == (
        "The approval expired or was not explicit. Pilot did not perform the action."
    )
    assert called == []


def test_pilot_action_executes_only_after_yes(monkeypatch):
    called = []
    monkeypatch.setattr(pilot_mode, "execute_approved", lambda conv, draft: called.append((conv, draft)) or "done")
    draft = {"kind": "pilot", "pilot_cmd": "click", "say": 'Pilot wants to click "Save".'}
    assert ultron_brain._approved("test", draft, "yes") == "done"
    assert len(called) == 1


def test_windows_pilot_holds_open_until_explicit_approval(monkeypatch):
    from tests.test_pilot_mode import _setup

    ultron_brain._DRAFTS.pop("strict-test", None)
    calls, run_tool = _setup(monkeypatch, [])
    response = list(pilot_mode.run("strict-test", "open Calculator", run_tool))
    assert len(response) == 1
    assert "Allow this single action" in response[0]
    assert ultron_brain._DRAFTS["strict-test"]["pilot_cmd"] == "open"
    assert calls == []  # no desktop action before the next-turn yes
