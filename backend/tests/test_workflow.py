from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from backend.main import COOKIE, create_app, workspace_key
from backend.storage import SQLiteStore
from backend.workflow import Workflow

HEADERS = {"X-VoxComply": "workspace"}


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    monkeypatch.setenv("VOXCOMPLY_LIVE", "0")
    monkeypatch.setenv("VOXCOMPLY_STORAGE", "sqlite")
    store = SQLiteStore(tmp_path / "workflow.sqlite")
    with TestClient(create_app(store), headers=HEADERS) as client:
        client.get("/api/workspace").raise_for_status()
        yield client, store


def replay(client, revision=0):
    return client.post("/api/demo/next", json={"expected_revision": revision}).raise_for_status().json()


def reference(state):
    return {key: state["plan"][key] for key in ("plan_id", "revision", "content_hash")}


@pytest.mark.parametrize(
    ("finding", "message"),
    [
        ({"exception_type": "MISSING_CONSENT"}, "record ID"),
        ({"record_id": "C-9999", "exception_type": "MISSING_CONSENT"}, "record ID"),
        ({"record_id": "C-1042", "exception_type": "UNKNOWN_POLICY"}, "exception type"),
        ({"record_id": "C-1042", "exception_type": "MISSING_CONSENT", "owner": "Branch Supervisor"}, "allowed"),
    ],
)
def test_invalid_findings_cannot_produce_a_plan(workspace, finding, message):
    client, _ = workspace
    result = client.put("/api/draft", json={
        "expected_revision": 0, "branch_id": "B-01", "records_checked": 12, "findings": [finding],
    }).raise_for_status().json()
    assert result["status"] == "CLARIFYING"
    assert result["plan"] is None
    assert any(message in issue for issue in result["issues"])
    assert result["receipt"] is None


def test_no_approval_no_cases(workspace):
    client, _ = workspace
    plan = reference(replay(client))
    assert client.post("/api/plan/execute", json=plan).status_code == 409
    assert client.get("/api/workspace").json()["state"]["receipt"] is None


def test_spoken_id_formatting_matches_only_existing_records(workspace):
    client, _ = workspace
    state = client.put("/api/draft", json={
        "expected_revision": 0, "branch_id": "B01", "records_checked": 12,
        "findings": [{"record_id": "c1042", "exception_type": "MISSING_CONSENT"}],
    }).raise_for_status().json()
    assert state["plan"]["findings"][0]["record_id"] == "C-1042"
    assert state["plan"]["branch_id"] == "B-01"


def test_correction_and_routing_invalidate_approval(workspace):
    client, _ = workspace
    original = reference(replay(client))
    client.post("/api/plan/approve", json=original).raise_for_status()
    corrected = replay(client, 1)
    assert corrected["approval"] is None
    assert corrected["plan"]["findings"][1]["record_id"] == "C-1048"
    assert corrected["plan"]["findings"][1]["priority"] == "HIGH"
    assert any(event["details"].get("approval_revoked") for event in corrected["audit"])
    assert client.post("/api/plan/execute", json=original).status_code == 409
    assert client.post("/api/plan/approve-execute", json=original).status_code == 409

    revised = reference(corrected)
    client.post("/api/plan/approve", json=revised).raise_for_status()
    routed = replay(client, 2)
    assert routed["approval"] is None
    assert routed["plan"]["findings"][2]["owner"] == "Branch Supervisor"
    assert client.post("/api/plan/execute", json=revised).status_code == 409


def test_golden_path_commits_exactly_three_cases_and_survives_restart(workspace):
    client, store = workspace
    state = replay(client)
    state = replay(client, state["revision"])
    state = replay(client, state["revision"])
    assert [event["event"] for event in state["audit"]].count("approval_requested") == 3
    plan = reference(state)
    done = client.post("/api/plan/approve-execute", json=plan).raise_for_status().json()
    check = done["receipt"]["check"]
    cases = done["receipt"]["cases"]
    assert check["status"] == "RECORDED_REMEDIATION_OPEN"
    assert (check["branch_id"], check["records_checked"], check["exceptions_reported"]) == ("B-01", 12, 3)
    assert [(row["record_id"], row["priority"], row["owner"], row["policy"]["id"]) for row in cases] == [
        ("C-1042", "MEDIUM", "KYC Operations", "SOP-KYC-04"),
        ("C-1048", "HIGH", "KYC Operations", "SOP-KYC-04"),
        ("C-1051", "MEDIUM", "Branch Supervisor", "SOP-KYC-07"),
    ]
    assert len({row["case_id"] for row in cases}) == 3
    assert all(row["check_id"] == check["check_id"] and row["status"] == "OPEN" for row in cases)
    assert done["approval"]["consumed"]
    assert [event["event"] for event in done["audit"]][-6:] == [
        "plan_approved", "execution_started", "case_created", "case_created", "case_created", "check_recorded",
    ]
    assert client.post("/api/plan/approve-execute", json=plan).json() == done
    with TestClient(create_app(SQLiteStore(store.path)), cookies={COOKIE: client.cookies[COOKIE]}) as restarted:
        assert restarted.get("/api/workspace").json()["state"] == done


def test_parallel_requests_return_the_same_receipt(workspace):
    client, store = workspace
    plan = reference(replay(client))
    token = client.cookies[COOKIE]

    def execute():
        with TestClient(create_app(store), headers=HEADERS, cookies={COOKIE: token}) as other:
            return other.post("/api/plan/approve-execute", json=plan).raise_for_status().json()

    with ThreadPoolExecutor(max_workers=4) as threads:
        results = list(threads.map(lambda _: execute(), range(4)))
    assert all(result == results[0] for result in results)
    assert [event["event"] for event in results[0]["audit"]].count("check_recorded") == 1


def test_failure_rolls_back_business_writes_and_can_retry(workspace, monkeypatch):
    client, _ = workspace
    plan = reference(replay(client))
    real_commit = Workflow._commit

    def fail(self, *args):
        real_commit(self, *args)
        raise OSError("simulated storage failure")

    with monkeypatch.context() as failure:
        failure.setattr(Workflow, "_commit", fail)
        assert client.post("/api/plan/approve-execute", json=plan).status_code == 503
    current = client.get("/api/workspace").json()["state"]
    assert current["approval"] is None
    assert current["receipt"] is None
    assert current["audit"][-1]["event"] == "execution_failed"
    assert not any(event["event"] == "case_created" for event in current["audit"])
    assert client.post("/api/plan/approve-execute", json=plan).raise_for_status().json()["receipt"]


def test_expired_or_tampered_plan_is_blocked(workspace):
    client, store = workspace
    plan = reference(replay(client))
    wrong_hash = {**plan, "content_hash": "0" * 64}
    assert client.post("/api/plan/approve-execute", json=wrong_hash).status_code == 409
    client.post("/api/plan/approve", json=plan).raise_for_status()

    def expire(state):
        state["approval"]["expires_at"] = (datetime.now(UTC) - timedelta(seconds=1)).isoformat()

    store.change(workspace_key(client.cookies[COOKIE]), expire)
    assert client.post("/api/plan/execute", json=plan).status_code == 409


def test_workspace_isolation_and_cross_origin_approval(workspace):
    client, store = workspace
    pending = replay(client)
    plan = reference(pending)
    with TestClient(create_app(store), headers=HEADERS) as other:
        assert other.get("/api/workspace").json()["state"]["draft_id"] != pending["draft_id"]
        replay(other)
        assert other.post("/api/plan/approve-execute", json=plan).status_code == 409
    assert client.post("/api/plan/approve-execute", json=plan, headers={"Origin": "https://other.example"}).status_code == 403
    assert client.post("/api/plan/approve-execute", json=plan, headers={"X-VoxComply": ""}).status_code == 403
    assert client.get("/api/workspace").json()["state"] == pending


def test_new_check_leaves_original_durable(workspace):
    client, store = workspace
    plan = reference(replay(client))
    done = client.post("/api/plan/approve-execute", json=plan).raise_for_status().json()
    previous_key = workspace_key(client.cookies[COOKIE])
    fresh = client.post("/api/workspace/new").raise_for_status().json()
    assert fresh["receipt"] is None
    assert client.get("/api/workspace").json()["state"] == fresh
    assert store.read(previous_key) == done


def test_offline_voice_is_truthfully_unavailable(workspace):
    client, _ = workspace
    with client.websocket_connect("/ws/live", headers={"Origin": "http://testserver"}) as socket:
        event = socket.receive_json()
        assert event["type"] == "error"
        assert "Gemini Live is off" in event["message"]
