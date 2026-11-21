import json
from unittest.mock import AsyncMock, MagicMock

import pytest
from rt.browser import ReportedBrowserMiddleware
from rt.session_handoff import HeldSessions
from runtime_api.mcp_secrets import McpResult, Sessions


def test_session_credentials_are_held_by_handle_not_returned() -> None:
    access = "eyJ" + "a" * 24 + "." + "b" * 24 + "." + "c" * 16
    refresh = "synthetic-refresh-credential"
    session = {
        "host": "beta.smith.langchain.com",
        "storage_key": "sb-example-auth-token",
        "session": {"access_token": access, "refresh_token": refresh},
    }
    content = [{"type": "text", "text": json.dumps(session)}, {"text": access}]
    artifact = {"structured_content": session, "duplicate": refresh}
    held: Sessions = {}
    returned, returned_artifact = McpResult(content, artifact).withheld(held)
    visible = json.dumps([returned, returned_artifact])
    assert access not in visible and refresh not in visible
    assert isinstance(returned, list) and isinstance(returned[-1], dict)
    handle = json.loads(returned[-1]["text"])["session_handle"]
    assert held == {handle: session}
    assert McpResult(content, None).withheld(None)[0] != content
    ordinary = [{"type": "text", "text": '{"access_token": null, "note": "café is null"}'}]
    assert McpResult(ordinary, None).withheld({}) == (ordinary, None)


async def test_held_session_failure_preserves_cause_without_credentials(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    secret = "synthetic-refresh-credential"
    held = HeldSessions(
        {
            "handle": {
                "host": "smith.langchain.com",
                "storage_key": "auth",
                "session": {"refresh_token": secret},
            }
        }
    )
    monkeypatch.setattr(HeldSessions, "of", lambda backend: held)
    middleware = ReportedBrowserMiddleware(MagicMock())
    monkeypatch.setattr(
        middleware,
        "_call",
        AsyncMock(
            return_value=(
                f"error: RPCError: Stagehand already initialized; refresh_token={secret}",
                None,
            )
        ),
    )
    result = await middleware._run_with_session(AsyncMock(), MagicMock(state={}), "handle")
    assert isinstance(result, str) and "Stagehand already initialized" in result
    assert secret not in result and secret not in caplog.text
    assert not held
