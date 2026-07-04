# HR AI Assistant

A small FastAPI service that answers HR questions about employees (role,
tech stack, projects, attendance) and performs business actions — backed by
Groq's `llama-3.3-70b-versatile` using native tool-calling.

## Setup

Prereqs: Python 3.12, `uv`, a running local Postgres with a `FluidAI`
database, and `.env` populated with `DATABASE_URL` and `GROQKEY`.

```bash
uv python pin 3.12
uv sync
uv run python -m app.seed        # populates 5 employees, 6 projects, attendance
uv run uvicorn app.main:app --reload
```

Run tests: `uv run pytest -v`

## API

### `POST /ask`

Request:
```json
{ "question": "What is Priya's tech stack and what project is she on?", "session_id": "optional" }
```

Response:
```json
{
  "answer": "Priya Sharma is a Backend Engineer skilled in Python, FastAPI, PostgreSQL, and Docker. She's currently working on Atlas.",
  "action_taken": "get_employee_info",
  "data": { "found": true, "name": "Priya Sharma", "role": "Backend Engineer", "...": "..." },
  "session_id": "..."
}
```

`action_taken` is one of `get_employee_info`, `get_attendance`,
`generate_report`, `create_ticket`, or `none` (no business action needed).

## Architecture

- **FastAPI** exposes a single `POST /ask` endpoint.
- **SQLAlchemy + psycopg2** talk to Postgres. Five tables: `employees`,
  `projects`, `employee_projects` (many-to-many with role/date info),
  `attendance` (30 days/employee), `tickets`.
- **Groq** (OpenAI-compatible SDK) is given 4 tool schemas
  (`get_employee_info`, `get_attendance`, `generate_report`,
  `create_ticket`). The model decides which tool to call and with what
  arguments; the app executes the matching Python function against
  Postgres, feeds the result back to Groq, and returns the model's final
  natural-language answer alongside the raw structured data.

## Engineering Improvements (beyond the basic requirement)

1. **API/tool calling** — the 4 business actions are exposed to Groq as
   function-calling tools rather than hardcoded intent matching. The model
   picks the right tool and arguments from the question text.
2. **Conversation memory** — each request carries an optional `session_id`;
   turns are persisted in a `conversations` table in Postgres, and the last
   10 turns per session are loaded and replayed to Groq, so follow-up
   questions ("what's her attendance this week?" after asking about an
   employee by name) resolve correctly without repeating the name — and
   history survives server restarts.

Also implemented as part of the core flow (not a separate toggle):
- **Request validation & guardrails** — Pydantic rejects blank/oversized
  questions (422); tool functions return `{"found": false}` instead of
  raising on unknown names, so the model explains rather than hallucinates;
  the system prompt scopes the assistant to HR topics only and it declines
  anything else with a fixed "Sorry, I can only help you with HR-related
  queries." response.
- **Error handling & fallback** — each Groq call retries up to 3 times
  (with a short backoff) on transient errors before giving up; if it still
  fails, or a tool call raises, the request still returns HTTP 200 with a
  graceful fallback message instead of a raw 500.

## Example Requests

**Normal:**
```
"What is Priya Sharma's tech stack and what project is she currently working on?"
```

**Challenging (unknown employee):**
```
"What's this week's attendance for the guy from marketing named Zzyzx?"
```

## Known Limitations / Tradeoffs

- Conversation memory is persisted in Postgres (`conversations` table) but
  only the last 10 turns per session are replayed to Groq to bound token
  usage — full history is still stored for later inspection.
- No Alembic migrations — `Base.metadata.create_all` on startup is enough
  for a fixed, small schema; would need migrations if the schema evolved
  post-launch.
- Tests run against the same local Postgres DB as development (no separate
  test DB) — traded isolation for setup simplicity.
