from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_normal_business_query_employee_lookup():
    """Required test input #1: normal business query."""
    response = client.post(
        "/ask",
        json={"question": "What is Priya Sharma's tech stack and what project is she currently working on?"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["action_taken"] == "get_employee_info"
    assert len(body["answer"]) > 0
    assert body["session_id"]


def test_challenging_query_unknown_employee_does_not_crash():
    """Required test input #2: challenging query (ambiguous/unknown employee)."""
    response = client.post(
        "/ask",
        json={"question": "What's this week's attendance for the guy from marketing named Zzyzx?"},
    )
    assert response.status_code == 200
    body = response.json()
    assert len(body["answer"]) > 0


def test_blank_question_rejected_with_422():
    response = client.post("/ask", json={"question": "   "})
    assert response.status_code == 422


def test_create_ticket_action():
    response = client.post(
        "/ask",
        json={"question": "Create a ticket titled 'Laptop issue' for Sneha Kapoor: her laptop won't boot."},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["action_taken"] == "create_ticket"
    assert body["data"]["ticket_id"] is not None


def test_generate_report_action():
    response = client.post(
        "/ask",
        json={"question": "Generate a full report for Karan Mehta including his projects and attendance."},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["action_taken"] == "generate_report"
    assert len(body["data"]["projects"]) == 4


def test_conversation_memory_across_turns():
    session_id = "memory-test-session"
    first = client.post(
        "/ask",
        json={"question": "Tell me about Ananya Iyer.", "session_id": session_id},
    )
    assert first.status_code == 200

    second = client.post(
        "/ask",
        json={"question": "What is her attendance this week?", "session_id": session_id},
    )
    assert second.status_code == 200
    assert len(second.json()["answer"]) > 0
