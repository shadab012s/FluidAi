from typing import Literal

from pydantic import BaseModel, Field, field_validator


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=500)
    session_id: str | None = None

    @field_validator("question")
    @classmethod
    def not_blank(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("question must not be blank")
        return stripped


class AskResponse(BaseModel):
    answer: str
    action_taken: Literal[
        "get_employee_info",
        "get_attendance",
        "generate_report",
        "create_ticket",
        "none",
    ]
    data: dict | None = None
    session_id: str
