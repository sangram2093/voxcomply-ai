# Build status — 12 December 2026

| Check | Observed result |
| --- | --- |
| Automated suite | 16 tests passed using Python 3.12.7. `python -m pip check` reported no broken requirements. |
| Local persistence | SQLite checks cover rollback after a simulated failure, parallel retries, session isolation, stale/expired approval and refresh after reopening the database. |
| Google Cloud | Gemini 3.8 Live and native Firestore in asia-south1. Cloud Run serves the frontend and FastAPI backend. |
| Browser golden path | Two completed live Chrome runs used synthetic English operator audio and a typed Hinglish routing change. The browser received genuine Gemini audio and interruption events. Three cases matched the expected IDs, priorities and owners, and the same case IDs survived refresh. |
| Public deployment | A third run from a signed-out Chrome context on Cloud Run exercised the live audio correction and Hinglish routing change. It committed three Firestore cases and retained their IDs after reload. The public MP4 matched the local recording byte for byte and returned HTTP 206 for a seek request. |
| Deterministic example | Offline inputs exercised the same workflow in SQLite. The corrected plan and three case IDs survived refresh. At 390px viewport width the document fit without horizontal scrolling. |
| Published artifacts | The original release included a 61.32-second demonstration and a five-page PDF. The 12 December video revision uses 1080p framing, narrated opening and closing, chapter captions and close-ups of a fresh live recording. |
| Scope of evaluation | A hardware microphone with a human speaker, Hindi-only accuracy, background noise, long-term load and comparative business time savings remain unmeasured. |

## Recorded scenario

The first two consent findings route to KYC Operations under synthetic SOP-KYC-04 v1.0. The operator replaces C-1047 with C-1048 and requests HIGH priority. C-1051 routes to the Branch Supervisor under SOP-KYC-07 v1.0. The backend binds approval to the session, plan ID, revision and SHA-256 content hash. A changed draft invalidates that approval. The stored check describes 12 records reviewed and three reported exceptions.

Reproduce the assertions with `python -m pytest -q`. For live evaluation, follow the spoken and typed turns in README.md in a fresh workspace. Inspect the persisted receipt after refresh. The source demo isolates the database in an ignored runtime folder for SQLite or the configured Firestore project for cloud sessions.

## Presentation update, 12 December

The workspace now uses an evergreen navigation rail, warm light canvas, sage voice controls, a larger voice visualization, clearer exception rows and a responsive review layout. The recorded-state transcript placeholder directs the operator to the receipts. The approval controls use the existing backend contract.

The revised UI was exercised in Chrome with draft edits, one-case and three-case execution, revision changes and persistence after reload. Viewports at 390, 768, 1024 and 1600 pixels fit without horizontal document scrolling. The browser reported no JavaScript errors during the desktop workflow. The backend suite passed all 16 tests.

New live recording runs used the redesigned interface, genuine Gemini audio and ADK tool calls, and Firestore receipts. The second run uses Cloud Text-to-Speech Chirp 3 HD for the synthetic operator. Opening and closing narration also use a synthetic voice. The recorded scenario includes spoken ID and priority correction and a typed Hinglish owner change.

The competition email allows prototype updates through Sunday, 13 December. Its text specifies the date without an exact closing time. The separate UGC email requires account tags for Google Cloud, YourStory and Hack2skill, the hashtag #BuildWithGemini, and the public post link in its Google Form.

The final live recording used synthetic Chirp 3 HD operator speech. Its corrected cases persisted as CASE-99E6D42A8D4448C8971639F64F22B34D, CASE-5BA776292BD14AC8907857190727F546 and CASE-D3AEE3601BEE4430B30F5E58DE494180. The edited video runs 86.3 seconds. The opening and closing narration are synthetic editorial narration. The central sequence is a real browser session with genuine Gemini responses. Connection setup is removed, and close-ups show the original recorded frames.

Cloud Run revision voxcomply-00003-s2j was deployed on 12 December. A signed-out Chrome context opened the updated UI, completed the guided three-case workflow, approved execution and retained identical Firestore case IDs after refresh. The served stylesheet and MP4 matched the local files byte for byte. The public video decoder reported 1920x1080 and 86.32 seconds. The final audio track measured a -1.9 dB peak.
