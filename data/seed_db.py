import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import psycopg2
from config import DATABASE_URL

DDL = """
CREATE TABLE IF NOT EXISTS ec_customers (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(50)  NOT NULL,
    email       VARCHAR(100) UNIQUE NOT NULL,
    phone       VARCHAR(20)  NOT NULL,
    membership  VARCHAR(10)  NOT NULL DEFAULT 'regular',
    created_at  TIMESTAMPTZ  DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ec_products (
    id          SERIAL PRIMARY KEY,
    sku         VARCHAR(30)  UNIQUE NOT NULL,
    name        VARCHAR(200) NOT NULL,
    category    VARCHAR(50)  NOT NULL,
    price       NUMERIC      NOT NULL,
    stock       INTEGER      NOT NULL DEFAULT 0,
    description TEXT
);

CREATE TABLE IF NOT EXISTS ec_orders (
    id           SERIAL PRIMARY KEY,
    order_no     VARCHAR(20)  UNIQUE NOT NULL,
    customer_id  INTEGER      NOT NULL REFERENCES ec_customers(id),
    total_amount NUMERIC      NOT NULL,
    status       VARCHAR(20)  NOT NULL,
    created_at   TIMESTAMPTZ  DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ec_order_items (
    id          SERIAL PRIMARY KEY,
    order_id    INTEGER NOT NULL REFERENCES ec_orders(id),
    product_id  INTEGER NOT NULL REFERENCES ec_products(id),
    quantity    INTEGER NOT NULL,
    unit_price  NUMERIC NOT NULL
);

CREATE TABLE IF NOT EXISTS ec_logistics (
    id                 SERIAL PRIMARY KEY,
    order_id           INTEGER     NOT NULL REFERENCES ec_orders(id),
    carrier            VARCHAR(50) NOT NULL,
    tracking_number    VARCHAR(50) NOT NULL,
    status             VARCHAR(20) NOT NULL,
    estimated_delivery DATE,
    updated_at         TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ec_returns (
    id          SERIAL PRIMARY KEY,
    order_id    INTEGER     NOT NULL REFERENCES ec_orders(id),
    customer_id INTEGER     NOT NULL REFERENCES ec_customers(id),
    reason      TEXT        NOT NULL,
    status      VARCHAR(20) NOT NULL DEFAULT 'pending',
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS cs_sessions (
    id          SERIAL PRIMARY KEY,
    session_id  VARCHAR(36) UNIQUE NOT NULL DEFAULT gen_random_uuid()::text,
    customer_id VARCHAR(10),
    messages    JSONB        NOT NULL DEFAULT '[]',
    created_at  TIMESTAMPTZ  DEFAULT NOW(),
    updated_at  TIMESTAMPTZ  DEFAULT NOW()
);
"""

SEED_CUSTOMERS = """
INSERT INTO ec_customers (name, email, phone, membership) VALUES
    ('张伟', 'zhangwei@example.com', '13800138001', 'gold'),
    ('李娜', 'lina@example.com',     '13900139002', 'regular'),
    ('王芳', 'wangfang@example.com', '13700137003', 'silver')
ON CONFLICT (email) DO NOTHING;
"""

SEED_PRODUCTS = """
INSERT INTO ec_products (sku, name, category, price, stock, description) VALUES
    ('RUN-001', '专业马拉松跑步鞋',  '跑步装备', 599.00,  45, '碳纤维中底，适合长距离路跑，回弹性能优秀'),
    ('RUN-002', '轻量训练跑步鞋',    '跑步装备', 399.00,  80, '透气网面，适合日常训练，重量仅220g'),
    ('GYM-001', '可调节哑铃套装',    '健身器材', 899.00,  20, '5-30kg可调，铸铁材质，附收纳架'),
    ('GYM-002', '瑜伽垫专业版',      '健身器材', 158.00, 120, '6mm厚度，TPE材质，双面防滑'),
    ('GYM-003', '弹力绳阻力带套装',  '健身器材',  89.00, 200, '5级阻力，天然乳胶，附收纳袋'),
    ('OUT-001', '四季通用露营帐篷',  '户外露营', 1299.00,  15, '3-4人，铝合金骨架，防水指数3000mm'),
    ('OUT-002', '轻量登山背包 45L',  '户外露营',  458.00,  30, '防水材质，人体工学背负，重量仅1.2kg'),
    ('OUT-003', '户外折叠桌椅套装', '户外露营',  299.00,  50, '铝合金轻量，快速展开，承重80kg')
ON CONFLICT (sku) DO NOTHING;
"""

SEED_ORDERS = """
INSERT INTO ec_orders (order_no, customer_id, total_amount, status)
SELECT 'SM20260101001', c.id, 599.00, 'delivered'
FROM ec_customers c WHERE c.email='zhangwei@example.com'
  AND NOT EXISTS (SELECT 1 FROM ec_orders WHERE order_no='SM20260101001');

INSERT INTO ec_orders (order_no, customer_id, total_amount, status)
SELECT 'SM20260115002', c.id, 1457.00, 'shipped'
FROM ec_customers c WHERE c.email='zhangwei@example.com'
  AND NOT EXISTS (SELECT 1 FROM ec_orders WHERE order_no='SM20260115002');

INSERT INTO ec_orders (order_no, customer_id, total_amount, status)
SELECT 'SM20260120003', c.id, 399.00, 'paid'
FROM ec_customers c WHERE c.email='lina@example.com'
  AND NOT EXISTS (SELECT 1 FROM ec_orders WHERE order_no='SM20260120003');

INSERT INTO ec_orders (order_no, customer_id, total_amount, status)
SELECT 'SM20260201004', c.id, 1598.00, 'delivered'
FROM ec_customers c WHERE c.email='wangfang@example.com'
  AND NOT EXISTS (SELECT 1 FROM ec_orders WHERE order_no='SM20260201004');

INSERT INTO ec_orders (order_no, customer_id, total_amount, status)
SELECT 'SM20260210005', c.id, 89.00, 'cancelled'
FROM ec_customers c WHERE c.email='zhangwei@example.com'
  AND NOT EXISTS (SELECT 1 FROM ec_orders WHERE order_no='SM20260210005');
"""

SEED_ITEMS = """
INSERT INTO ec_order_items (order_id, product_id, quantity, unit_price)
SELECT o.id, p.id, 1, p.price
FROM ec_orders o, ec_products p
WHERE o.order_no='SM20260101001' AND p.sku='RUN-001'
  AND NOT EXISTS (SELECT 1 FROM ec_order_items i WHERE i.order_id=o.id);

INSERT INTO ec_order_items (order_id, product_id, quantity, unit_price)
SELECT o.id, p.id, 1, p.price
FROM ec_orders o, ec_products p
WHERE o.order_no='SM20260115002' AND p.sku='OUT-001'
  AND NOT EXISTS (SELECT 1 FROM ec_order_items i WHERE i.order_id=o.id);
"""

SEED_LOGISTICS = """
INSERT INTO ec_logistics (order_id, carrier, tracking_number, status, estimated_delivery)
SELECT o.id, '顺丰速运', 'SF1234567890', 'delivered', '2026-01-05'
FROM ec_orders o WHERE o.order_no='SM20260101001'
  AND NOT EXISTS (SELECT 1 FROM ec_logistics l WHERE l.order_id=o.id);

INSERT INTO ec_logistics (order_id, carrier, tracking_number, status, estimated_delivery)
SELECT o.id, '京东快递', 'JD9876543210', 'in_transit', '2026-02-20'
FROM ec_orders o WHERE o.order_no='SM20260115002'
  AND NOT EXISTS (SELECT 1 FROM ec_logistics l WHERE l.order_id=o.id);
"""

SEED_RETURNS = """
INSERT INTO ec_returns (order_id, customer_id, reason, status)
SELECT o.id, o.customer_id, '尺码偏大，想换小一号', 'approved'
FROM ec_orders o WHERE o.order_no='SM20260101001'
  AND NOT EXISTS (SELECT 1 FROM ec_returns r WHERE r.order_id=o.id);
"""


def seed(database_url: str = None):
    url = database_url or DATABASE_URL
    conn = psycopg2.connect(url)
    conn.autocommit = False
    try:
        with conn.cursor() as cur:
            for sql in [DDL, SEED_CUSTOMERS, SEED_PRODUCTS, SEED_ORDERS,
                        SEED_ITEMS, SEED_LOGISTICS, SEED_RETURNS]:
                cur.execute(sql)
        conn.commit()
        print("电商数据库初始化完成（PostgreSQL）")
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


if __name__ == "__main__":
    seed()
