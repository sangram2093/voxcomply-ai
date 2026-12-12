import { LiveAudio } from "./audio.js";

const $ = id => document.getElementById(id);
const SEP = " · ";
const stages = [...$("workflow").children];
const labels = {
  DRAFT: "Draft",
  CLARIFYING: "Needs details",
  PENDING_APPROVAL: "Awaiting approval",
  APPROVED: "Approved",
  COMPLETED: "Recorded",
};
const auditLabels = {
  draft_updated: "Draft updated",
  plan_superseded: "Previous plan superseded",
  validation_blocked: "Validation needs input",
  evidence_attached: "Policy evidence attached",
  approval_requested: "Approval requested",
  plan_approved: "Explicit approval recorded",
  execution_started: "Execution opened",
  case_created: "Remediation case created",
  check_recorded: "Check recorded",
  execution_failed: "Execution could not be confirmed",
};
const example = [
  ["Aaj maine branch B-01 ke 12 records check kiye. C-1042 aur C-1047 mein consent evidence missing hai, aur C-1051 ka address proof expire ho gaya.", "Three findings staged with policy evidence and default routing."],
  ["Correction, C-1047 nahi, C-1048. Second consent issue HIGH priority karo.", "C-1048 replaced C-1047. The operator requested HIGH priority."],
  ["Yes, assign the address proof case to the Branch Supervisor.", "The owner changed and a new plan is ready for explicit review."],
];
let state;
let config;
let busy = false;
let voice = null;
let editorRevision;
let tools = [];
const partials = { user: null, agent: null };

function element(tag, text, css) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  if (css) node.className = css;
  return node;
}

async function api(path, method = "GET", body) {
  const response = await fetch(path, {
    method,
    headers: { "Content-Type": "application/json", "X-VoxComply": "workspace" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = Array.isArray(data.detail) ? "Check the draft fields and try again." : data.detail;
    const error = new Error(detail || "The workspace could not complete the request.");
    error.status = response.status;
    throw error;
  }
  return data;
}

function notice(message) {
  $("notice-text").textContent = message;
  $("notice").hidden = !message;
}

function applyState(next) {
  if (state?.draft_id === next.draft_id &&
      (next.revision < state.revision || next.audit.length < state.audit.length)) return;
  state = next;
  render();
}

function render() {
  const { draft, plan, revision, status, receipt, issues, demo_step: step } = state;
  document.body.dataset.workflow = status.toLowerCase();
  const emptyTranscript = $("transcript-empty");
  emptyTranscript.querySelector("strong").textContent = receipt ? "This check is recorded" : "Your conversation starts here";
  emptyTranscript.querySelector("p").textContent = receipt
    ? "Review the case receipts and audit trail below."
    : "Describe the branch, records reviewed and any exceptions.";
  $("branch").textContent = draft.branch_id || "—";
  $("count").textContent = draft.records_checked ?? "—";
  $("exceptions").textContent = revision ? draft.findings.length : "—";
  $("plan-status").textContent = labels[status];
  $("plan-status").className = `pill plan-status ${receipt ? "completed" : plan ? "pending" : ""}`;
  $("revision").textContent = revision ? `Revision ${revision}` : "Awaiting findings";
  $("approval-hint").textContent = receipt ? "Remediation remains open. See the receipt below."
    : plan ? `Review ${plan.findings.length} proposed ${plan.findings.length === 1 ? "case" : "cases"} before approving.`
      : "Capture the check to prepare a plan for review.";
  $("approve").disabled = busy || !plan || Boolean(receipt);
  $("edit").disabled = busy || Boolean(receipt);
  $("new-check").disabled = busy;
  $("example-next").disabled = busy || Boolean(voice) || Boolean(receipt) || step === 3 || (revision > 0 && step === 0);
  $("example-title").textContent = step ? "Golden scenario · Offline replay" : "Golden scenario";
  $("example-description").textContent = [
    "Try a synthetic check, correction and approval.", "Correct the second record and escalate priority.",
    "Revise the routing before final approval.", "Review revision 3 and approve to create cases.",
  ][step];
  $("example-next").textContent = ["Run example →", "Apply correction →", "Change owner →", "Replay complete"][step];
  renderVoice();
  renderFindings(plan?.findings ?? draft.findings);
  const issueList = $("issues");
  issueList.hidden = status !== "CLARIFYING";
  issueList.replaceChildren(...issues.map(issue => element("li", issue)));
  const attached = new Map(plan?.findings.map(({ policy }) => [policy.id, policy]) || []);
  $("policy-count").textContent = attached.size ? `${attached.size} attached · Synthetic` : "Synthetic SOP library";
  const policies = attached.size ? [...attached.values()] : Object.values(config.fixtures.policies);
  $("policies").replaceChildren(...policies.map(policyCard));
  const current = receipt ? 5 : status === "APPROVED" ? 4 : plan ? 3 : revision ? 1 : 0;
  stages.forEach((stage, index) => {
    stage.classList.toggle("done", index < current);
    if (index === current) stage.setAttribute("aria-current", "step");
    else stage.removeAttribute("aria-current");
  });
  $("storage").textContent = config.storage === "firestore" ? "Firestore persistence" : "SQLite persistence";
  renderAudit();
}

function renderFindings(findings) {
  const target = $("findings");
  if (!findings.length) {
    target.replaceChildren(element("div", "Capture or add findings to begin the review.", "empty-findings"));
    return;
  }
  const list = element("ul", null, "finding-list");
  const header = element("li", null, "finding finding-header");
  header.setAttribute("aria-hidden", "true");
  header.append(...["Record", "Exception", "Priority", "Assigned owner"].map(text => element("span", text)));
  list.append(header);
  for (const [index, finding] of findings.entries()) {
    const findingId = finding.finding_id || `F-${String(index + 1).padStart(2, "0")}`;
    const change = state.changes.find(item => item.finding_id === findingId);
    const row = element("li", null, change ? "finding changed" : "finding");
    const record = element("div");
    record.append(element("span", finding.record_id || "ID needed", "finding-id"));
    if (change?.fields.includes("record_id") && change.previous_record_id) {
      record.append(element("small", `Was ${change.previous_record_id}`));
    }
    const priority = element("div");
    priority.append(element("span", finding.priority || "—", finding.priority === "HIGH" ? "priority high" : "priority"));
    if (finding.priority_reason === "Operator requested") priority.append(element("small", "Requested"));
    row.append(record, element("span", config.fixtures.policies[finding.exception_type]?.title || "Type needed"),
      priority, element("span", finding.owner || "—"));
    list.append(row);
  }
  target.replaceChildren(list);
}

function policyCard(policy) {
  const node = element("article", null, "policy");
  node.append(element("strong", policy.id), element("small", `v${policy.version}`), element("p", policy.excerpt));
  return node;
}

function renderAudit() {
  $("audit-empty").hidden = Boolean(state.audit.length);
  $("audit-list").replaceChildren(...[...state.audit].reverse().map(entry => {
    const li = element("li");
    const dot = element("i");
    dot.setAttribute("aria-hidden", "true");
    const description = element("div");
    const context = [entry.actor, `Revision ${entry.revision}`];
    const details = entry.details;
    if (details.record_id) context.push(details.record_id, details.owner, details.priority, details.case_id);
    if (details.policies) context.push(...Object.entries(details.policies).map(([id, version]) => `${id} v${version}`));
    if (details.approval_revoked) context.push("Prior approval revoked");
    if (entry.event === "plan_superseded") context.push(`Replaced revision ${details.previous_revision}`);
    if (details.cases_created) context.push(`${details.cases_created} cases committed`);
    description.append(element("strong", auditLabels[entry.event] || entry.event), element("small", context.join(SEP)));
    const time = element("time", new Date(entry.timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" }));
    time.dateTime = entry.timestamp;
    li.append(dot, description, time);
    return li;
  }));
  const target = $("receipt");
  target.hidden = !state.receipt;
  target.replaceChildren();
  if (!state.receipt) return;
  const { cases, check } = state.receipt;
  const card = element("div", null, "receipt");
  const list = element("ul", null, "receipt-list");
  for (const item of cases) {
    const li = element("li");
    li.append(element("strong", `${item.record_id} · ${item.priority}`),
      element("span", item.owner), element("code", item.case_id));
    list.append(li);
  }
  card.append(element("h3", `${cases.length} remediation ${cases.length === 1 ? "case" : "cases"} created`),
    element("p", `Recorded, remediation open · ${check.check_id}`), list);
  target.append(card);
}

function appendTurn(role, label, message, correction = false) {
  const log = $("transcript");
  const turn = element("div", null, `turn ${role}${correction ? " correction" : ""}`);
  turn.append(element("strong", label), element("p", message));
  $("transcript-empty").hidden = true;
  log.append(turn);
  log.scrollTop = log.scrollHeight;
  return turn.lastElementChild;
}

function showExample(step) {
  const [spoken, outcome] = example[step - 1];
  appendTurn("user", step === 2 ? "Example correction" : "Example operator", spoken, step === 2);
  appendTurn("agent", "Replay outcome", outcome);
}

function finishTranscript() {
  partials.user = null;
  partials.agent = null;
}

async function action(operation) {
  busy = true;
  notice("");
  render();
  try {
    await operation();
  } catch (error) {
    notice(error.message);
    if (error.status === 409) {
      try { applyState((await api("/api/workspace")).state); } catch { /* Keep the last visible state. */ }
    }
  } finally {
    busy = false;
    render();
  }
}

function options(select, rows, value) {
  select.replaceChildren(...rows.map(([key, label]) => new Option(label, key)));
  select.value = value ?? "";
}

function editorRow(finding = {}) {
  const row = element("fieldset", null, "editor-row");
  const fields = element("div", null, "fields");
  const controls = {};
  for (const [key, label] of [["record_id", "Record"], ["exception_type", "Exception"], ["priority", "Priority"], ["owner", "Owner"]]) {
    const field = element("label", label);
    controls[key] = element("select");
    controls[key].name = key;
    field.append(controls[key]);
    fields.append(field);
  }
  const { record_id: record, exception_type: kind, priority, owner } = controls;
  const fixtures = config.fixtures;
  options(record, [["", "Select record"], ...fixtures.record_ids.map(id => [id, id])], finding.record_id);
  options(kind, [["", "Select exception"], ...Object.entries(fixtures.policies).map(([id, policy]) => [id, policy.title])], finding.exception_type);
  options(priority, [["", "Policy default"], ["MEDIUM", "Medium"], ["HIGH", "High"]], finding.priority);
  function updateOwners(value) {
    const allowed = fixtures.policies[kind.value]?.allowed_owners || [];
    options(owner, [["", "Policy default"], ...allowed.map(name => [name, name])], value);
    if (owner.selectedIndex < 0) owner.value = "";
  }
  kind.addEventListener("change", () => updateOwners());
  updateOwners(finding.owner);
  const remove = element("button", "Remove exception", "link");
  remove.type = "button";
  remove.addEventListener("click", () => {
    row.remove();
    numberRows();
    $("add-finding").focus();
  });
  row.append(element("legend", "Exception"), fields, remove);
  $("edit-findings").append(row);
  numberRows();
  return record;
}

function numberRows() {
  [...$("edit-findings").children].forEach((row, index) => {
    row.querySelector("legend").textContent = `Exception ${index + 1}`;
  });
  $("add-finding").disabled = $("edit-findings").children.length >= 12;
}

function voiceStatus(text) {
  $("voice-status").textContent = text;
}

function meter(level) {
  const scale = Math.min(1, 0.18 + Math.sqrt(level) * 1.2);
  $("waveform").style.setProperty("--activity", scale.toFixed(3));
}

function renderVoice() {
  const available = config.live && !state.receipt;
  document.body.dataset.voice = voice?.ready ? "connected" : voice ? "connecting" : "idle";
  $("voice-button").disabled = !available && !voice;
  $("voice-button-label").textContent = voice ? "Stop session" : "Start voice session";
  $("text-only").hidden = !available || Boolean(voice);
  $("text-form").hidden = !voice?.ready;
  $("mode").classList.toggle("connected", Boolean(voice?.ready));
  $("mode").replaceChildren(element("i"), document.createTextNode(
    voice?.ready ? "Gemini Live connected" : config.live ? "Gemini Live configured" : "Offline workspace"));
  $("voice-hint").textContent = voice?.ready ? `${config.model} · ${config.voice_seconds}s maximum`
    : voice ? "Connecting to Gemini Live…" : state.receipt ? "Start a new check to begin another session."
      : config.live ? "You can interrupt and correct the agent." : "Use the example or capture findings with Edit draft.";
  if (!voice) voiceStatus(config.live ? "Standby" : "Offline");
}

async function startVoice(mic) {
  const session = { socket: null, ready: false };
  const audio = new LiveAudio(voiceStatus, meter);
  session.audio = audio;
  audio.idleLabel = mic ? "Listening" : "Text connected";
  voice = session;
  notice("");
  render();
  voiceStatus(mic ? "Starting microphone" : "Connecting");
  try {
    await audio.open(mic, frame => {
      if (session.ready && session.socket?.readyState === WebSocket.OPEN && session.socket.bufferedAmount < 32768) {
        session.socket.send(frame);
      }
    });
    if (voice !== session) return;
    const protocol = location.protocol === "https:" ? "wss:" : "ws:";
    const socket = new WebSocket(`${protocol}//${location.host}/ws/live`);
    session.socket = socket;
    socket.binaryType = "arraybuffer";
    voiceStatus("Connecting");
    session.timer = setTimeout(() => {
      if (voice === session && !session.ready) stopVoice("Gemini Live did not connect. Try again or edit the draft.");
    }, 20000);
    socket.onmessage = ({ data }) => {
      if (voice !== session) return;
      if (data instanceof ArrayBuffer) {
        audio.play(data);
        return;
      }
      handleVoice(JSON.parse(data), session);
    };
    socket.onclose = () => {
      if (voice === session) stopVoice(session.ready ? "Voice session ended. Your draft is saved."
        : "Gemini Live did not connect. Check the workspace configuration.");
    };
  } catch (error) {
    if (voice === session) stopVoice(error.name === "NotAllowedError"
      ? "Microphone permission was declined. Choose Use text or edit the draft."
      : error.message);
  }
}

function handleVoice(event, session) {
  if (event.type === "ready") {
    clearTimeout(session.timer);
    session.ready = true;
    render();
    voiceStatus(session.audio.idleLabel);
  } else if (event.type === "transcript") {
    if (event.text) {
      const label = event.role === "user" ? "Operator" : "Gemini";
      const partial = partials[event.role];
      if (partial) partial.textContent = event.final ? event.text : partial.textContent + event.text;
      else partials[event.role] = appendTurn(event.role, label, event.text);
      $("transcript").scrollTop = $("transcript").scrollHeight;
    }
    if (event.final) partials[event.role] = null;
  } else if (event.type === "interruption") {
    session.audio.clear();
    finishTranscript();
    appendTurn("agent", "Interruption", "Playback stopped.", true);
    voiceStatus(session.audio.idleLabel);
  } else if (event.type === "tool") {
    const names = { get_draft: "Read draft", prepare_check: "Prepare plan", lookup_policy: "Look up policy", get_record: "Verify record" };
    tools = [...tools, names[event.name] || "Agent tool"].slice(-5);
    $("tools").textContent = `Live tool activity · ${tools.join(" → ")}`;
    $("tools").hidden = false;
    if (!session.audio.sources.size) voiceStatus("Reviewing findings");
  } else if (event.type === "state") {
    applyState(event.state);
  } else if (event.type === "turn_complete") {
    finishTranscript();
    if (!session.audio.sources.size) voiceStatus(session.audio.idleLabel);
  } else if (event.type === "error") {
    stopVoice(event.message);
  }
}

function stopVoice(message) {
  if (!voice) return;
  const { socket, audio, timer } = voice;
  voice = null;
  clearTimeout(timer);
  if (socket && socket.readyState < WebSocket.CLOSING) socket.close();
  audio.close();
  finishTranscript();
  render();
  if (message) notice(message);
}

$("dismiss-notice").addEventListener("click", () => notice(""));
$("voice-button").addEventListener("click", () => voice ? stopVoice() : startVoice(true));
$("text-only").addEventListener("click", () => startVoice(false));
$("text-form").addEventListener("submit", event => {
  event.preventDefault();
  const input = $("text-message");
  const text = input.value.trim();
  if (!text || !voice?.ready || voice.socket.readyState !== WebSocket.OPEN) return;
  appendTurn("user", "Operator · Typed", text);
  voice.socket.send(JSON.stringify({ type: "text", text }));
  voiceStatus("Reviewing findings");
  input.value = "";
});
$("example-next").addEventListener("click", () => action(async () => {
  const result = await api("/api/demo/next", "POST", { expected_revision: state.revision });
  applyState(result);
  showExample(result.demo_step);
}));
$("approve").addEventListener("click", () => action(async () => {
  const { plan_id, revision, content_hash } = state.plan;
  const result = await api("/api/plan/approve-execute", "POST", { plan_id, revision, content_hash });
  applyState(result);
  if (result.receipt) $("receipt").scrollIntoView({ block: "nearest" });
}));
$("new-check").addEventListener("click", () => $("reset-dialog").showModal());
$("cancel-reset").addEventListener("click", () => $("reset-dialog").close());
$("confirm-reset").addEventListener("click", () => {
  $("reset-dialog").close();
  stopVoice();
  action(async () => {
    const fresh = await api("/api/workspace/new", "POST");
    for (const turn of $("transcript").querySelectorAll(".turn")) turn.remove();
    $("transcript-empty").hidden = false;
    $("tools").hidden = true;
    tools = [];
    applyState(fresh);
  });
});
$("edit").addEventListener("click", () => {
  editorRevision = state.revision;
  $("editor-revision").textContent = `Editing revision ${editorRevision} · Synthetic records only`;
  $("editor-error").hidden = true;
  options($("edit-branch"), [["", "Select branch"], [config.fixtures.branch_id, config.fixtures.branch_id]], state.draft.branch_id);
  $("edit-count").value = state.draft.records_checked ?? "";
  $("edit-findings").replaceChildren();
  for (const finding of state.draft.findings) editorRow(finding);
  numberRows();
  $("editor").showModal();
});
$("add-finding").addEventListener("click", () => editorRow().focus());
$("close-editor").addEventListener("click", () => $("editor").close());
$("draft-form").addEventListener("submit", async event => {
  event.preventDefault();
  const data = {
    expected_revision: editorRevision,
    branch_id: $("edit-branch").value,
    records_checked: $("edit-count").value ? Number($("edit-count").value) : null,
    findings: [...$("edit-findings").children].map(row => {
      const read = name => row.querySelector(`[name="${name}"]`).value;
      return { record_id: read("record_id"), exception_type: read("exception_type"),
        priority: read("priority") || null, owner: read("owner") || null };
    }),
  };
  $("save-draft").disabled = true;
  $("editor-error").hidden = true;
  try {
    applyState(await api("/api/draft", "PUT", data));
    $("editor").close();
  } catch (error) {
    $("editor-error").textContent = error.status === 409
      ? `${error.message} Close the editor and reopen the current draft.` : error.message;
    $("editor-error").hidden = false;
    if (error.status === 409) {
      const latest = await api("/api/workspace");
      applyState(latest.state);
    }
  } finally {
    $("save-draft").disabled = false;
  }
});

for (let index = 0; index < 45; index += 1) {
  const bar = element("i");
  const height = 6 + Math.abs(Math.sin(index * 1.13)) * (14 + 31 * Math.sin(Math.PI * index / 44));
  bar.style.setProperty("--bar", `${height.toFixed(1)}px`);
  $("waveform").append(bar);
}

try {
  const result = await api("/api/workspace");
  config = result.config;
  applyState(result.state);
  for (let step = 1; step <= state.demo_step; step += 1) showExample(step);
} catch (error) {
  notice(error.message);
}
