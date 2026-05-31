from langchain_postgres import PGVector
from agent.state import CustomerServiceState
from config import get_llm, get_embeddings, DATABASE_URL, VECTOR_COLLECTION
from utils.usage import accumulate


def rag_node(state: CustomerServiceState, database_url: str = None) -> CustomerServiceState:
    if state["intent"] not in ("rag", "mixed"):
        return state

    question = state["messages"][-1]["content"]
    url = database_url or DATABASE_URL

    vectorstore = PGVector(
        embeddings=get_embeddings(),
        collection_name=VECTOR_COLLECTION,
        connection=url,
        use_jsonb=True,
    )
    docs = vectorstore.as_retriever(search_kwargs={"k": 3}).invoke(question)
    context = "\n\n".join(doc.page_content for doc in docs)
    llm = get_llm()

    prompt = (
        "你是 ShopMind 电商平台的专业客服。根据以下知识库内容回答用户问题，"
        "回答简洁准确。如知识库无相关信息，回答：暂无相关资料，建议联系人工客服。\n\n"
        f"知识库内容：\n{context}\n\n"
        f"用户问题：{question}\n\n回答："
    )
    response = llm.invoke(prompt)
    usage = accumulate(state, response)
    return {**state, "rag_result": response.content, "usage": usage}
