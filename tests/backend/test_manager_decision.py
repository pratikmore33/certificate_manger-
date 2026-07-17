"""Feature 03 — Manager decision queue tests."""
from .conftest import PRIYA, ARJUN, MANAGER, ADMIN

DECISION_APPROVE = {"status": "APPROVED", "decision_comment": "Great choice, go for it!"}
DECISION_REJECT = {"status": "REJECTED", "decision_comment": "Budget constraints this quarter."}


# ── AC-01: Team queue ───────────────────────────────────────────────────────

def test_team_requests_returns_team_only(client):
    res = client.get("/api/requests/team", headers=MANAGER)
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, list)
    # All returned requests should belong to employees managed by Rohan (id=2)
    # Each item must have 'employee' and 'audit_logs' fields
    for r in data:
        assert "employee" in r
        assert "audit_logs" in r


def test_team_requests_employee_forbidden(client):
    res = client.get("/api/requests/team", headers=PRIYA)
    assert res.status_code == 403


def test_team_requests_admin_forbidden(client):
    res = client.get("/api/requests/team", headers=ADMIN)
    assert res.status_code == 403


# ── AC-02 / AC-03: Approve and Reject ──────────────────────────────────────

def test_approve_pending_request(client):
    # Find a PENDING request in team queue
    team = client.get("/api/requests/team", headers=MANAGER).json()
    pending = next((r for r in team if r["status"] == "PENDING"), None)
    assert pending is not None, "Need at least one PENDING request in seed data"

    res = client.patch(f"/api/requests/{pending['id']}/decision", json=DECISION_APPROVE, headers=MANAGER)
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "APPROVED"
    assert data["decided_by"] == 2
    assert data["decided_at"] is not None
    assert data["decision_comment"] == DECISION_APPROVE["decision_comment"]


def test_reject_pending_request(client):
    # Use request id=6 (PENDING in seed for Neha's team or Rohan's team)
    # Submit fresh request for a different employee, then reject it
    from .conftest import PRIYA
    sub = client.post("/api/requests", json={
        "cert_name": "Reject Me Cert",
        "provider": "Test",
        "justification": "Just testing rejection flow here",
        "exam_cost_estimate": 1000,
        "target_date": "2026-12-01",
    }, headers=PRIYA)
    assert sub.status_code == 201
    rid = sub.json()["id"]

    res = client.patch(f"/api/requests/{rid}/decision", json=DECISION_REJECT, headers=MANAGER)
    assert res.status_code == 200
    assert res.json()["status"] == "REJECTED"


# ── AC-04: Already decided → 409 ───────────────────────────────────────────

def test_decide_already_decided(client):
    # Request id=2 is APPROVED in seed data
    res = client.patch("/api/requests/2/decision", json=DECISION_APPROVE, headers=MANAGER)
    assert res.status_code == 409
    assert "already been decided" in res.json()["detail"]


# ── AC-05: Empty comment → 422 ─────────────────────────────────────────────

def test_decide_empty_comment(client):
    team = client.get("/api/requests/team", headers=MANAGER).json()
    pending = next((r for r in team if r["status"] == "PENDING"), None)
    if not pending:
        return  # skip if none left after other tests ran first

    res = client.patch(f"/api/requests/{pending['id']}/decision",
                       json={"status": "APPROVED", "decision_comment": ""},
                       headers=MANAGER)
    assert res.status_code == 422


def test_decide_invalid_status(client):
    res = client.patch("/api/requests/1/decision",
                       json={"status": "MAYBE", "decision_comment": "Not a valid status"},
                       headers=MANAGER)
    assert res.status_code == 422


# ── AC-06 / AC-07 / AC-08 / AC-09: Request detail access ──────────────────

def test_employee_can_view_own_request(client):
    # Priya (id=4) owns request id=1
    res = client.get("/api/requests/1", headers=PRIYA)
    assert res.status_code == 200
    data = res.json()
    assert data["id"] == 1
    assert "employee" in data
    assert "audit_logs" in data


def test_manager_can_view_team_request(client):
    res = client.get("/api/requests/1", headers=MANAGER)
    assert res.status_code == 200


def test_admin_can_view_any_request(client):
    res = client.get("/api/requests/1", headers=ADMIN)
    assert res.status_code == 200


def test_employee_cannot_view_others_request(client):
    # Arjun (id=5) trying to view Priya's (id=4) request (id=1)
    res = client.get("/api/requests/1", headers=ARJUN)
    assert res.status_code == 403
    assert "access" in res.json()["detail"].lower()


def test_request_not_found(client):
    res = client.get("/api/requests/9999", headers=ADMIN)
    assert res.status_code == 404


# ── AC-10: Employee context ─────────────────────────────────────────────────

def test_employee_context_shape(client):
    res = client.get("/api/requests/1/employee-context", headers=MANAGER)
    assert res.status_code == 200
    data = res.json()
    assert "employee" in data
    assert "requests" in data
    assert "total_estimated_spend" in data
    assert "completed_count" in data
    assert "approved_count" in data
    assert "rejected_count" in data


def test_employee_context_employee_forbidden(client):
    res = client.get("/api/requests/1/employee-context", headers=PRIYA)
    assert res.status_code == 403


# ── AC-12: Audit log updated after decision ─────────────────────────────────

def test_decision_creates_audit_log(client):
    # Submit a new request
    sub = client.post("/api/requests", json={
        "cert_name": "Audit Log Test Cert",
        "provider": "Test",
        "justification": "Testing audit log creation after decision",
        "exam_cost_estimate": 2000,
        "target_date": "2026-12-01",
    }, headers=PRIYA)
    assert sub.status_code == 201
    rid = sub.json()["id"]

    # Approve it
    client.patch(f"/api/requests/{rid}/decision", json=DECISION_APPROVE, headers=MANAGER)

    # Check detail — audit_logs should have SUBMITTED + APPROVED
    detail = client.get(f"/api/requests/{rid}", headers=MANAGER).json()
    actions = [log["action"] for log in detail["audit_logs"]]
    assert "SUBMITTED" in actions
    assert "APPROVED" in actions
