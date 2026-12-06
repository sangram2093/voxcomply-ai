"""Same-origin workspace, plan approval and voice endpoints."""

import hashlib
import logging
import os
import re
import secrets
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, Response, WebSocket
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import Field
from starlette.websockets import WebSocketDisconnect

from .storage import FirestoreStore, SQLiteStore, Store
from .workflow import DraftUpdate, FIXTURES, POLICIES, PlanReference, TypedInput, Workflow, WorkflowError

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"
COOKIE = "vox_workspace"
LOGGER = logging.getLogger("uvicorn.error.voxcomply")


class ReplayInput(TypedInput):
    expected_revision: int = Field(ge=0)


def same_origin(request) -> bool:
    origin = urlsplit(request.headers.get("origin", ""))
    return origin.scheme in {"http", "https"} and origin.netloc == request.headers.get("host")


def workspace_key(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_app(store: Store | None = None) -> FastAPI:
    load_dotenv(ROOT / ".env")
    project = os.getenv("GOOGLE_CLOUD_PROJECT")
    location = os.getenv("GOOGLE_CLOUD_LOCATION", "asia-south1")
    live = os.getenv("VOXCOMPLY_LIVE") == "1"
    model = os.getenv("GEMINI_LIVE_MODEL", "gemini-3.8-live")
    storage = os.getenv("VOXCOMPLY_STORAGE", "sqlite")
    if storage not in {"sqlite", "firestore"}:
        raise RuntimeError("VOXCOMPLY_STORAGE must be sqlite or firestore.")
    if (live or storage == "firestore") and not project:
        raise RuntimeError("Set GOOGLE_CLOUD_PROJECT to the authorized project before enabling cloud services.")
    if store is None:
        if storage == "firestore":
            store = FirestoreStore(project, os.getenv("FIRESTORE_DATABASE", "(default)"))
        else:
            database = os.getenv("VOXCOMPLY_DB") or str(ROOT / ".runtime" / "voxcomply.sqlite3")
            store = SQLiteStore(database)
    workflow = Workflow(store)
    public_demo = os.getenv("VOXCOMPLY_PUBLIC_DEMO") == "1"
    if public_demo and not isinstance(store, FirestoreStore):
        raise RuntimeError("The public demo requires shared Firestore limits.")

    def reserve(counter: str, limit: int):
        if public_demo and not store.reserve_demo_use(counter, limit):
            raise WorkflowError(f"The public demo has used its {counter.replace('_', ' ')} allowance.", 429)
    duration = min(300, max(15, int(os.getenv("VOXCOMPLY_LIVE_SECONDS", "180"))))
    concurrency = min(4, max(1, int(os.getenv("VOXCOMPLY_LIVE_CONCURRENCY", "2"))))
    active: set[str] = set()
    app = FastAPI(title="VoxComply AI", docs_url=None, redoc_url=None)
    app.mount("/assets", StaticFiles(directory=FRONTEND / "assets"), name="assets")

    @app.middleware("http")
    async def protect_workspace(request: Request, call_next):
        if request.url.path.startswith("/api/") and request.method not in {"GET", "HEAD"}:
            if request.headers.get("x-voxcomply") != "workspace":
                return JSONResponse({"detail": "Open the VoxComply workspace to perform this action."}, 403)
            if request.headers.get("origin") and not same_origin(request):
                return JSONResponse({"detail": "Use the workspace on the same origin."}, 403)
        response = await call_next(request)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(WorkflowError)
    async def workflow_error(request: Request, exc: WorkflowError):
        return JSONResponse({"detail": str(exc)}, status_code=exc.status)

    def token_key(request) -> str | None:
        token = request.cookies.get(COOKIE, "")
        return workspace_key(token) if re.fullmatch(r"[A-Za-z0-9_-]{43}", token) else None

    def require_key(request) -> str:
        key = token_key(request)
        if key is None:
            raise WorkflowError("Open a workspace first.", 404)
        return key

    def new_workspace(request: Request, response: Response) -> dict:
        reserve("workspaces", 400)
        token = secrets.token_urlsafe(32)
        state = workflow.create(workspace_key(token))
        response.set_cookie(
            COOKIE, token, httponly=True, samesite="strict", max_age=86400,
            secure=request.url.scheme == "https" or bool(os.getenv("K_SERVICE")),
        )
        return state

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(FRONTEND / "index.html", headers={"Cache-Control": "no-cache"})

    @app.get("/health")
    def health():
        return {"status": "ok", "storage": storage, "live_configured": live}

    @app.get("/api/workspace")
    def get_workspace(request: Request, response: Response):
        key = token_key(request)
        state = store.read(key) if key else None
        if state is None:
            state = new_workspace(request, response)
        return {
            "state": state,
            "config": {"live": live, "model": model if live else None, "storage": storage,
                       "voice_seconds": duration, "fixtures": FIXTURES},
        }

    @app.post("/api/workspace/new")
    def reset(request: Request, response: Response):
        return new_workspace(request, response)

    @app.put("/api/draft")
    def update_draft(request: Request, update: DraftUpdate):
        state = workflow.update(require_key(request), update, "Operator")
        return state

    @app.post("/api/demo/next")
    def replay(request: Request, payload: ReplayInput):
        key = require_key(request)
        state = workflow.read(key)
        step = state["demo_step"] + 1
        if step > 3 or (state["revision"] and not state["demo_step"]):
            raise WorkflowError("Start a fresh check to run the synthetic example.")
        draft = DraftUpdate(
            expected_revision=payload.expected_revision, branch_id="B-01", records_checked=12,
            findings=[
                {"record_id": "C-1042", "exception_type": "MISSING_CONSENT"},
                {"record_id": "C-1047" if step == 1 else "C-1048", "exception_type": "MISSING_CONSENT",
                 "priority": "HIGH" if step >= 2 else None},
                {"record_id": "C-1051", "exception_type": "EXPIRED_ADDRESS_PROOF",
                 "owner": "Branch Supervisor" if step == 3 else None},
            ],
        )
        return workflow.update(key, draft, "Synthetic replay", demo_step=step)

    def perform(request: Request, ref: PlanReference, *, approve: bool, execute: bool):
        key = require_key(request)
        try:
            state = workflow.act(key, ref, approve=approve, execute=execute)
        except WorkflowError:
            raise
        except Exception as exc:
            LOGGER.error("plan_operation_error type=%s", type(exc).__name__)
            if execute:
                try:
                    workflow.record_failure(key, ref)
                except Exception as error:
                    LOGGER.error("audit_write_error type=%s", type(error).__name__)
            raise HTTPException(503, "The workspace could not confirm the result. Retry the same plan.") from exc
        if state["receipt"]:
            LOGGER.info("plan_receipt check=%s cases=%s storage=%s", state["receipt"]["check"]["check_id"],
                        len(state["receipt"]["cases"]), storage)
        return state

    @app.post("/api/plan/approve-execute")
    def approve_execute(request: Request, ref: PlanReference):
        return perform(request, ref, approve=True, execute=True)

    @app.post("/api/plan/approve")
    def approve(request: Request, ref: PlanReference):
        return perform(request, ref, approve=True, execute=False)

    @app.post("/api/plan/execute")
    def execute(request: Request, ref: PlanReference):
        return perform(request, ref, approve=False, execute=True)

    @app.websocket("/ws/live")
    async def voice(socket: WebSocket):
        from starlette.concurrency import run_in_threadpool

        key = token_key(socket)
        if not same_origin(socket) or not key:
            await socket.close(code=1008)
            return
        await socket.accept()
        message = None
        if not live:
            message = "Gemini Live is off. Use the offline example or edit the draft."
        elif key in active or len(active) >= concurrency:
            message = "Live session capacity is in use. Try again shortly."
        else:
            active.add(key)
            try:
                state = await run_in_threadpool(workflow.read, key)
                if state["receipt"]:
                    raise WorkflowError("Start a new check to open another live session.")
                await run_in_threadpool(reserve, "live_sessions", 48)
                from .live import stream

                await stream(socket, workflow, key, project, location, model, duration)
            except WebSocketDisconnect:
                return
            except WorkflowError as error:
                message = str(error)
            except TimeoutError:
                message = "The voice session ended. Your draft is saved."
            except Exception as error:
                LOGGER.warning("live_session_error type=%s model=%s region=%s", type(error).__name__, model, location)
                message = "Gemini Live could not continue. Check the project, ADC, model access and quota."
            finally:
                active.discard(key)
        try:
            if message:
                await socket.send_json({"type": "error", "message": message})
            await socket.close()
        except (RuntimeError, WebSocketDisconnect):
            pass

    return app
