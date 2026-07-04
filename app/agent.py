import json
import time

from openai import OpenAI
from sqlalchemy.orm import Session

from app.config import settings
from app.memory import append_turn, get_history
from app.tools import TOOL_FUNCTIONS, TOOL_SCHEMAS

client = OpenAI(api_key=settings.groqkey, base_url="https://api.groq.com/openai/v1")

MODEL = "llama-3.3-70b-versatile"
RETRY_ATTEMPTS = 3
RETRY_DELAY_SECONDS = 1.5


def _call_groq(**kwargs):
    last_exc: Exception | None = None
    for attempt in range(RETRY_ATTEMPTS):
        try:
            return client.chat.completions.create(**kwargs)
        except Exception as exc:
            last_exc = exc
            if attempt < RETRY_ATTEMPTS - 1:
                time.sleep(RETRY_DELAY_SECONDS)
    raise last_exc

SYSTEM_PROMPT = (
    "You are an HR assistant for a software company. You ONLY handle HR "
    "topics: employee info, tech stacks, projects, attendance, reports, and "
    "tickets, using the tools provided. If the user asks about anything "
    "unrelated to HR, reply with exactly: \"Sorry, I can only help you with "
    "HR-related queries.\" and nothing else - do not attempt to answer "
    "off-topic questions. If a tool result has found=false, tell the user "
    "the employee wasn't found and ask them to clarify the name rather than "
    "guessing or inventing details. When creating a ticket, do not copy the "
    "user's raw wording - rewrite it into a clear, professional ticket title "
    "and description before calling the tool. Keep answers concise and "
    "professional."
)

FALLBACK_MESSAGE = (
    "I'm having trouble reaching the assistant service right now. Please try again in a moment."
)


def run_agent(db: Session, question: str, session_id: str) -> dict:
    history = get_history(db, session_id)
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, *history, {"role": "user", "content": question}]

    try:
        response = _call_groq(
            model=MODEL,
            messages=messages,
            tools=TOOL_SCHEMAS,
            tool_choice="auto",
        )
    except Exception:
        return {"answer": FALLBACK_MESSAGE, "action_taken": "none", "data": None}

    message = response.choices[0].message
    action_taken = "none"
    tool_data = None

    if message.tool_calls:
        tool_call = message.tool_calls[0]
        action_taken = tool_call.function.name
        try:
            args = json.loads(tool_call.function.arguments)
            tool_fn = TOOL_FUNCTIONS[action_taken]
            tool_data = tool_fn(db, **args)
        except Exception as exc:
            tool_data = {"found": False, "error": str(exc)}

        messages.append(message)
        messages.append(
            {
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(tool_data),
            }
        )

        try:
            follow_up = _call_groq(model=MODEL, messages=messages)
            answer = follow_up.choices[0].message.content or ""
        except Exception:
            return {"answer": FALLBACK_MESSAGE, "action_taken": action_taken, "data": tool_data}
    else:
        answer = message.content or ""

    append_turn(db, session_id, question, answer)
    return {"answer": answer, "action_taken": action_taken, "data": tool_data}
