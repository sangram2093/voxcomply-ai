import asyncio
from unittest.mock import AsyncMock

from google.adk.tools import FunctionTool
from google.genai import types

from backend.live import _bridge, build_agent
from backend.storage import SQLiteStore
from backend.workflow import Workflow


def test_agent_functions_only_stage_findings(tmp_path):
    workflow = Workflow(SQLiteStore(tmp_path / "tool.sqlite"))
    workflow.create("test")
    agent = build_agent(workflow, "test", "gemini-3.8-live")
    tools = {function.__name__: function for function in agent.tools}
    assert set(tools) == {"get_draft", "get_record", "lookup_policy", "prepare_check"}
    declaration = FunctionTool(tools["prepare_check"])._get_declaration()
    assert "findings" in declaration.parameters_json_schema["properties"]
    result = asyncio.run(tools["prepare_check"](
        0, "B-01", 12, [{"record_id": "C-1042", "exception_type": "MISSING_CONSENT"}],
    ))
    assert result["status"] == "PENDING_APPROVAL"
    assert result["findings"][0]["policy"]["id"] == "SOP-KYC-04"
    assert workflow.read("test")["receipt"] is None


def test_voice_bridge_relays_interruption_and_pcm(monkeypatch):
    from google.adk.agents.live_request_queue import LiveRequestQueue
    from google.adk.events import Event

    pcm = b"\x01\x00" * 320
    sent = []

    class Socket:
        async def receive(self):
            if not sent:
                sent.append(True)
                return {"type": "websocket.receive", "bytes": pcm}
            await asyncio.Future()

        send_json = AsyncMock()
        send_bytes = AsyncMock()

    class Runner:
        async def run_live(self, *, live_request_queue, **kwargs):
            request = await live_request_queue.get()
            assert request.blob.data == pcm
            assert request.blob.mime_type == "audio/pcm;rate=16000"
            yield Event(author="agent", interrupted=True)
            yield Event(author="agent", content=types.Content(parts=[
                types.Part(inline_data=types.Blob(data=pcm, mime_type="audio/pcm;rate=24000")),
            ]))
            yield Event(author="agent", turn_complete=True)

    socket = Socket()
    asyncio.run(_bridge(socket, None, "user", LiveRequestQueue(), Runner(), "session", 3))
    socket.send_bytes.assert_awaited_once_with(pcm)
    assert [call.args[0]["type"] for call in socket.send_json.await_args_list] == ["interruption", "turn_complete"]
