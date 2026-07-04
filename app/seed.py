import random
from datetime import date, timedelta

from app.db import Base, SessionLocal, engine
from app.models import Attendance, Employee, EmployeeProject, Project

EMPLOYEES = [
    dict(
        name="Priya Sharma",
        role="Backend Engineer",
        email="priya.sharma@company.com",
        department="Engineering",
        tech_stack=["Python", "FastAPI", "PostgreSQL", "Docker"],
    ),
    dict(
        name="Rahul Verma",
        role="Frontend Engineer",
        email="rahul.verma@company.com",
        department="Engineering",
        tech_stack=["React", "TypeScript", "Tailwind", "Next.js"],
    ),
    dict(
        name="Ananya Iyer",
        role="Data Scientist",
        email="ananya.iyer@company.com",
        department="Data",
        tech_stack=["Python", "Pandas", "Scikit-learn", "SQL"],
    ),
    dict(
        name="Karan Mehta",
        role="DevOps Engineer",
        email="karan.mehta@company.com",
        department="Infrastructure",
        tech_stack=["AWS", "Terraform", "Kubernetes", "Docker"],
    ),
    dict(
        name="Sneha Kapoor",
        role="QA Engineer",
        email="sneha.kapoor@company.com",
        department="Quality",
        tech_stack=["Selenium", "Python", "Postman", "JIRA"],
    ),
]

PROJECTS = [
    dict(name="Atlas", description="Internal HR platform revamp", status="active"),
    dict(name="Nimbus", description="Cloud cost optimization initiative", status="completed"),
    dict(name="Orion", description="Customer analytics dashboard", status="completed"),
    dict(name="Falcon", description="Mobile app rewrite", status="completed"),
    dict(name="Zephyr", description="Real-time notification service", status="active"),
    dict(name="Comet", description="Automated QA pipeline", status="active"),
]

# Each employee: 1 current project (no end_date) + 3 past projects.
# Indexes into PROJECTS, picked so every employee gets exactly 4 distinct projects.
EMPLOYEE_PROJECT_PLAN = [
    {"current": 0, "past": [1, 2, 3]},  # Priya
    {"current": 4, "past": [0, 2, 5]},  # Rahul
    {"current": 2, "past": [1, 3, 4]},  # Ananya
    {"current": 5, "past": [0, 1, 4]},  # Karan
    {"current": 0, "past": [2, 3, 5]},  # Sneha
]

ATTENDANCE_WEIGHTS = {"present": 0.80, "late": 0.12, "absent": 0.08}


def seed() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(Employee).count() > 0:
            print("Seed data already present, skipping.")
            return

        random.seed(42)

        project_rows = [Project(**p) for p in PROJECTS]
        db.add_all(project_rows)
        db.flush()  # assign ids

        today = date.today()

        for emp_data, plan in zip(EMPLOYEES, EMPLOYEE_PROJECT_PLAN):
            employee = Employee(**emp_data)
            db.add(employee)
            db.flush()  # assign id

            current_project = project_rows[plan["current"]]
            db.add(
                EmployeeProject(
                    employee_id=employee.id,
                    project_id=current_project.id,
                    role_on_project=emp_data["role"],
                    start_date=today - timedelta(days=90),
                    end_date=None,
                )
            )

            for offset, idx in enumerate(plan["past"], start=1):
                past_project = project_rows[idx]
                db.add(
                    EmployeeProject(
                        employee_id=employee.id,
                        project_id=past_project.id,
                        role_on_project=emp_data["role"],
                        start_date=today - timedelta(days=90 * (offset + 1)),
                        end_date=today - timedelta(days=90 * offset),
                    )
                )

            statuses = list(ATTENDANCE_WEIGHTS.keys())
            weights = list(ATTENDANCE_WEIGHTS.values())
            for day_offset in range(30):
                db.add(
                    Attendance(
                        employee_id=employee.id,
                        date=today - timedelta(days=day_offset),
                        status=random.choices(statuses, weights=weights, k=1)[0],
                    )
                )

        db.commit()
        print(f"Seeded {len(EMPLOYEES)} employees, {len(PROJECTS)} projects.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
