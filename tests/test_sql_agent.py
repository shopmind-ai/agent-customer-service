from unittest.mock import patch, MagicMock
from agent.state import CustomerServiceState


def _make_state(intent: str, question: str = "我的订单到哪了？") -> CustomerServiceState:
    return {
        "messages": [{"role": "user", "content": question}],
        "intent": intent, "rag_result": "", "sql_result": "",
        "final_answer": "", "customer_id": "1",
        "session_id": "test-session-001",
        "usage": {"input_tokens": 0, "output_tokens": 0},
    }


def test_sql_node_skips_for_rag_intent():
    from agent.sql_agent import sql_node
    result = sql_node(_make_state("rag"))
    assert result["sql_result"] == ""


def test_sql_node_skips_for_chat_intent():
    from agent.sql_agent import sql_node
    result = sql_node(_make_state("chat"))
    assert result["sql_result"] == ""


def test_sql_node_queries_and_summarizes():
    from agent.sql_agent import sql_node
    mock_row = {"order_no": "SM20260115002", "status": "shipped",
                "carrier": "京东快递", "tracking_number": "JD9876543210"}
    with patch("agent.sql_agent.psycopg2.connect") as mock_connect, \
         patch("agent.sql_agent.get_llm") as mock_llm:
        mock_cur = MagicMock()
        mock_cur.__enter__ = MagicMock(return_value=mock_cur)
        mock_cur.__exit__ = MagicMock(return_value=False)
        mock_cur.fetchall.return_value = [mock_row]
        mock_conn = MagicMock()
        mock_conn.__enter__ = MagicMock(return_value=mock_conn)
        mock_conn.__exit__ = MagicMock(return_value=False)
        mock_conn.cursor.return_value = mock_cur
        mock_connect.return_value = mock_conn

        mock_llm.return_value.invoke.side_effect = [
            MagicMock(content="SELECT order_no, status FROM ec_orders WHERE customer_id=1",
                      usage_metadata={"input_tokens": 100, "output_tokens": 20}),
            MagicMock(content="您的订单SM20260115002已发货，快递京东快递单号JD9876543210。",
                      usage_metadata={"input_tokens": 200, "output_tokens": 40}),
        ]
        result = sql_node(_make_state("sql"))
    assert result["sql_result"] != ""
    assert result["usage"]["input_tokens"] == 300


def test_sql_node_handles_db_error_gracefully():
    from agent.sql_agent import sql_node
    with patch("agent.sql_agent.psycopg2.connect") as mock_connect, \
         patch("agent.sql_agent.get_llm") as mock_llm:
        mock_llm.return_value.invoke.return_value = MagicMock(
            content="SELECT * FROM ec_orders WHERE customer_id=1",
            usage_metadata={"input_tokens": 80, "output_tokens": 15}
        )
        mock_connect.side_effect = Exception("connection refused")
        result = sql_node(_make_state("sql"))
    assert "抱歉" in result["sql_result"] or "失败" in result["sql_result"]
