from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import Depends, FastAPI
from sqlalchemy.orm import Session

from app.agent import run_agent
from app.db import Base, engine, get_db
from app.schemas import AskRequest, AskResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="HR AI Assistant", lifespan=lifespan)


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest, db: Session = Depends(get_db)) -> AskResponse:
    session_id = request.session_id or str(uuid4())
    result = run_agent(db, request.question, session_id)
    return AskResponse(
        answer=result["answer"],
        action_taken=result["action_taken"],
        data=result["data"],
        session_id=session_id,
    )
