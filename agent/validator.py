from agent.state import CustomerServiceState

_PROHIBITED = [
    "保证明天送到", "保证今天到", "一定今天送达", "肯定明天到",
    "无条件退款", "立即退款", "秒退", "马上退款",
    "全网最低价", "绝对最低", "保证最低",
    "100%正品保证",
]

_DISCLAIMER = "\n\n*以上信息仅供参考，具体以实际情况为准。如需进一步帮助请联系人工客服：400-888-8888。*"


def validator_node(state: CustomerServiceState) -> CustomerServiceState:
    answer = state.get("final_answer", "")
    flagged = [p for p in _PROHIBITED if p in answer]
    if flagged:
        answer = "抱歉，我无法就该问题做出具体承诺。建议您联系人工客服获取准确信息：400-888-8888。"
    return {**state, "final_answer": answer + _DISCLAIMER}
