from typing import TypedDict


class TokenUsage(TypedDict):
    input_tokens: int
    output_tokens: int


class CustomerServiceState(TypedDict):
    messages: list[dict]       # 完整多轮对话历史
    intent: str                # "rag" | "sql" | "mixed" | "chat"
    rag_result: str
    sql_result: str
    final_answer: str
    customer_id: str           # 当前客户 ID
    session_id: str            # 会话 ID（对应 cs_sessions 表）
    usage: TokenUsage
