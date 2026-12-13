# VoxComply AI

**Speak the check. Close the loop.** Team RegNexus AI built this synthetic document-review workspace for PS02, Voice-Driven Agentic Workflow Automation.

[Open the prototype](https://voxcomply-207203293640.asia-south1.run.app/) · [Watch the Hinglish demo](https://voxcomply-207203293640.asia-south1.run.app/assets/voxcomply-demo.mp4) · [Read the twelve-slide prototype deck](output/pdf/VoxComply-AI-Prototype.pdf)

## Try the check

1. Choose **Start voice session** and allow microphone access. **Use text** connects to the same live agent. **Run example** walks through labeled fixture inputs without a model call.
2. Say “I reviewed 12 records at branch B-01. C-1042 and C-1047 are missing consent evidence. C-1051 has expired address proof.”
3. Interrupt the readback. Say “Correction, C-1047 nahi, C-1048. Second consent issue HIGH priority karo.”
4. Ask to assign the address-proof case to the Branch Supervisor. Review the revised IDs, priorities, owners and SOPs. Choose **Approve & Execute**.
5. Inspect the resulting case IDs and audit timeline. Refresh the same browser to reopen the recorded check.

Use fictional identifiers only. The demo uses anonymous browser sessions. Audio and transcripts are transient. The check, case IDs, policy evidence, revisions and audit are durable. The workspace records reported exceptions and leaves remediation open.

## Local setup

Use Python 3.12. The browser frontend is served by FastAPI and requires no Node build.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
.\scripts\run.ps1
```

Open http://127.0.0.1:8000. A fresh checkout defaults to SQLite and the offline example. The editor accepts other supported combinations of synthetic findings. From the repository root, the cross-platform launch command is `python -m uvicorn backend.main:create_app --factory --host 127.0.0.1 --port 8000 --ws-max-size 8192`.

## Google Cloud

Set `GOOGLE_CLOUD_PROJECT` to your authorized project and configure application default credentials for it. For local development use `gcloud auth application-default login` and `gcloud auth application-default set-quota-project PROJECT_ID`. Check that any inherited `GOOGLE_APPLICATION_CREDENTIALS` points to the intended identity. The Windows launcher selects project-scoped ADC under the ignored `.runtime/gcloud` directory when present. Cloud Run uses its attached service account.

- Enable the Vertex AI API for live use. Set `VOXCOMPLY_LIVE=1`, `GOOGLE_CLOUD_LOCATION=asia-south1` and `GEMINI_LIVE_MODEL=gemini-3.8-live`. ADK 2.16.0 uses the Gen AI SDK enterprise client. SQLite can also be used with live voice.
- To persist in Firestore, enable the Firestore API, create a Native mode database and set `VOXCOMPLY_STORAGE=firestore`. The default database name is `(default)`. SQLite uses `VOXCOMPLY_DB`.
- The source deployment uses the Dockerfile and the upload allowlist in `.gcloudignore`. Configure Cloud Run with a runtime identity that can call the model and read/write Firestore. The competition instance scales from zero to one instance. It admits two live sessions concurrently, each up to 120 seconds. `VOXCOMPLY_PUBLIC_DEMO=1` shares a durable allowance of 48 live starts and 400 workspaces across restarts. The recording is a static asset.
- FastAPI uses a single same-origin WebSocket for 16 kHz input, 24 kHz output, transcripts, interruptions and tool events. The model can read fixtures and prepare drafts. Only the application's explicit approval route authorizes execution. A transaction stores the complete check, cases and audit as one bounded workspace document.

[Google Cloud model details](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/gemini/3-8-live) · [ADK custom streaming server](https://adk.dev/live/custom-server/) · [Cloud Run WebSockets](https://docs.cloud.google.com/run/docs/triggering/websockets)

## Verification

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pip check
```

[Build and test evidence](docs/BUILD_STATUS.md) · [Judging criteria](docs/JUDGE_TRACEABILITY.md)
