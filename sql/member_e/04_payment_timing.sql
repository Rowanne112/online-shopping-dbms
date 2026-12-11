SELECT DATE_FORMAT(o.order_time, '%Y-%m') AS order_month, COUNT(*) AS paid_orders,
  MIN(DATE(p.paid_time)) AS first_payment_date,
  ROUND(AVG(TIMESTAMPDIFF(SECOND, o.order_time, p.paid_time)) / 60, 2) AS avg_minutes_to_pay
FROM `order` o JOIN payment p ON p.order_id = o.order_id
WHERE o.order_time >= '2026-11-01' AND o.order_time < '2027-01-01'
  AND o.status IN (1, 2) AND p.status = 'success' AND p.paid_time >= o.order_time
GROUP BY DATE_FORMAT(o.order_time, '%Y-%m') ORDER BY order_month;
