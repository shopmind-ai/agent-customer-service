from unittest.mock import patch
from agent.state import CustomerServiceState


def _make_state(messages: list, answer: str) -> CustomerServiceState:
    return {
        "messages": messages, "intent": "rag",
        "rag_result": "some result", "sql_result": "",
        "final_answer": answer, "customer_id": "1",
        "session_id": "test-session-001",
        "usage": {"input_tokens": 0, "output_tokens": 0},
    }


def test_memory_appends_assistant_message():
    from agent.memory import memory_node
    with patch("agent.memory.save_session"):
        state = _make_state([{"role": "user", "content": "退货怎么申请？"}], "请在7天内申请退货。")
        result = memory_node(state)
    assert len(result["messages"]) == 2
    assert result["messages"][-1]["role"] == "assistant"
    assert "7天" in result["messages"][-1]["content"]


def test_memory_clears_intermediate_results():
    from agent.memory import memory_node
    with patch("agent.memory.save_session"):
        state = _make_state([], "some answer")
        result = memory_node(state)
    assert result["rag_result"] == ""
    assert result["sql_result"] == ""


def test_memory_preserves_history():
    from agent.memory import memory_node
    history = [
        {"role": "user", "content": "你好"},
        {"role": "assistant", "content": "您好！"},
        {"role": "user", "content": "退货政策？"},
    ]
    with patch("agent.memory.save_session"):
        result = memory_node(_make_state(history, "7天可退。"))
    assert len(result["messages"]) == 4
    assert result["messages"][0]["content"] == "你好"
