"""Feature 04 — Completion & Reimbursement tests."""
import io
from unittest.mock import patch, MagicMock
from .conftest import PRIYA, ARJUN, MANAGER, ADMIN

# ── Helpers ──────────────────────────────────────────────────────────────────

def _fake_cert_file(name="cert.png", content=b"fake certificate bytes"):
    return ("file", (name, io.BytesIO(content), "image/png"))


def _get_approved_completed_request(client, headers):
    """Find a request that is APPROVED + COMPLETED from /api/requests/me."""
    res = client.get("/api/requests/me", headers=headers)
    return next(
        (r for r in res.json() if r["status"] == "APPROVED" and r["completion_status"] == "COMPLETED"),
        None,
    )


def _submit_and_approve_complete(client, employee_headers, manager_headers, cert_name="Pytest Reimb Cert"):
    """Create a fresh request, approve it, and mark it COMPLETED. Returns request id."""
    sub = client.post("/api/requests", json={
        "cert_name": cert_name,
        "provider": "Test Provider",
        "justification": "Testing reimbursement flow end to end here",
        "exam_cost_estimate": 5000,
        "target_date": "2026-12-01",
    }, headers=employee_headers)
    assert sub.status_code == 201
    rid = sub.json()["id"]

    client.patch(f"/api/requests/{rid}/decision",
                 json={"status": "APPROVED", "decision_comment": "Good."},
                 headers=manager_headers)

    client.patch(f"/api/requests/{rid}/progress",
                 json={"completion_status": "COMPLETED", "result": "PASS", "score": 90.0,
                       "actual_completion_date": "2026-07-01"},
                 headers=employee_headers)
    return rid


# ── AC-01: Upload certificate happy path ─────────────────────────────────────

def test_upload_reimbursement_happy_path(client):
    rid = _submit_and_approve_complete(client, PRIYA, MANAGER, "Upload Happy Path Cert")
    res = client.post(f"/api/requests/{rid}/reimbursement",
                      files=[_fake_cert_file()],
                      data={"claimed_amount": "4500"},
                      headers=PRIYA)
    assert res.status_code == 201
    data = res.json()
    assert data["request_id"] == rid
    assert data["claimed_amount"] == 4500.0
    assert data["reimbursement_status"] == "PENDING_REVIEW"
    assert "/uploads/" in data["certificate_file_url"]


def test_upload_runs_ai_and_exposes_manager_recommendation(client):
    rid = _submit_and_approve_complete(client, PRIYA, MANAGER, "Automatic AI Verify Cert")
    mock_result = {
        "extracted": {"holder_name": "Priya Sharma", "cert_name": "Automatic AI Verify Cert"},
        "confidence_score": 0.95,
        "discrepancies": [],
        "recommendation": "APPROVE",
        "reason": "Certificate matches the approved request.",
    }

    with patch("app.ai.extract_and_verify", return_value=mock_result):
        uploaded = client.post(
            f"/api/requests/{rid}/reimbursement",
            files=[_fake_cert_file()],
            data={"claimed_amount": "4500"},
            headers=PRIYA,
        )

    assert uploaded.status_code == 201
    detail = client.get(f"/api/requests/{rid}/reimbursement", headers=MANAGER)
    assert detail.status_code == 200
    assert detail.json()["ai_result"]["ai_recommendation"] == "APPROVE"
    assert detail.json()["ai_result"]["confidence_score"] == 0.95


# ── AC-02 / AC-03: Wrong state ───────────────────────────────────────────────

def test_upload_on_not_completed(client):
    # Submit fresh request (PENDING, NOT_STARTED)
    sub = client.post("/api/requests", json={
        "cert_name": "Not Completed Cert",
        "provider": "Test",
        "justification": "Just testing the not-completed block here",
        "exam_cost_estimate": 1000,
        "target_date": "2026-12-01",
    }, headers=PRIYA)
    rid = sub.json()["id"]

    res = client.post(f"/api/requests/{rid}/reimbursement",
                      files=[_fake_cert_file()],
                      data={"claimed_amount": "1000"},
                      headers=PRIYA)
    assert res.status_code == 400
    assert "completed" in res.json()["detail"].lower()


def test_upload_on_pending_request(client):
    """PENDING (not APPROVED) request also fails with 400."""
    sub = client.post("/api/requests", json={
        "cert_name": "Pending Status Test Cert",
        "provider": "Test",
        "justification": "Testing the pending status block here now",
        "exam_cost_estimate": 1000,
        "target_date": "2026-12-01",
    }, headers=PRIYA)
    rid = sub.json()["id"]

    res = client.post(f"/api/requests/{rid}/reimbursement",
                      files=[_fake_cert_file()],
                      data={"claimed_amount": "1000"},
                      headers=PRIYA)
    assert res.status_code == 400


# ── AC-04: Duplicate upload → 409 ────────────────────────────────────────────

def test_upload_duplicate(client):
    rid = _submit_and_approve_complete(client, PRIYA, MANAGER, "Duplicate Upload Cert")
    # First upload
    r1 = client.post(f"/api/requests/{rid}/reimbursement",
                     files=[_fake_cert_file()],
                     data={"claimed_amount": "4000"},
                     headers=PRIYA)
    assert r1.status_code == 201
    # Second upload
    r2 = client.post(f"/api/requests/{rid}/reimbursement",
                     files=[_fake_cert_file()],
                     data={"claimed_amount": "4000"},
                     headers=PRIYA)
    assert r2.status_code == 409
    assert "already been submitted" in r2.json()["detail"]


# ── AC-05: Non-owner → 403 ───────────────────────────────────────────────────

def test_upload_by_non_owner(client):
    rid = _submit_and_approve_complete(client, PRIYA, MANAGER, "Non Owner Upload Cert")
    # Arjun tries to upload for Priya's request
    res = client.post(f"/api/requests/{rid}/reimbursement",
                      files=[_fake_cert_file()],
                      data={"claimed_amount": "4000"},
                      headers=ARJUN)
    assert res.status_code == 403
    assert "own" in res.json()["detail"].lower()


# ── AC-06: AI verify happy path (mock OpenAI) ────────────────────────────────

def test_verify_happy_path(client):
    rid = _submit_and_approve_complete(client, PRIYA, MANAGER, "AI Verify Happy Cert")
    client.post(f"/api/requests/{rid}/reimbursement",
                files=[_fake_cert_file()],
                data={"claimed_amount": "4000"},
                headers=PRIYA)

    mock_result = {
        "extracted": {"holder_name": "Priya Sharma", "cert_name": "AI Verify Happy Cert",
                      "provider": "Test Provider", "issue_date": "2026-07-01"},
        "confidence_score": 0.92,
        "discrepancies": [],
        "recommendation": "APPROVE",
        "reason": "All fields match the original request.",
    }

    with patch("app.ai.extract_and_verify", return_value=mock_result):
        res = client.post(f"/api/requests/{rid}/reimbursement/verify", headers=MANAGER)

    assert res.status_code == 200
    data = res.json()
    assert data["confidence_score"] == 0.92
    assert data["ai_recommendation"] == "APPROVE"
    assert data["ai_reason_text"] == "All fields match the original request."


# ── AC-07: Verify with no claim → 404 ────────────────────────────────────────

def test_verify_no_claim(client):
    sub = client.post("/api/requests", json={
        "cert_name": "No Claim Verify Cert",
        "provider": "Test",
        "justification": "Testing verify with no claim attached here",
        "exam_cost_estimate": 1000,
        "target_date": "2026-12-01",
    }, headers=PRIYA)
    rid = sub.json()["id"]

    res = client.post(f"/api/requests/{rid}/reimbursement/verify", headers=MANAGER)
    assert res.status_code == 404
    assert "no reimbursement" in res.json()["detail"].lower()


# ── AC-08 / AC-09: Reimbursement decision ────────────────────────────────────

def test_reimb_decision_approve(client):
    rid = _submit_and_approve_complete(client, PRIYA, MANAGER, "Reimb Decision Approve Cert")
    client.post(f"/api/requests/{rid}/reimbursement",
                files=[_fake_cert_file()], data={"claimed_amount": "3500"}, headers=PRIYA)

    res = client.patch(f"/api/requests/{rid}/reimbursement/decision",
                       json={"reimbursement_status": "REIMBURSED",
                             "review_comment": "Certificate looks good. Approved."},
                       headers=MANAGER)
    assert res.status_code == 200
    data = res.json()
    assert data["reimbursement_status"] == "REIMBURSED"
    assert data["reviewed_by"] == 2
    assert data["review_comment"] == "Certificate looks good. Approved."


def test_reimb_decision_reject(client):
    rid = _submit_and_approve_complete(client, PRIYA, MANAGER, "Reimb Decision Reject Cert")
    client.post(f"/api/requests/{rid}/reimbursement",
                files=[_fake_cert_file()], data={"claimed_amount": "3500"}, headers=PRIYA)

    res = client.patch(f"/api/requests/{rid}/reimbursement/decision",
                       json={"reimbursement_status": "REJECTED",
                             "review_comment": "Certificate does not match records."},
                       headers=MANAGER)
    assert res.status_code == 200
    assert res.json()["reimbursement_status"] == "REJECTED"


def test_reimb_decision_invalid_status(client):
    res = client.patch("/api/requests/1/reimbursement/decision",
                       json={"reimbursement_status": "PENDING", "review_comment": "ok"},
                       headers=MANAGER)
    assert res.status_code == 422


def test_reimb_decision_empty_comment(client):
    rid = _submit_and_approve_complete(client, PRIYA, MANAGER, "Reimb Empty Comment Cert")
    client.post(f"/api/requests/{rid}/reimbursement",
                files=[_fake_cert_file()], data={"claimed_amount": "3500"}, headers=PRIYA)

    res = client.patch(f"/api/requests/{rid}/reimbursement/decision",
                       json={"reimbursement_status": "REIMBURSED", "review_comment": ""},
                       headers=MANAGER)
    assert res.status_code == 422


# ── AC-10: GET reimbursement detail ──────────────────────────────────────────

def test_get_reimbursement_detail(client):
    rid = _submit_and_approve_complete(client, PRIYA, MANAGER, "Get Reimb Detail Cert")
    client.post(f"/api/requests/{rid}/reimbursement",
                files=[_fake_cert_file()], data={"claimed_amount": "5000"}, headers=PRIYA)

    res = client.get(f"/api/requests/{rid}/reimbursement", headers=MANAGER)
    assert res.status_code == 200
    data = res.json()
    assert data["claimed_amount"] == 5000.0
    assert data["reimbursement_status"] == "PENDING_REVIEW"
    assert "ai_result" in data


def test_get_reimbursement_employee_own(client):
    rid = _submit_and_approve_complete(client, PRIYA, MANAGER, "Get Reimb Own Cert")
    client.post(f"/api/requests/{rid}/reimbursement",
                files=[_fake_cert_file()], data={"claimed_amount": "5000"}, headers=PRIYA)

    res = client.get(f"/api/requests/{rid}/reimbursement", headers=PRIYA)
    assert res.status_code == 200


def test_get_reimbursement_other_employee_forbidden(client):
    rid = _submit_and_approve_complete(client, PRIYA, MANAGER, "Forbidden Reimb Cert")
    client.post(f"/api/requests/{rid}/reimbursement",
                files=[_fake_cert_file()], data={"claimed_amount": "5000"}, headers=PRIYA)

    res = client.get(f"/api/requests/{rid}/reimbursement", headers=ARJUN)
    assert res.status_code == 403


def test_get_reimbursement_not_found(client):
    sub = client.post("/api/requests", json={
        "cert_name": "No Reimb Claim Cert",
        "provider": "Test",
        "justification": "Testing get reimbursement not found scenario",
        "exam_cost_estimate": 1000,
        "target_date": "2026-12-01",
    }, headers=PRIYA)
    rid = sub.json()["id"]
    res = client.get(f"/api/requests/{rid}/reimbursement", headers=PRIYA)
    assert res.status_code == 404


# ── AC-13: AI failure fallback → still 200 ───────────────────────────────────

def test_ai_fallback_on_error(client):
    rid = _submit_and_approve_complete(client, PRIYA, MANAGER, "AI Fallback Cert")
    client.post(f"/api/requests/{rid}/reimbursement",
                files=[_fake_cert_file()], data={"claimed_amount": "4000"}, headers=PRIYA)

    # Patch the OpenAI client factory inside ai.py so the internal try/except fires the fallback
    with patch("app.ai._get_client", side_effect=Exception("OpenAI down")):
        res = client.post(f"/api/requests/{rid}/reimbursement/verify", headers=MANAGER)

    # Should still return 200 with fallback result
    assert res.status_code == 200
    assert res.json()["confidence_score"] == 0.0
    assert res.json()["ai_recommendation"] == "REVIEW"
