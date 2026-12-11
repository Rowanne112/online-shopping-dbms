WITH q AS (
    SELECT o.order_id, o.order_time, COALESCE(SUM(oi.quantity * oi.unit_price), 0.00) AS amount
    FROM `order` o LEFT JOIN order_item oi ON oi.order_id = o.order_id
    WHERE o.status IN (1, 2) GROUP BY o.order_id
)
SELECT order_id, order_time, amount FROM q
WHERE amount > (SELECT AVG(amount) FROM q) ORDER BY amount DESC, order_id;
