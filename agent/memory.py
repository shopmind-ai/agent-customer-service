import json
import psycopg2
from agent.state import CustomerServiceState
from config import DATABASE_URL


def load_session(session_id: str) -> list[dict]:
    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT messages FROM cs_sessions WHERE session_id = %s",
                (session_id,)
            )
            row = cur.fetchone()
            if row:
                return row[0] if isinstance(row[0], list) else json.loads(row[0])
            cur.execute(
                "INSERT INTO cs_sessions (session_id, messages) VALUES (%s, %s)",
                (session_id, json.dumps([]))
            )
            conn.commit()
            return []
    finally:
        conn.close()


def save_session(session_id: str, messages: list[dict]):
    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO cs_sessions (session_id, messages) VALUES (%s, %s) "
                "ON CONFLICT (session_id) DO UPDATE SET messages = %s, updated_at = NOW()",
                (session_id, json.dumps(messages, ensure_ascii=False),
                 json.dumps(messages, ensure_ascii=False))
            )
        conn.commit()
    finally:
        conn.close()


def memory_node(state: CustomerServiceState) -> CustomerServiceState:
    assistant_msg = {"role": "assistant", "content": state.get("final_answer", "")}
    updated_messages = list(state.get("messages", [])) + [assistant_msg]
    save_session(state["session_id"], updated_messages)
    return {
        **state,
        "messages": updated_messages,
        "rag_result": "",
        "sql_result": "",
    }
