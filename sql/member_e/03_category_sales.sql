SELECT c.name AS category, s.orders, s.units, s.sales
FROM (
    SELECT p.category_id, COUNT(DISTINCT o.order_id) AS orders,
           SUM(oi.quantity) AS units, SUM(oi.quantity * oi.unit_price) AS sales
    FROM `order` o JOIN order_item oi ON oi.order_id = o.order_id
    JOIN product p ON p.product_id = oi.product_id
    WHERE o.status IN (1, 2) GROUP BY p.category_id HAVING orders >= 2
) s JOIN category c ON c.category_id = s.category_id
ORDER BY s.sales DESC, c.name;
