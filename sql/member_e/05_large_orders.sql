SELECT order_id, order_time, amount
FROM v_order_summary
WHERE status IN (1, 2)
  AND amount > (
      SELECT AVG(amount)
      FROM v_order_summary
      WHERE status IN (1, 2)
  )
ORDER BY amount DESC, order_id;
