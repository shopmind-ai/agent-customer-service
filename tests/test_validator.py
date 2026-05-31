from agent.state import CustomerServiceState


def _make_state(answer: str) -> CustomerServiceState:
    return {
        "messages": [], "intent": "rag", "rag_result": "",
        "sql_result": "", "final_answer": answer,
        "customer_id": "1", "session_id": "test-001",
        "usage": {"input_tokens": 0, "output_tokens": 0},
    }


def test_validator_adds_disclaimer():
    from agent.validator import validator_node
    result = validator_node(_make_state("您的订单预计明天到达。"))
    assert "仅供参考" in result["final_answer"]


def test_validator_blocks_guaranteed_delivery():
    from agent.validator import validator_node
    result = validator_node(_make_state("保证明天送到您手中。"))
    assert "保证明天" not in result["final_answer"] or "无法" in result["final_answer"]


def test_validator_blocks_unconditional_refund():
    from agent.validator import validator_node
    result = validator_node(_make_state("无条件退款，立即到账。"))
    assert "无条件退款" not in result["final_answer"] or "无法" in result["final_answer"]
