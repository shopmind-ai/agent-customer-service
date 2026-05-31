import psycopg2
import psycopg2.extras
from agent.state import CustomerServiceState
from config import get_llm, DATABASE_URL
from utils.usage import accumulate

SCHEMA = """
数据库表结构（PostgreSQL）：
- ec_customers(id, name, email, phone, membership, created_at)
  membership: 'regular'=普通会员, 'silver'=银卡, 'gold'=金卡
- ec_products(id, sku, name, category, price, stock, description)
- ec_orders(id, order_no, customer_id, total_amount, status, created_at)
  status: 'pending'=待付款, 'paid'=已付款, 'shipped'=已发货, 'delivered'=已收货, 'cancelled'=已取消
- ec_order_items(id, order_id, product_id, quantity, unit_price)
- ec_logistics(id, order_id, carrier, tracking_number, status, estimated_delivery)
  status: 'processing'=处理中, 'shipped'=已发货, 'in_transit'=运输中, 'delivered'=已送达
- ec_returns(id, order_id, customer_id, reason, status, created_at)
  status: 'pending'=待审核, 'approved'=已批准, 'rejected'=已拒绝, 'completed'=已完成
"""


def sql_node(state: CustomerServiceState, database_url: str = None) -> CustomerServiceState:
    if state["intent"] not in ("sql", "mixed"):
        return state

    question = state["messages"][-1]["content"]
    customer_id = state.get("customer_id", "1")
    llm = get_llm()

    sql_prompt = (
        f"根据以下 PostgreSQL 数据库结构，为用户问题生成查询语句。\n"
        f"只返回 SQL 语句，不要解释或 markdown。\n"
        f"当前客户 ID 为 {customer_id}，涉及个人数据时必须加 customer_id = {customer_id} 条件。\n\n"
        f"{SCHEMA}\n"
        f"用户问题：{question}\n\nSQL:"
    )

    sql_resp = llm.invoke(sql_prompt)
    sql = sql_resp.content.strip().strip("```sql").strip("```").strip()
    usage = accumulate(state, sql_resp)

    url = database_url or DATABASE_URL
    try:
        conn = psycopg2.connect(url)
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql)
            rows = cur.fetchall()
        conn.close()
        raw = "查询结果为空。" if not rows else "\n".join(str(dict(r)) for r in rows)
    except Exception as e:
        return {**state, "sql_result": f"抱歉，数据查询失败：{e}", "usage": usage}

    summary_prompt = (
        "将以下数据库查询结果用友好的中文回答用户问题，不暴露技术细节。\n\n"
        f"用户问题：{question}\n查询结果：{raw}\n\n回答："
    )
    summary = llm.invoke(summary_prompt)
    usage = accumulate({**state, "usage": usage}, summary)
    return {**state, "sql_result": summary.content, "usage": usage}
