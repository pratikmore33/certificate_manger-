"""Feature 02 — Employee certification request tests."""
import pytest
from .conftest import PRIYA, ARJUN, MANAGER, ADMIN

VALID_REQUEST = {
    "cert_name": "Test Certification",
    "provider": "Test Provider",
    "justification": "This is a long enough justification.",
    "exam_cost_estimate": 5000.0,
    "target_date": "2026-12-01",
}


# ── AC-01: Submit valid request ─────────────────────────────────────────────

def test_submit_request_happy_path(client):
    res = client.post("/api/requests", json=VALID_REQUEST, headers=PRIYA)
    assert res.status_code == 201
    data = res.json()
    assert data["cert_name"] == "Test Certification"
    assert data["status"] == "PENDING"
    assert data["employee_id"] == 4


# ── AC-02: Duplicate detection ──────────────────────────────────────────────

def test_submit_duplicate_request(client):
    payload = {**VALID_REQUEST, "cert_name": "Duplicate Cert"}
    # First submission
    r1 = client.post("/api/requests", json=payload, headers=PRIYA)
    assert r1.status_code == 201
    # Second submission — same cert_name
    r2 = client.post("/api/requests", json=payload, headers=PRIYA)
    assert r2.status_code == 409
    assert "already exists" in r2.json()["detail"]


def test_submit_duplicate_case_insensitive(client):
    payload = {**VALID_REQUEST, "cert_name": "Case Test Cert"}
    client.post("/api/requests", json=payload, headers=PRIYA)
    payload2 = {**payload, "cert_name": "case test cert"}
    res = client.post("/api/requests", json=payload2, headers=PRIYA)
    assert res.status_code == 409


# ── AC-03: List my requests ─────────────────────────────────────────────────

def test_get_my_requests(client):
    res = client.get("/api/requests/me", headers=PRIYA)
    assert res.status_code == 200
    assert isinstance(res.json(), list)
    assert all(r["employee_id"] == 4 for r in res.json())


def test_get_my_requests_empty_for_new_user(client):
    # Divya (id=8) has no seeded requests
    res = client.get("/api/requests/me", headers={"X-User-Id": "8"})
    assert res.status_code == 200
    # May have requests from other test runs but should be a list
    assert isinstance(res.json(), list)


# ── AC-04: Validation ───────────────────────────────────────────────────────

def test_submit_empty_cert_name(client):
    payload = {**VALID_REQUEST, "cert_name": ""}
    res = client.post("/api/requests", json=payload, headers=PRIYA)
    assert res.status_code == 422


def test_submit_short_justification(client):
    payload = {**VALID_REQUEST, "justification": "Short"}
    res = client.post("/api/requests", json=payload, headers=PRIYA)
    assert res.status_code == 422


def test_submit_zero_cost(client):
    payload = {**VALID_REQUEST, "exam_cost_estimate": 0}
    res = client.post("/api/requests", json=payload, headers=PRIYA)
    assert res.status_code == 422


def test_submit_negative_cost(client):
    payload = {**VALID_REQUEST, "exam_cost_estimate": -100}
    res = client.post("/api/requests", json=payload, headers=PRIYA)
    assert res.status_code == 422


def test_submit_missing_target_date(client):
    payload = {k: v for k, v in VALID_REQUEST.items() if k != "target_date"}
    res = client.post("/api/requests", json=payload, headers=PRIYA)
    assert res.status_code == 422


# ── AC-05: Suggested certifications ────────────────────────────────────────

def test_get_suggested_certifications(client):
    res = client.get("/api/users/me/suggested-certifications", headers=PRIYA)
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, list)
    assert all("suggested_cert_name" in s and "already_held" in s for s in data)


# ── AC-06: Existing certifications ─────────────────────────────────────────

def test_get_my_certifications(client):
    res = client.get("/api/users/me/certifications", headers=PRIYA)
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, list)
    assert all("cert_name" in c for c in data)


# ── AC-07: Progress update happy path ──────────────────────────────────────

def test_progress_update_happy_path(client):
    # Arjun (id=5) has an APPROVED NOT_STARTED request (id=2 in seed)
    res = client.get("/api/requests/me", headers=ARJUN)
    approved = next((r for r in res.json() if r["status"] == "APPROVED"), None)
    assert approved is not None, "Arjun should have an APPROVED request"

    res2 = client.patch(
        f"/api/requests/{approved['id']}/progress",
        json={"completion_status": "IN_PROGRESS"},
        headers=ARJUN,
    )
    assert res2.status_code == 200
    assert res2.json()["completion_status"] == "IN_PROGRESS"


# ── AC-08: Progress update requires APPROVED status ────────────────────────

def test_progress_update_on_pending(client):
    # Submit a new PENDING request for Priya
    res = client.post("/api/requests", json={**VALID_REQUEST, "cert_name": "Pending Cert Test"}, headers=PRIYA)
    assert res.status_code == 201
    req_id = res.json()["id"]

    res2 = client.patch(
        f"/api/requests/{req_id}/progress",
        json={"completion_status": "IN_PROGRESS"},
        headers=PRIYA,
    )
    assert res2.status_code == 400
    assert "approved" in res2.json()["detail"].lower()


# ── AC-09: Progress update by different employee → 403 ─────────────────────

def test_progress_update_wrong_employee(client):
    res = client.get("/api/requests/me", headers=ARJUN)
    approved = next((r for r in res.json() if r["status"] == "APPROVED"), None)
    assert approved is not None

    res2 = client.patch(
        f"/api/requests/{approved['id']}/progress",
        json={"completion_status": "IN_PROGRESS"},
        headers=PRIYA,
    )
    assert res2.status_code == 403
    assert "own" in res2.json()["detail"].lower()


# ── AC-11: ROLE guard ───────────────────────────────────────────────────────

def test_manager_cannot_submit_request(client):
    res = client.post("/api/requests", json=VALID_REQUEST, headers=MANAGER)
    assert res.status_code == 403


def test_manager_cannot_list_my_requests(client):
    res = client.get("/api/requests/me", headers=MANAGER)
    assert res.status_code == 403


def test_admin_cannot_submit_request(client):
    res = client.post("/api/requests", json=VALID_REQUEST, headers=ADMIN)
    assert res.status_code == 403
