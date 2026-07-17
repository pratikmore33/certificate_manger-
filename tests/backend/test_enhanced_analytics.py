"""Feature 06 — Enhanced Analytics endpoint tests."""
from datetime import datetime

from .conftest import ADMIN, MANAGER, PRIYA


USER_ROI_FIELDS = {
    "user_id", "name", "email", "job_role", "department", "total_requests",
    "approved_count", "rejected_count", "completed_count", "total_invested",
    "total_reimbursed", "completion_rate", "roi_score",
}


def test_user_roi_ok(client):
    response = client.get("/api/admin/analytics/users", headers=ADMIN)
    assert response.status_code == 200
    rows = response.json()
    assert isinstance(rows, list)
    assert rows
    assert USER_ROI_FIELDS <= rows[0].keys()


def test_user_roi_forbidden_employee(client):
    response = client.get("/api/admin/analytics/users", headers=PRIYA)
    assert response.status_code == 403


def test_user_roi_sorted_by_invested_desc(client):
    rows = client.get("/api/admin/analytics/users", headers=ADMIN).json()
    assert all(
        rows[index]["total_invested"] >= rows[index + 1]["total_invested"]
        for index in range(len(rows) - 1)
    )


def test_user_roi_completion_rate_in_range(client):
    rows = client.get("/api/admin/analytics/users", headers=ADMIN).json()
    assert all(0.0 <= row["completion_rate"] <= 1.0 for row in rows)


def test_trends_ok(client):
    response = client.get("/api/admin/analytics/trends", headers=ADMIN)
    assert response.status_code == 200
    assert len(response.json()) == 12


def test_trends_oldest_first(client):
    rows = client.get("/api/admin/analytics/trends", headers=ADMIN).json()
    assert rows[0]["month"] < rows[-1]["month"]


def test_trends_no_gaps(client):
    rows = client.get("/api/admin/analytics/trends", headers=ADMIN).json()
    parsed = [datetime.strptime(row["month"], "%Y-%m") for row in rows]
    for previous, current in zip(parsed, parsed[1:]):
        expected_year = previous.year + (1 if previous.month == 12 else 0)
        expected_month = 1 if previous.month == 12 else previous.month + 1
        assert (current.year, current.month) == (expected_year, expected_month)


def test_teams_has_new_fields(client):
    rows = client.get("/api/admin/analytics/teams", headers=ADMIN).json()
    assert rows
    assert all({"wasted_spend", "approval_rate", "completion_rate"} <= row.keys() for row in rows)


def test_teams_approval_rate_range(client):
    rows = client.get("/api/admin/analytics/teams", headers=ADMIN).json()
    assert all(0.0 <= row["approval_rate"] <= 1.0 for row in rows)


def test_manager_analytics_ok(client):
    response = client.get("/api/manager/analytics", headers=MANAGER)
    assert response.status_code == 200
    data = response.json()
    expected = {
        "team_size", "total_requests", "pending", "approved", "rejected",
        "completed", "total_invested", "total_reimbursed", "wasted_spend",
        "approval_rate", "completion_rate", "members",
    }
    assert expected <= data.keys()
    assert isinstance(data["members"], list)


def test_manager_analytics_forbidden_employee(client):
    response = client.get("/api/manager/analytics", headers=PRIYA)
    assert response.status_code == 403


def test_manager_analytics_forbidden_admin(client):
    response = client.get("/api/manager/analytics", headers=ADMIN)
    assert response.status_code == 403


def test_user_personal_analytics_ok(client):
    response = client.get("/api/users/me/analytics", headers=PRIYA)
    assert response.status_code == 200
    assert set(response.json()) == {
        "total_requests", "pending", "approved", "rejected", "completed",
        "total_invested", "total_reimbursed", "completion_rate", "roi_score",
    }


def test_user_personal_analytics_no_auth(client):
    response = client.get("/api/users/me/analytics")
    assert response.status_code == 401
