from app.db import SessionLocal
from app.tools import create_ticket, generate_report, get_attendance, get_employee_info


def test_get_employee_info_found():
    db = SessionLocal()
    result = get_employee_info(db, "Priya Sharma")
    db.close()
    assert result["found"] is True
    assert result["role"] == "Backend Engineer"
    assert "Python" in result["tech_stack"]
    assert result["current_project"] is not None


def test_get_employee_info_not_found():
    db = SessionLocal()
    result = get_employee_info(db, "Nonexistent Person")
    db.close()
    assert result["found"] is False


def test_get_attendance_this_week():
    db = SessionLocal()
    result = get_attendance(db, "Priya Sharma", period="this_week")
    db.close()
    assert result["found"] is True
    assert result["period"] == "this_week"
    assert result["total_days"] == 7
    assert 0 <= result["attendance_pct"] <= 100


def test_generate_report_includes_all_sections():
    db = SessionLocal()
    result = generate_report(db, "Karan Mehta")
    db.close()
    assert result["found"] is True
    assert len(result["projects"]) == 4
    assert "tech_stack" in result
    assert "attendance_this_month" in result


def test_create_ticket_inserts_row():
    db = SessionLocal()
    result = create_ticket(db, "Laptop issue", "Laptop won't boot", employee_name="Sneha Kapoor")
    db.close()
    assert result["status"] == "open"
    assert isinstance(result["ticket_id"], int)
