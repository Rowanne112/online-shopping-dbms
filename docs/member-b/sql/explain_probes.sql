-- Read-only plan probes on the HISTORICAL 67-column schema only.
-- Use only the archived 67-column schema; use selected_explain_probes.sql for the current schema.
-- EXPLAIN only: these statements do not run the SELECT workloads.
-- These are index-design probes, not Member E's nine-query submission.

-- catalog_price
EXPLAIN FORMAT=JSON SELECT product_id,title,price FROM product WHERE category_id=2 AND status=1 AND price BETWEEN 20 AND 150 ORDER BY price LIMIT 20;

-- recent_products
EXPLAIN FORMAT=JSON SELECT product_id,title,post_time FROM product WHERE status=1 ORDER BY post_time DESC,product_id DESC LIMIT 20;

-- title_prefix
EXPLAIN FORMAT=JSON SELECT product_id,title FROM product WHERE title LIKE 'Note%';

-- buyer_history
EXPLAIN FORMAT=JSON SELECT order_id,status,order_time FROM `order` WHERE buyer_id=2 ORDER BY order_time DESC,order_id DESC LIMIT 20;

-- order_reporting
EXPLAIN FORMAT=JSON SELECT order_id,order_time FROM `order` WHERE status=2 AND order_time >= '2026-11-01' AND order_time < '2026-12-01' ORDER BY order_time;

-- payment_reporting
EXPLAIN FORMAT=JSON SELECT payment_id,amount,paid_time FROM payment WHERE status='success' AND paid_time >= '2026-11-01' AND paid_time < '2026-12-01' ORDER BY paid_time;

-- recent_notices
EXPLAIN FORMAT=JSON SELECT notice_id,title FROM notice ORDER BY publish_time DESC,notice_id DESC LIMIT 10;
