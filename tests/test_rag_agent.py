from unittest.mock import patch, MagicMock
from agent.state import CustomerServiceState


def _make_state(intent: str, question: str = "退货政策是什么？") -> CustomerServiceState:
    return {
        "messages": [{"role": "user", "content": question}],
        "intent": intent, "rag_result": "", "sql_result": "",
        "final_answer": "", "customer_id": "1",
        "session_id": "test-session-001",
        "usage": {"input_tokens": 0, "output_tokens": 0},
    }


def test_rag_node_skips_for_sql_intent():
    from agent.rag_agent import rag_node
    result = rag_node(_make_state("sql"))
    assert result["rag_result"] == ""


def test_rag_node_skips_for_chat_intent():
    from agent.rag_agent import rag_node
    result = rag_node(_make_state("chat"))
    assert result["rag_result"] == ""


def test_rag_node_returns_result_for_rag_intent():
    from agent.rag_agent import rag_node
    mock_doc = MagicMock()
    mock_doc.page_content = "退货政策：7天无理由退货，需保持原包装。"
    with patch("agent.rag_agent.PGVector") as mock_vs, \
         patch("agent.rag_agent.get_llm") as mock_llm, \
         patch("agent.rag_agent.get_embeddings"):
        mock_vs.return_value.as_retriever.return_value.invoke.return_value = [mock_doc]
        mock_llm.return_value.invoke.return_value = MagicMock(
            content="7天内可退货，需保持原包装完好。",
            usage_metadata={"input_tokens": 150, "output_tokens": 30}
        )
        result = rag_node(_make_state("rag"))
    assert result["rag_result"] == "7天内可退货，需保持原包装完好。"
    assert result["usage"]["input_tokens"] == 150


def test_rag_node_returns_result_for_mixed_intent():
    from agent.rag_agent import rag_node
    mock_doc = MagicMock()
    mock_doc.page_content = "顺丰速运满299元免费升级。"
    with patch("agent.rag_agent.PGVector") as mock_vs, \
         patch("agent.rag_agent.get_llm") as mock_llm, \
         patch("agent.rag_agent.get_embeddings"):
        mock_vs.return_value.as_retriever.return_value.invoke.return_value = [mock_doc]
        mock_llm.return_value.invoke.return_value = MagicMock(
            content="满299元可免费升级顺丰速运。",
            usage_metadata={"input_tokens": 120, "output_tokens": 20}
        )
        result = rag_node(_make_state("mixed", "物流多久到？"))
    assert result["rag_result"] != ""
