"""Feature 05 — Admin Analytics tests."""
from .conftest import ADMIN, MANAGER, PRIYA, ARJUN

# ── AC-01: GET /api/admin/requests ───────────────────────────────────────────

def test_admin_get_all_requests_ok(client):
    res = client.get("/api/admin/requests", headers=ADMIN)
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, list)
    assert len(data) > 0
    # Each item has the full detail shape
    first = data[0]
    assert "cert_name" in first
    assert "employee" in first
    assert "audit_logs" in first


def test_admin_requests_forbidden_employee(client):
    res = client.get("/api/admin/requests", headers=PRIYA)
    assert res.status_code == 403


def test_admin_requests_forbidden_manager(client):
    res = client.get("/api/admin/requests", headers=MANAGER)
    assert res.status_code == 403


def test_admin_requests_no_auth(client):
    res = client.get("/api/admin/requests")
    assert res.status_code == 401


# ── AC-02: GET /api/admin/analytics/summary ──────────────────────────────────

def test_summary_ok(client):
    res = client.get("/api/admin/analytics/summary", headers=ADMIN)
    assert res.status_code == 200
    d = res.json()
    for field in ("total_requests", "pending", "approved", "rejected",
                  "completed", "reimbursed", "approval_rate",
                  "total_estimated_spend", "total_reimbursed", "wasted_spend"):
        assert field in d, f"missing field: {field}"


def test_summary_counts_consistent(client):
    res = client.get("/api/admin/analytics/summary", headers=ADMIN)
    d = res.json()
    assert d["pending"] + d["approved"] + d["rejected"] == d["total_requests"]


def test_summary_approval_rate_range(client):
    res = client.get("/api/admin/analytics/summary", headers=ADMIN)
    d = res.json()
    assert 0.0 <= d["approval_rate"] <= 1.0


def test_summary_forbidden_employee(client):
    res = client.get("/api/admin/analytics/summary", headers=PRIYA)
    assert res.status_code == 403


# ── AC-03: GET /api/admin/analytics/skills ───────────────────────────────────

def test_skills_ok(client):
    res = client.get("/api/admin/analytics/skills", headers=ADMIN)
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, list)
    for row in data:
        assert "skill_tag" in row
        assert "request_count" in row
        assert "approved_count" in row
        assert "completed_count" in row


def test_skills_sorted_desc(client):
    res = client.get("/api/admin/analytics/skills", headers=ADMIN)
    data = res.json()
    if len(data) > 1:
        for i in range(len(data) - 1):
            assert data[i]["request_count"] >= data[i + 1]["request_count"]


def test_skills_no_null_tags(client):
    res = client.get("/api/admin/analytics/skills", headers=ADMIN)
    for row in res.json():
        assert row["skill_tag"] is not None
        assert row["skill_tag"] != ""


def test_skills_forbidden_manager(client):
    res = client.get("/api/admin/analytics/skills", headers=MANAGER)
    assert res.status_code == 403


# ── AC-04: GET /api/admin/analytics/teams ────────────────────────────────────

def test_teams_ok(client):
    res = client.get("/api/admin/analytics/teams", headers=ADMIN)
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, list)
    assert len(data) > 0
    for row in data:
        for field in ("job_role", "employee_count", "total_requests",
                      "pending", "approved", "rejected", "completed",
                      "total_estimated_spend", "total_reimbursed"):
            assert field in row, f"missing field: {field}"


def test_teams_request_count_consistent(client):
    res = client.get("/api/admin/analytics/teams", headers=ADMIN)
    for row in res.json():
        assert row["pending"] + row["approved"] + row["rejected"] == row["total_requests"]


def test_teams_employee_count_positive(client):
    res = client.get("/api/admin/analytics/teams", headers=ADMIN)
    for row in res.json():
        assert row["employee_count"] >= 1


def test_teams_sorted_desc(client):
    res = client.get("/api/admin/analytics/teams", headers=ADMIN)
    data = res.json()
    if len(data) > 1:
        for i in range(len(data) - 1):
            assert data[i]["total_requests"] >= data[i + 1]["total_requests"]


def test_teams_forbidden_employee(client):
    res = client.get("/api/admin/analytics/teams", headers=ARJUN)
    assert res.status_code == 403
