# Build status — 6 December 2026

| Check | Observed result |
| --- | --- |
| Automated suite | 16 tests passed using Python 3.12.7. `python -m pip check` reported no broken requirements. |
| Local persistence | SQLite checks cover rollback after a simulated failure, parallel retries, session isolation, stale/expired approval and refresh after reopening the database. |
| Google Cloud | Gemini 3.8 Live and native Firestore in asia-south1. Cloud Run serves the frontend and FastAPI backend. |
| Browser golden path | Two completed live Chrome runs used synthetic English operator audio and a typed Hinglish routing change. The browser received genuine Gemini audio and interruption events. Three cases matched the expected IDs, priorities and owners, and the same case IDs survived refresh. |
| Public deployment | A third run from a signed-out Chrome context on Cloud Run exercised the live audio correction and Hinglish routing change. It committed three Firestore cases and retained their IDs after reload. The public MP4 matched the local recording byte for byte and returned HTTP 206 for a seek request. |
| Deterministic example | Offline inputs exercised the same workflow in SQLite. The corrected plan and three case IDs survived refresh. At 390px viewport width the document fit without horizontal scrolling. |
| Published artifacts | A 61.32-second H.264/AAC browser demonstration and a five-page, 81,146-byte PDF. |
| Scope of evaluation | A hardware microphone with a human speaker, Hindi-only accuracy, background noise, long-term load and comparative business time savings remain unmeasured. |

## Recorded scenario

The first two consent findings route to KYC Operations under synthetic SOP-KYC-04 v1.0. The operator replaces C-1047 with C-1048 and requests HIGH priority. C-1051 routes to the Branch Supervisor under SOP-KYC-07 v1.0. The backend binds approval to the session, plan ID, revision and SHA-256 content hash. A changed draft invalidates that approval. The stored check describes 12 records reviewed and three reported exceptions.

Reproduce the assertions with `python -m pytest -q`. For live evaluation, follow the spoken and typed turns in README.md in a fresh workspace. Inspect the persisted receipt after refresh. The source demo isolates the database in an ignored runtime folder for SQLite or the configured Firestore project for cloud sessions.
