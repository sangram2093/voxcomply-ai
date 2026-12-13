# Build status — 13 December 2026

| Check | Observed result |
| --- | --- |
| Automated suite | 16 tests passed using Python 3.12.7. `python -m pip check` reported no broken requirements. |
| Local persistence | SQLite checks cover rollback after a simulated failure, parallel retries, session isolation, stale/expired approval and refresh after reopening the database. |
| Google Cloud | Gemini 3.8 Live and native Firestore in asia-south1. Cloud Run serves the frontend and FastAPI backend. |
| Browser golden path | The latest live Chrome recording uses synthetic Hinglish operator speech for capture, interruption, correction and owner routing, with genuine Gemini Live replies. Explicit UI approval creates three cases with the expected records, priorities and owners. The same case IDs survive refresh. Earlier English runs are documented below. |
| Public deployment | A third run from a signed-out Chrome context on Cloud Run exercised the live audio correction and Hinglish routing change. It committed three Firestore cases and retained their IDs after reload. The public MP4 matched the local recording byte for byte and returned HTTP 206 for a seek request. |
| Deterministic example | Offline inputs exercised the same workflow in SQLite. The corrected plan and three case IDs survived refresh. At 390px viewport width the document fit without horizontal scrolling. |
| Published artifacts | The current demonstration runs 100.36 seconds at 1920x1080 with a Hinglish live conversation, English story and outcome narration, and speaker-labeled subtitles. The current twelve-slide PDF follows the supplied official template's section order and uses the current UI, revision 4 and the latest case receipts. |
| Scope of evaluation | A hardware microphone with a human speaker, Hindi-only accuracy, background noise, long-term load and comparative business time savings remain unmeasured. |

## Recorded scenario

The first two consent findings route to KYC Operations under synthetic SOP-KYC-04 v1.0. The operator replaces C-1047 with C-1048 and requests HIGH priority. C-1051 routes to the Branch Supervisor under SOP-KYC-07 v1.0. The backend binds approval to the session, plan ID, revision and SHA-256 content hash. A changed draft invalidates that approval. The stored check describes 12 records reviewed and three reported exceptions.

Reproduce the assertions with `python -m pytest -q`. For live evaluation, follow the spoken turns in README.md in a fresh workspace. Inspect the persisted receipt after refresh. The source demo isolates the database in an ignored runtime folder for SQLite or the configured Firestore project for cloud sessions.

## Presentation update, 12 December

The workspace now uses an evergreen navigation rail, warm light canvas, sage voice controls, a larger voice visualization, clearer exception rows and a responsive review layout. The recorded-state transcript placeholder directs the operator to the receipts. The approval controls use the existing backend contract.

The revised UI was exercised in Chrome with draft edits, one-case and three-case execution, revision changes and persistence after reload. Viewports at 390, 768, 1024 and 1600 pixels fit without horizontal document scrolling. The browser reported no JavaScript errors during the desktop workflow. The backend suite passed all 16 tests.

New live recording runs used the redesigned interface, genuine Gemini audio and ADK tool calls, and Firestore receipts. The second run uses Cloud Text-to-Speech Chirp 3 HD for the synthetic operator. Opening and closing narration also use a synthetic voice. The recorded scenario includes spoken ID and priority correction and a typed Hinglish owner change.

The competition email allows prototype updates through Sunday, 13 December. Its text specifies the date without an exact closing time. The separate UGC email requires account tags for Google Cloud, YourStory and Hack2skill, the hashtag #BuildWithGemini, and the public post link in its Google Form.

The final live recording used synthetic Chirp 3 HD operator speech. Its corrected cases persisted as CASE-99E6D42A8D4448C8971639F64F22B34D, CASE-5BA776292BD14AC8907857190727F546 and CASE-D3AEE3601BEE4430B30F5E58DE494180. The edited video runs 86.3 seconds. The opening and closing narration are synthetic editorial narration. The central sequence is a real browser session with genuine Gemini responses. Connection setup is removed, and close-ups show the original recorded frames.

Cloud Run revision voxcomply-00003-s2j was deployed on 12 December. A signed-out Chrome context opened the updated UI, completed the guided three-case workflow, approved execution and retained identical Firestore case IDs after refresh. The served stylesheet and MP4 matched the local files byte for byte. The public video decoder reported 1920x1080 and 86.32 seconds. The final audio track measured a -1.9 dB peak.

## Narration and subtitle correction

The demo was rewritten around the branch employee's problem, the manual follow-up steps, the VoxComply solution, the recorded workflow and the persisted result. One en-US-Studio-O female narrator describes the recorded live session throughout. SSML phonemes control the pronunciation of VoxComply and Gemini. Exact record IDs remain on screen, while the narration uses the record endings for clarity.

The revised soundtrack replaces the mixed operator/model track with editorial narration. It is labeled as a narrated walkthrough of a recorded Gemini session. The source footage and persisted cases come from the previously verified live run. The edit follows the source sequence through capture, evidence, correction, routing, approval, execution, audit and refresh.

All spoken lines have burned-in subtitles. A matching SRT file is included at frontend/assets/voxcomply-demo.srt. The narration was checked for silence below -38 dB lasting at least 1.5 seconds and returned no intervals. The backend test suite passed all 16 tests during this artifact revision.

The corrected export runs 96.8 seconds at 1920x1080. Subtitles display complete narration phrases to avoid short orphaned words. The encoded track was checked over its entire length and specifically from 50 to 64 seconds, with no silent interval of 1.5 seconds at the -38 dB threshold. Its measured peak is -1.9 dB.

Publication was verified on 13 December against Cloud Run revision voxcomply-00005-qc7. The anonymous public MP4 and SRT both returned HTTP 200 and matched the final local files byte for byte. Chrome decoded the public video at 1920x1080 with a duration of 96.8 seconds and successfully sought to and played through the 50-second point.

## Restored live conversation

The video edit restores the synthetic employee microphone track and the genuine Gemini Live output from the verified 12 December session. The story introduction uses Studio-O narration. During the central demonstration, the employee and Gemini audio run with the original capture timing. The employee interrupts the model readback and corrects the record and priority. The typed owner-routing instruction has its own labeled bridge, followed by the genuine Gemini response.

The audio is reconstructed from the saved 16 kHz microphone and 24 kHz model PCM streams. Both streams were timestamped during the recording. The interruption and correction preserve their original overlap. The earlier browser MediaRecorder mix was shorter than the source video, so the PCM recordings provide the complete conversation.

In the revised edit, Gemini's first readback begins around 48.9 seconds. The employee correction begins around 51.2 seconds, and Gemini's later readback follows the typed routing change around 68.5 seconds. The final duration is approximately 110.8 seconds. Speaker-labeled burned-in subtitles and a matching SRT accompany the narrator, employee and Gemini. The synthetic employee voice is identified on screen. The original conversation plays on its own. The backend suite passed all 16 tests during this edit.

Cloud Run revision voxcomply-00006-9sd serves the restored-voice export. Anonymous downloads of the video and SRT matched the local files byte for byte. Chrome sought to and played the interruption section at 51 seconds and reported a duration of 110.8 seconds. The encoded Gemini and employee samples correlated with their captured source tracks at 0.998 and 0.999 respectively. The final audio peak measured -1.6 dB.


## Hinglish demonstration

A new Gemini Live session was recorded with synthetic hi-IN-Chirp3-HD-Kore employee speech. The employee reports the branch review in Hinglish, interrupts the agent to replace C-1047 with C-1048 and request HIGH priority, and then gives the Branch Supervisor routing instruction by voice. Gemini's captured replies use Hinglish, including “Aapke liye plan taiyaar hai” and “Plans update kar diye gaye hain.”

The deterministic policy validator rejected an incorrect initial owner for the address-proof finding. Gemini revised it to Document Operations before the final user-requested Branch Supervisor routing. Explicit UI approval created three Firestore cases. The same IDs remained after refresh.

The final cases from the run are CASE-D6CE7AE65E904410A5C27DC270967909, CASE-FC52E4B089EB4D358C5C4FA45777A3C3 and CASE-48E7ACED4A9E4655BCB0956248B1E125. The demo edit uses the timestamped microphone and Gemini PCM streams with their original interruption timing. A silent processing interval before the first model readback is shortened. The opening and outcome narration are in English. The conversation subtitles are Romanized Hinglish and name each speaker. All 16 backend tests passed during this revision.

The Hinglish export runs 100.36 seconds at 1920x1080. The employee interruption occurs around 45.3 seconds. The encoded video decodes completely, its measured audio peak is -1.8 dB, and the full soundtrack contains no interval below -38 dB lasting four seconds or longer. The final model acknowledgment ends at a complete “Updated plan ready hai” phrase before the narrated approval section.

Cloud Run revision voxcomply-00007-b4g serves the Hinglish demonstration. The clean public MP4 URL returned HTTP 200 and matched the local export byte for byte. Its SRT also matched and contained the Hinglish correction. An anonymous Chrome context decoded 1920x1080 at 100.36 seconds and sought to and played the interruption at 45 seconds. The encoded microphone and Gemini samples matched the fresh captured streams at correlations of 0.999 and 0.997.

## Initial submission PDF refresh, 13 December

`output/pdf/VoxComply-AI-Prototype.pdf` retains the original five-page structure and cover content, with colors aligned to the evergreen and sage workspace. The review slide now uses the actual latest Hinglish session screenshot, including revision 4, policy evidence and the approval control. The workflow and verification slides describe spoken correction and owner routing. A receipt screenshot shows the three cases from that session after refresh. The final slide includes clickable links to the public prototype, the clean canonical demo URL and the source repository.

All five pages were rendered with Poppler and visually inspected. Text remains within the page bounds, the three PDF link annotations contain the intended URLs, and no replacement characters or stale typed-routing claim remain. The final PDF is 212,326 bytes, below the submission's 5 MB limit. The original local PowerPoint source and implementation handoff were preserved. All 16 backend tests passed during this PDF update.

## Official template alignment, 13 December

The five-slide summary has been superseded by a twelve-slide PDF at the same output path. The supplied Build with Google Gemini idea submission template contains twelve slides and marks UI mockups and estimated implementation cost as optional. The current PDF includes both optional sections. It reuses the template's supplied cover, body branding and closing artwork, with new native PDF text and diagrams. It follows the section order below.

| Template section | Current PDF content |
| --- | --- |
| 1. Team and problem statement | RegNexus AI, team leader Sangram Jadhav and PS02 |
| 2. Brief about the idea | Branch review problem and the implemented voice-to-case workflow |
| 3. Opportunity and USP | Live correction, policy evidence and approval control, without unverified competitor claims |
| 4. Features | Implemented voice, Hinglish, findings, policy evidence, approval and receipts |
| 5. Process/use-case diagram | Six-step flow from spoken report through approval to audit and refresh |
| 6. UI mockups, optional | Actual current UI screenshot from revision 4 of the Hinglish session |
| 7. Architecture diagram | Browser, Cloud Run/FastAPI, ADK, Gemini Live, deterministic workflow and Firestore |
| 8. Technologies | The deployed stack, replacing the earlier proposed React/Firebase design |
| 9. Gemini Enterprise and agent design | The four actual agent tools and the trusted UI approval boundary |
| 10. Estimated cost, optional | The $100 prototype budget target, usage controls and explicit estimation limits |
| 11. Hackathon requirements | Recorded results, case receipts, evaluation limits and working submission links |
| 12. Closing | Supplied thank-you artwork with app, Hinglish video and repository links |

All twelve slides were rendered with Poppler and inspected individually. Diagram connectors were checked visually, including the direct UI approval route. Native PDF text fits within each page without text overlap. The six link annotations point to the intended three public destinations, and the video links use the clean canonical URL. The final PDF is 934,850 bytes, below the 5 MB upload limit. All 16 backend tests passed. The original template, private source PowerPoint and implementation handoff remain unchanged.
