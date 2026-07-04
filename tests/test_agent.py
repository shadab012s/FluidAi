from app.db import SessionLocal
from app.agent import run_agent


def test_run_agent_answers_normal_query_with_tool_call():
    db = SessionLocal()
    result = run_agent(db, "What is Priya Sharma's tech stack and what project is she working on?", "test-session-1")
    db.close()

    assert result["action_taken"] == "get_employee_info"
    assert result["data"]["found"] is True
    assert len(result["answer"]) > 0


def test_run_agent_handles_unknown_employee_gracefully():
    db = SessionLocal()
    result = run_agent(db, "What's the attendance of the person from marketing named Zzyzx?", "test-session-2")
    db.close()

    # Should not crash; should produce some answer even if the tool reports not found.
    assert isinstance(result["answer"], str)
    assert len(result["answer"]) > 0
