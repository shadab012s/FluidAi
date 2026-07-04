from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.models import Attendance, Employee, EmployeeProject, Project, Ticket


def _find_employee(db: Session, name: str) -> Employee | None:
    return (
        db.query(Employee)
        .filter(Employee.name.ilike(f"%{name.strip()}%"))
        .first()
    )


def get_employee_info(db: Session, name: str) -> dict:
    employee = _find_employee(db, name)
    if employee is None:
        return {"found": False, "message": f"No employee found matching '{name}'."}

    current_link = (
        db.query(EmployeeProject)
        .filter(EmployeeProject.employee_id == employee.id, EmployeeProject.end_date.is_(None))
        .first()
    )
    current_project = None
    if current_link is not None:
        project = db.query(Project).filter(Project.id == current_link.project_id).first()
        current_project = project.name if project else None

    return {
        "found": True,
        "name": employee.name,
        "role": employee.role,
        "department": employee.department,
        "tech_stack": employee.tech_stack,
        "current_project": current_project,
    }


def _attendance_range(period: str) -> tuple[date, int]:
    today = date.today()
    days = 7 if period == "this_week" else 30
    return today - timedelta(days=days - 1), days


def get_attendance(db: Session, name: str, period: str = "this_week") -> dict:
    if period not in ("this_week", "this_month"):
        period = "this_week"

    employee = _find_employee(db, name)
    if employee is None:
        return {"found": False, "message": f"No employee found matching '{name}'."}

    start_date, total_days = _attendance_range(period)
    records = (
        db.query(Attendance)
        .filter(Attendance.employee_id == employee.id, Attendance.date >= start_date)
        .all()
    )

    present = sum(1 for r in records if r.status == "present")
    absent = sum(1 for r in records if r.status == "absent")
    late = sum(1 for r in records if r.status == "late")
    pct = round((present / total_days) * 100, 1) if total_days else 0.0

    return {
        "found": True,
        "name": employee.name,
        "period": period,
        "total_days": total_days,
        "present_days": present,
        "absent_days": absent,
        "late_days": late,
        "attendance_pct": pct,
    }


def generate_report(db: Session, name: str) -> dict:
    employee = _find_employee(db, name)
    if employee is None:
        return {"found": False, "message": f"No employee found matching '{name}'."}

    links = (
        db.query(EmployeeProject)
        .filter(EmployeeProject.employee_id == employee.id)
        .all()
    )
    projects = []
    for link in links:
        project = db.query(Project).filter(Project.id == link.project_id).first()
        projects.append(
            {
                "name": project.name if project else "Unknown",
                "role_on_project": link.role_on_project,
                "current": link.end_date is None,
                "start_date": link.start_date.isoformat(),
                "end_date": link.end_date.isoformat() if link.end_date else None,
            }
        )

    attendance = get_attendance(db, name, period="this_month")

    return {
        "found": True,
        "name": employee.name,
        "role": employee.role,
        "department": employee.department,
        "tech_stack": employee.tech_stack,
        "projects": projects,
        "attendance_this_month": {
            "attendance_pct": attendance["attendance_pct"],
            "present_days": attendance["present_days"],
            "absent_days": attendance["absent_days"],
            "late_days": attendance["late_days"],
        },
    }


def create_ticket(
    db: Session, title: str, description: str, employee_name: str | None = None
) -> dict:
    employee_id = None
    resolved_name = None
    if employee_name:
        employee = _find_employee(db, employee_name)
        if employee is not None:
            employee_id = employee.id
            resolved_name = employee.name

    ticket = Ticket(
        employee_id=employee_id,
        title=title,
        description=description,
        status="open",
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)

    return {
        "ticket_id": ticket.id,
        "status": ticket.status,
        "title": ticket.title,
        "employee_name": resolved_name,
    }


TOOL_FUNCTIONS = {
    "get_employee_info": get_employee_info,
    "get_attendance": get_attendance,
    "generate_report": generate_report,
    "create_ticket": create_ticket,
}

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "get_employee_info",
            "description": "Look up an employee's role, department, tech stack, and current project by name.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Employee full or partial name"},
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_attendance",
            "description": "Get an employee's attendance (present/absent/late counts and percentage) for this week or this month.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Employee full or partial name"},
                    "period": {
                        "type": "string",
                        "enum": ["this_week", "this_month"],
                        "description": "Time period to report attendance for. Defaults to this_week.",
                    },
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "generate_report",
            "description": "Generate a full report for an employee: profile, tech stack, all past and current projects, and this month's attendance.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Employee full or partial name"},
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_ticket",
            "description": "Create a support/HR ticket (e.g. IT issue, HR request) optionally linked to an employee.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Short ticket title"},
                    "description": {"type": "string", "description": "Detailed description of the issue or request"},
                    "employee_name": {
                        "type": "string",
                        "description": "Name of the employee this ticket is for, if any",
                    },
                },
                "required": ["title", "description"],
            },
        },
    },
]
