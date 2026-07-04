import pytest
from pydantic import ValidationError

from app.schemas import AskRequest


def test_ask_request_strips_and_accepts_valid_question():
    req = AskRequest(question="  What is Priya's role?  ")
    assert req.question == "What is Priya's role?"
    assert req.session_id is None


def test_ask_request_rejects_blank_question():
    with pytest.raises(ValidationError):
        AskRequest(question="   ")


def test_ask_request_rejects_too_long_question():
    with pytest.raises(ValidationError):
        AskRequest(question="a" * 501)
