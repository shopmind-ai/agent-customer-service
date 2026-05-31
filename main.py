import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI
from pydantic import BaseModel
from agent.supervisor import build_graph
from agent.state import CustomerServiceState
from utils.startup import check_and_init

_graph = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _graph
    check_and_init()
    _graph = build_graph()
    yield


app = FastAPI(title="ShopMind Customer Service Agent", version="1.0.0", lifespan=lifespan)


class InvokeRequest(BaseModel):
    message: str
    session_id: str | None = None
    customer_id: str = "1"


@app.post("/invoke")
def invoke(req: InvokeRequest):
    session_id = req.session_id or str(uuid.uuid4())

    from agent.memory import load_session
    history = load_session(session_id)

    state: CustomerServiceState = {
        "messages": history + [{"role": "user", "content": req.message}],
        "intent": "",
        "rag_result": "",
        "sql_result": "",
        "final_answer": "",
        "customer_id": req.customer_id,
        "session_id": session_id,
        "usage": {"input_tokens": 0, "output_tokens": 0},
    }
    result = _graph.invoke(state)
    return {
        "answer": result["final_answer"],
        "session_id": session_id,
        "intent": result["intent"],
        "usage": result.get("usage", {"input_tokens": 0, "output_tokens": 0}),
    }


@app.get("/health")
def health():
    return {"status": "ok", "service": "agent-customer-service"}
