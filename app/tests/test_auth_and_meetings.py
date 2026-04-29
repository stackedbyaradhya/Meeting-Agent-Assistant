from datetime import datetime, timedelta


def _register_and_login(client, email: str, role: str = "manager"):
    register_payload = {
        "email": email,
        "full_name": "Test User",
        "password": "securepass123",
        "role": role,
    }
    register_response = client.post("/auth/register", json=register_payload)
    assert register_response.status_code == 201

    login_response = client.post("/auth/login", json={"email": email, "password": "securepass123"})
    assert login_response.status_code == 200
    return login_response.json()["access_token"]


def test_auth_me_flow(client):
    token = _register_and_login(client, "manager@example.com")
    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["email"] == "manager@example.com"


def test_schedule_and_summary_flow(client):
    token = _register_and_login(client, "owner@example.com")
    schedule_payload = {
        "title": "Product Sync",
        "request_text": "Schedule product sync tomorrow at 4 PM",
        "scheduled_at": (datetime.utcnow() + timedelta(days=1)).isoformat(),
        "duration_minutes": 30,
        "timezone": "UTC",
        "participants": ["member@example.com"],
    }
    schedule_response = client.post(
        "/meetings/schedule",
        json=schedule_payload,
        headers={"Authorization": f"Bearer {token}"},
    )
    assert schedule_response.status_code == 201
    meeting_id = schedule_response.json()["id"]

    summarize_response = client.post(
        f"/meetings/{meeting_id}/summarize",
        data={"transcript_text": "This is a sufficiently long transcript with decisions and follow-up details."},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert summarize_response.status_code == 200
    assert "summary" in summarize_response.json()


def test_participant_can_view_but_not_manage_meeting(client):
    owner_token = _register_and_login(client, "owner2@example.com", role="manager")
    member_token = _register_and_login(client, "member2@example.com", role="member")

    schedule_payload = {
        "title": "Roadmap Review",
        "request_text": "Set up roadmap review",
        "scheduled_at": (datetime.utcnow() + timedelta(days=1)).isoformat(),
        "duration_minutes": 45,
        "timezone": "UTC",
        "participants": ["member2@example.com"],
    }
    meeting = client.post(
        "/meetings/schedule",
        json=schedule_payload,
        headers={"Authorization": f"Bearer {owner_token}"},
    ).json()
    meeting_id = meeting["id"]

    get_response = client.get(f"/meetings/{meeting_id}", headers={"Authorization": f"Bearer {member_token}"})
    assert get_response.status_code == 200

    cancel_response = client.patch(f"/meetings/{meeting_id}/cancel", headers={"Authorization": f"Bearer {member_token}"})
    assert cancel_response.status_code == 403
