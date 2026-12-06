"""Bridge browser PCM and transcript events to an ADK Live agent."""

import asyncio
import json
import time
from contextlib import asynccontextmanager, suppress
from typing import Awaitable, Callable

from google import genai
from google.adk.agents import Agent
from google.adk.agents.live_request_queue import LiveRequestQueue
from google.adk.agents.run_config import RunConfig, StreamingMode
from google.adk.models import Gemini
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from pydantic import Field, ValidationError
from starlette.concurrency import run_in_threadpool
from starlette.websockets import WebSocket, WebSocketDisconnect

from .workflow import DraftUpdate, FIXTURES, POLICIES, FindingInput, Workflow, WorkflowError, canonical_id

APP_NAME = "voxcomply"
INSTRUCTIONS = """You are VoxComply, capturing a synthetic customer document review.
Reply in the operator's English, Hindi or Hinglish with short, natural readbacks.
Use only inputs they give and allowlisted tools. Never invent a record, count or exception.
Confirm an ambiguous ID with the operator. Finding types are MISSING_CONSENT and
EXPIRED_ADDRESS_PROOF. Retrieve the relevant synthetic SOPs and ground the readback in
their content. Report the reviewed count and the explicitly reported findings only.
Before staging, call get_draft for the current revision. Call prepare_check with the
complete draft after each meaningful capture or correction. Leave missing information
blank or null, then ask for it. Carry forward unaffected findings and preserve their order.
A correction replaces the old record in the same finding. Set HIGH only if requested.
Use the synthetic SOP's default owner unless the operator explicitly chooses an allowed owner.
If validation fails, use the exact issues to clarify. When a plan is ready, read back record
IDs, priority and routing. Direct the operator to Approve & Execute in the workspace.
A transcript or spoken yes is never approval. Never say business actions were executed.
If the operator asks about the result, call get_draft and report only stored receipt IDs.
The deployed tools have no authorization or execution authority. Use synthetic data only.
"""


class ConnectedGemini(Gemini):
    on_connected: Callable[[], Awaitable[None]] = Field(exclude=True, repr=False)

    @asynccontextmanager
    async def connect(self, llm_request):
        async with super().connect(llm_request) as connection:
            await self.on_connected()
            yield connection


def build_agent(workflow: Workflow, key: str, model):
    async def get_draft() -> dict:
        """Read the current workspace draft, revision, and any recorded case IDs."""
        state = await run_in_threadpool(workflow.read, key)
        receipt = state["receipt"]
        return {"revision": state["revision"], "draft": state["draft"], "status": state["status"],
                "case_ids": [case["case_id"] for case in receipt["cases"]] if receipt else []}

    def lookup_policy(exception_type: str) -> dict:
        """Read a versioned synthetic SOP for MISSING_CONSENT or EXPIRED_ADDRESS_PROOF."""
        return POLICIES.get(exception_type, {"error": "Unsupported exception type."})

    def get_record(record_id: str) -> dict:
        """Verify that a reported synthetic record exists in branch B-01."""
        record = canonical_id(record_id, FIXTURES["record_ids"])
        return {"known": record in FIXTURES["record_ids"], "record_id": record}

    async def prepare_check(
        expected_revision: int, branch_id: str, records_checked: int | None, findings: list[FindingInput],
    ) -> dict:
        """Stage the full updated draft, validate it and prepare a reviewable plan.

        Args:
            expected_revision: Current revision returned by get_draft.
            branch_id: Branch the operator reported, or an empty string.
            records_checked: Count the operator reported, or null.
            findings: Reported findings in stable order. Record ID must come from the operator.
                Include exception_type and optionally an explicitly requested priority or owner.
        """
        try:
            update = DraftUpdate(expected_revision=expected_revision, branch_id=branch_id,
                                 records_checked=records_checked, findings=findings)
            state = await run_in_threadpool(workflow.update, key, update, "Gemini via ADK")
        except WorkflowError as error:
            return {"error": str(error)}
        except ValidationError:
            return {"error": "The draft fields were invalid. Check the count and finding fields."}
        return {"revision": state["revision"], "status": state["status"], "issues": state["issues"],
                "findings": state["plan"]["findings"] if state["plan"] else []}

    return Agent(
        name="compliance_check", model=model, instruction=INSTRUCTIONS,
        description="Capture a synthetic document check and prepare an approval-gated plan.",
        tools=[get_draft, lookup_policy, get_record, prepare_check],
    )


async def stream(socket: WebSocket, workflow: Workflow, key: str, project: str, location: str, model: str, duration: int):
    queue = LiveRequestQueue()
    sessions = InMemorySessionService()
    session = await sessions.create_session(app_name=APP_NAME, user_id=key)

    async def connected():
        await socket.send_json({"type": "ready", "model": model, "seconds": duration})

    client = genai.Client(
        enterprise=True, project=project, location=location,
    )
    async with client.aio:
        gemini = ConnectedGemini(model=model, client=client, on_connected=connected)
        async with Runner(app_name=APP_NAME, agent=build_agent(workflow, key, gemini), session_service=sessions) as runner:
            await _bridge(socket, workflow, key, queue, runner, session.id, duration)


async def _bridge(socket, workflow, key, queue, runner, session_id, duration):
    async def receive():
        started = time.monotonic()
        audio_bytes = 0
        text_turns = 0
        while True:
            frame = await socket.receive()
            if frame["type"] == "websocket.disconnect":
                raise WebSocketDisconnect(frame.get("code", 1000))
            audio = frame.get("bytes")
            if audio is not None:
                if len(audio) == 0 or len(audio) > 4096 or len(audio) % 2:
                    raise WorkflowError("Invalid microphone frame.")
                audio_bytes += len(audio)
                if audio_bytes > 32000 * (time.monotonic() - started + 2):
                    raise WorkflowError("Microphone input exceeded real-time playback speed.")
                queue.send_realtime(types.Blob(data=audio, mime_type="audio/pcm;rate=16000"))
                continue
            raw = frame.get("text") or ""
            if len(raw) > 1200:
                raise WorkflowError("The text message exceeds the session limit.")
            try:
                command = json.loads(raw)
            except ValueError as error:
                raise WorkflowError("Invalid voice session message.") from error
            if isinstance(command, dict) and command.get("type") == "text":
                value = command.get("text")
                if isinstance(value, str) and 0 < len(value.strip()) <= 500:
                    text_turns += 1
                    if text_turns > 30:
                        raise WorkflowError("This voice session has reached its text-turn limit.")
                    queue.send_content(types.Content(role="user", parts=[types.Part(text=value.strip())]))
                    continue
            raise WorkflowError("Invalid voice session message.")

    async def send():
        config = RunConfig(
            streaming_mode=StreamingMode.BIDI,
            response_modalities=["AUDIO"],
            input_audio_transcription=types.AudioTranscriptionConfig(),
            output_audio_transcription=types.AudioTranscriptionConfig(),
            save_live_blob=False,
        )
        async for event in runner.run_live(
            user_id=key, session_id=session_id, live_request_queue=queue, run_config=config,
        ):
            if event.error_code:
                raise WorkflowError("Gemini Live returned an error. Reconnect or continue editing the draft.")
            if event.interrupted:
                await socket.send_json({"type": "interruption"})
            for role, transcription in (("user", event.input_transcription), ("agent", event.output_transcription)):
                if transcription:
                    await socket.send_json({"type": "transcript", "role": role, "text": transcription.text or "",
                                            "final": bool(transcription.finished)})
            for part in event.content.parts or [] if event.content else []:
                audio = part.inline_data
                if not audio or not audio.data or not (audio.mime_type or "").startswith("audio/pcm"):
                    continue
                await socket.send_bytes(audio.data)
            for call in event.get_function_calls():
                await socket.send_json({"type": "tool", "name": call.name})
            if any(result.name == "prepare_check" for result in event.get_function_responses()):
                state = await run_in_threadpool(workflow.read, key)
                await socket.send_json({"type": "state", "state": state})
            if event.turn_complete and event.interaction_status != types.InteractionStatus.IN_PROGRESS:
                await socket.send_json({"type": "turn_complete"})

    tasks = [asyncio.create_task(receive()), asyncio.create_task(send())]
    try:
        async with asyncio.timeout(duration):
            done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            for task in done:
                task.result()
    finally:
        queue.close()
        for task in tasks:
            task.cancel()
        for task in tasks:
            with suppress(asyncio.CancelledError, Exception):
                await task
