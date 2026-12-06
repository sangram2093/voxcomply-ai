"""Prepare synthetic findings and execute one explicitly approved check."""

import hashlib
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Annotated, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from .storage import Store

FIXTURES = json.loads((Path(__file__).resolve().parents[1] / "data" / "fixtures.json").read_text(encoding="utf-8"))
POLICIES = FIXTURES["policies"]
REVISION_LIMIT = 60


class WorkflowError(Exception):
    def __init__(self, message: str, status: int = 409):
        super().__init__(message)
        self.status = status


class TypedInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)


class FindingInput(TypedInput):
    record_id: Annotated[str, StringConstraints(max_length=16)] = ""
    exception_type: Annotated[str, StringConstraints(max_length=35)] = ""
    priority: Literal["MEDIUM", "HIGH"] | None = None
    owner: Annotated[str, StringConstraints(max_length=30)] | None = None


class DraftInput(TypedInput):
    branch_id: Annotated[str, StringConstraints(max_length=16)] = ""
    records_checked: int | None = Field(default=None, ge=1, le=500)
    findings: list[FindingInput] = Field(default_factory=list, max_length=12)


class DraftUpdate(DraftInput):
    expected_revision: int = Field(ge=0)


class PlanReference(TypedInput):
    plan_id: str = Field(pattern=r"^PLN-[a-f0-9]{32}$")
    revision: int = Field(ge=1)
    content_hash: str = Field(pattern=r"^[a-f0-9]{64}$")


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds")


def identifier(prefix: str) -> str:
    return f"{prefix}-{uuid4().hex}"


def canonical_id(value: str, allowed: list[str]) -> str:
    value = value.strip().upper()
    compact = value.replace("-", "").replace(" ", "")
    return next((known for known in allowed if known.replace("-", "") == compact), value)


def audit(state: dict, event: str, actor: str, **details):
    state["audit"].append({
        "sequence": len(state["audit"]) + 1,
        "event": event,
        "actor": actor,
        "revision": state["revision"],
        "timestamp": now(),
        "details": details,
    })


def validate(draft: dict) -> tuple[list[dict], list[str]]:
    issues = []
    resolved = []
    if draft["branch_id"] != FIXTURES["branch_id"]:
        issues.append("Enter the synthetic branch B-01.")
    if draft["records_checked"] is None:
        issues.append("Enter the number of records reviewed.")
    elif len(draft["findings"]) > draft["records_checked"]:
        issues.append("Exceptions cannot exceed the number of records reviewed.")
    if not draft["findings"]:
        issues.append("Add at least one reported exception.")

    seen = set()
    for number, finding in enumerate(draft["findings"], 1):
        record, kind = finding["record_id"], finding["exception_type"]
        key = (record, kind)
        if record not in FIXTURES["record_ids"]:
            issues.append(f"Finding {number} needs a known synthetic record ID.")
        if key in seen:
            issues.append(f"Finding {number} duplicates an existing exception.")
        seen.add(key)
        policy = POLICIES.get(kind)
        if not policy:
            issues.append(f"Finding {number} needs a supported exception type.")
            continue
        owner = finding["owner"] or policy["allowed_owners"][0]
        if owner not in policy["allowed_owners"]:
            issues.append(f"Finding {number} needs an owner allowed by {policy['id']}.")
        priority = finding["priority"] or policy["default_priority"]
        resolved.append({
            "finding_id": f"F-{number:02d}",
            "record_id": record,
            "exception_type": kind,
            "priority": priority,
            "priority_reason": "Operator requested" if priority != policy["default_priority"] else "Synthetic policy default",
            "owner": owner,
            "policy": policy,
        })
    return resolved, issues


def plan_content(draft: dict, findings: list[dict]) -> dict:
    return {
        "branch_id": draft["branch_id"],
        "records_checked": draft["records_checked"],
        "findings": findings,
        "operations": ["Create remediation cases", "Record the check", "Append audit events"],
    }


def digest(content: dict) -> str:
    return hashlib.sha256(json.dumps(content, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


class Workflow:
    def __init__(self, store: Store):
        self.store = store

    def create(self, key: str) -> dict:
        draft = DraftInput().model_dump()
        state = {
            "draft_id": identifier("DRF"),
            "draft": draft,
            "revision": 0,
            "issues": validate(draft)[1],
            "status": "DRAFT",
            "plan": None,
            "approval": None,
            "receipt": None,
            "audit": [],
            "demo_step": 0,
            "changes": [],
        }
        self.store.create(key, state)
        return state

    def read(self, key: str) -> dict:
        state = self.store.read(key)
        if state is None:
            raise WorkflowError("Open a workspace first.", 404)
        return state

    def update(self, key: str, update: DraftUpdate, actor: str, demo_step: int = 0) -> dict:
        draft = update.model_dump(exclude={"expected_revision"})
        draft["branch_id"] = canonical_id(draft["branch_id"], [FIXTURES["branch_id"]])
        for finding in draft["findings"]:
            finding["record_id"] = canonical_id(finding["record_id"], FIXTURES["record_ids"])

        def mutate(state):
            if state["receipt"]:
                raise WorkflowError("This check is recorded. Start a new check to capture more findings.")
            if state["revision"] != update.expected_revision:
                raise WorkflowError("The draft changed. Review the latest revision and try again.")
            if draft == state["draft"]:
                return
            if state["revision"] >= REVISION_LIMIT:
                raise WorkflowError("This workspace has reached its draft limit. Start a new check.")
            old_rows = state["draft"]["findings"]
            changes = [
                {
                    "finding_id": f"F-{index + 1:02d}",
                    "fields": [field for field in row if row[field] != old_rows[index][field]],
                    "previous_record_id": old_rows[index]["record_id"],
                }
                for index, row in enumerate(draft["findings"])
                if index < len(old_rows) and row != old_rows[index]
            ]
            state["revision"] += 1
            previous_plan = state["plan"]
            if previous_plan:
                audit(state, "plan_superseded", actor, previous_revision=previous_plan["revision"],
                      approval_revoked=state["approval"] is not None, plan_id=previous_plan["plan_id"])
            state.update(draft=draft, plan=None, approval=None, demo_step=demo_step, changes=changes)
            audit(state, "draft_updated", actor, findings=len(draft["findings"]), changed_findings=changes)
            findings, issues = validate(draft)
            state["issues"] = issues
            if issues:
                state["status"] = "CLARIFYING"
                audit(state, "validation_blocked", "Workflow", issues=issues)
                return
            content = plan_content(draft, findings)
            state["plan"] = {
                **content,
                "plan_id": identifier("PLN"),
                "revision": state["revision"],
                "content_hash": digest(content),
                "generated_at": now(),
            }
            state["status"] = "PENDING_APPROVAL"
            policies = {item["policy"]["id"]: item["policy"]["version"] for item in findings}
            audit(state, "evidence_attached", "Workflow", policies=policies)
            audit(state, "approval_requested", "Workflow", plan_id=state["plan"]["plan_id"],
                  content_hash=state["plan"]["content_hash"])

        return self.store.change(key, mutate)

    def act(self, key: str, ref: PlanReference, *, approve: bool, execute: bool) -> dict:
        def mutate(state):
            plan = state["plan"]
            if not plan:
                raise WorkflowError("Prepare a valid plan before approving it.")
            if any(plan[field] != value for field, value in ref.model_dump().items()):
                raise WorkflowError("This plan is stale. Review and approve the current revision.")
            if state["receipt"]:
                return
            findings, issues = validate(state["draft"])
            if issues or digest(plan_content(state["draft"], findings)) != ref.content_hash:
                raise WorkflowError("The plan no longer matches the evidence. Update the draft before approving.")
            existing = state["approval"]
            valid_approval = existing and not existing["consumed"] and datetime.fromisoformat(existing["expires_at"]) > datetime.now(UTC)
            if approve and not valid_approval:
                state["approval"] = {
                    **ref.model_dump(),
                    "approval_id": identifier("APR"),
                    "approved_at": now(),
                    "expires_at": (datetime.now(UTC) + timedelta(minutes=5)).isoformat(),
                    "consumed": False,
                    "actor": "Operator",
                    "channel": "Explicit UI action",
                }
                state["status"] = "APPROVED"
                audit(state, "plan_approved", "Operator", approval_id=state["approval"]["approval_id"],
                      plan_id=ref.plan_id, content_hash=ref.content_hash, channel=state["approval"]["channel"],
                      expires_at=state["approval"]["expires_at"])
            if not execute:
                return
            approval = state["approval"]
            if not approval or approval["consumed"] or any(
                approval[field] != value for field, value in ref.model_dump().items()
            ) or datetime.fromisoformat(approval["expires_at"]) <= datetime.now(UTC):
                raise WorkflowError("Explicit approval of this revision is required before execution.")
            self._commit(state, plan, approval)

        return self.store.change(key, mutate)

    def _commit(self, state: dict, plan: dict, approval: dict):
        created = now()
        check_id = identifier("CHK").upper()
        audit(state, "execution_started", "Workflow", check_id=check_id, plan_id=plan["plan_id"])
        cases = []
        for finding in plan["findings"]:
            case = {
                **finding,
                "case_id": identifier("CASE").upper(),
                "check_id": check_id,
                "status": "OPEN",
                "created_at": created,
            }
            cases.append(case)
            audit(state, "case_created", "Workflow", check_id=check_id, case_id=case["case_id"],
                  record_id=case["record_id"], owner=case["owner"], priority=case["priority"],
                  policy_id=case["policy"]["id"], policy_version=case["policy"]["version"])
        state["receipt"] = {
            "check": {
                "check_id": check_id, "branch_id": plan["branch_id"],
                "check_type": "Customer document review", "records_checked": plan["records_checked"],
                "exceptions_reported": len(cases), "status": "RECORDED_REMEDIATION_OPEN",
                "created_at": created, "plan_id": plan["plan_id"], "revision": plan["revision"],
            },
            "cases": cases,
        }
        approval["consumed"] = True
        state["status"] = "COMPLETED"
        audit(state, "check_recorded", "Workflow", check_id=check_id, cases_created=len(cases),
              approval_id=approval["approval_id"])

    def record_failure(self, key: str, ref: PlanReference):
        def mutate(state):
            plan = state["plan"]
            if not state["receipt"] and plan and plan["plan_id"] == ref.plan_id:
                audit(state, "execution_failed", "Workflow", plan_id=ref.plan_id)

        self.store.change(key, mutate)
