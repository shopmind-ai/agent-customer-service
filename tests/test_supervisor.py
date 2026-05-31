from unittest.mock import patch, MagicMock
from agent.state import CustomerServiceState


def _make_state(question: str) -> CustomerServiceState:
    return {
        "messages": [{"role": "user", "content": question}],
        "intent": "", "rag_result": "", "sql_result": "",
        "final_answer": "", "customer_id": "1",
        "session_id": "test-session-001",
        "usage": {"input_tokens": 0, "output_tokens": 0},
    }


def test_supervisor_classifies_rag_intent():
    from agent.supervisor import supervisor_node
    with patch("agent.supervisor.get_llm") as mock_llm:
        mock_llm.return_value.invoke.return_value = MagicMock(
            content="rag", usage_metadata={"input_tokens": 50, "output_tokens": 2}
        )
        result = supervisor_node(_make_state("退货政策是什么？"))
    assert result["intent"] == "rag"
    assert result["final_answer"] == ""


def test_supervisor_classifies_sql_intent():
    from agent.supervisor import supervisor_node
    with patch("agent.supervisor.get_llm") as mock_llm:
        mock_llm.return_value.invoke.return_value = MagicMock(
            content="sql", usage_metadata={"input_tokens": 50, "output_tokens": 2}
        )
        result = supervisor_node(_make_state("我的订单到哪了？"))
    assert result["intent"] == "sql"


def test_supervisor_handles_chat_with_direct_reply():
    from agent.supervisor import supervisor_node
    with patch("agent.supervisor.get_llm") as mock_llm:
        mock_llm.return_value.invoke.side_effect = [
            MagicMock(content="chat", usage_metadata={"input_tokens": 30, "output_tokens": 2}),
            MagicMock(content="您好！有什么可以帮您？", usage_metadata={"input_tokens": 60, "output_tokens": 10}),
        ]
        result = supervisor_node(_make_state("你好"))
    assert result["intent"] == "chat"
    assert result["final_answer"] != ""


def test_supervisor_fallback_unknown_to_chat():
    from agent.supervisor import supervisor_node
    with patch("agent.supervisor.get_llm") as mock_llm:
        mock_llm.return_value.invoke.side_effect = [
            MagicMock(content="unknown_xyz", usage_metadata={"input_tokens": 30, "output_tokens": 2}),
            MagicMock(content="有什么需要帮助的？", usage_metadata={"input_tokens": 60, "output_tokens": 8}),
        ]
        result = supervisor_node(_make_state("随便说点什么"))
    assert result["intent"] == "chat"


def test_aggregate_merges_rag_and_sql():
    from agent.supervisor import aggregate_node
    state = _make_state("我的订单几天到？运费多少？")
    state["intent"] = "mixed"
    state["rag_result"] = "普通快递3-5天，满199免运费。"
    state["sql_result"] = "您的订单SM001正在运输中，预计2天后到达。"
    with patch("agent.supervisor.get_llm") as mock_llm:
        mock_llm.return_value.invoke.return_value = MagicMock(
            content="您的订单预计2天后到达，运费规则：满199免运费。",
            usage_metadata={"input_tokens": 200, "output_tokens": 50}
        )
        result = aggregate_node(state)
    assert result["final_answer"] != ""


def test_build_graph_returns_compiled():
    from agent.supervisor import build_graph
    assert build_graph() is not None
