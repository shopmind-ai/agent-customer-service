from langgraph.graph import StateGraph, START, END
from agent.state import CustomerServiceState
from agent.rag_agent import rag_node
from agent.sql_agent import sql_node
from agent.validator import validator_node
from agent.memory import memory_node
from config import get_llm
from utils.usage import accumulate


def supervisor_node(state: CustomerServiceState) -> CustomerServiceState:
    question = state["messages"][-1]["content"]
    llm = get_llm()

    classify_prompt = (
        "将用户问题分类为以下意图之一，只返回分类标签：\n"
        "- rag：询问退换货政策、物流说明、促销规则、商品保修、常见问题等\n"
        "- sql：查询订单状态、物流进度、退款情况、购买记录等个人账户数据\n"
        "- mixed：同时涉及政策查询和个人账户数据\n"
        "- chat：问候、感谢、闲聊或与购物无关的问题\n\n"
        f"用户问题：{question}\n分类："
    )

    intent_resp = llm.invoke(classify_prompt)
    intent = intent_resp.content.strip().lower()
    if intent not in ("rag", "sql", "mixed", "chat"):
        intent = "chat"
    usage = accumulate(state, intent_resp)

    if intent == "chat":
        chat_prompt = (
            "你是 ShopMind 电商平台的客服助手，专注于跑步装备、健身器材、户外露营品类。"
            "请用简短友好的方式回应用户，如有购物需求引导提问。\n\n"
            f"用户：{question}\n回复："
        )
        response = llm.invoke(chat_prompt)
        usage = accumulate({**state, "usage": usage}, response)
        return {**state, "intent": intent, "final_answer": response.content, "usage": usage}

    return {**state, "intent": intent, "usage": usage}


def aggregate_node(state: CustomerServiceState) -> CustomerServiceState:
    if state.get("intent") == "chat":
        return state

    rag = state.get("rag_result", "")
    sql = state.get("sql_result", "")

    if rag and sql:
        question = state["messages"][-1]["content"]
        llm = get_llm()
        prompt = (
            "请整合以下两部分信息，用清晰友好的中文回答用户问题。\n\n"
            f"用户问题：{question}\n"
            f"政策信息：{rag}\n"
            f"账户数据：{sql}\n\n综合回答："
        )
        resp = llm.invoke(prompt)
        usage = accumulate(state, resp)
        return {**state, "final_answer": resp.content, "usage": usage}
    elif rag:
        return {**state, "final_answer": rag}
    elif sql:
        return {**state, "final_answer": sql}
    else:
        return {**state, "final_answer": "抱歉，暂时无法获取相关信息，请拨打客服热线 400-888-8888。"}


def build_graph():
    g = StateGraph(CustomerServiceState)
    g.add_node("supervisor",  supervisor_node)
    g.add_node("rag",         rag_node)
    g.add_node("sql",         sql_node)
    g.add_node("aggregate",   aggregate_node)
    g.add_node("validator",   validator_node)
    g.add_node("memory",      memory_node)

    g.add_edge(START,        "supervisor")
    g.add_edge("supervisor", "rag")
    g.add_edge("rag",        "sql")
    g.add_edge("sql",        "aggregate")
    g.add_edge("aggregate",  "validator")
    g.add_edge("validator",  "memory")
    g.add_edge("memory",     END)

    return g.compile()
