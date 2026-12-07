SELECT c.name AS category, COUNT(DISTINCT o.order_id) AS orders,
       SUM(line.quantity) AS units, SUM(line.quantity * line.unit_price) AS sales
FROM `order` AS o
JOIN order_item AS line ON line.order_id = o.order_id
JOIN product AS p ON p.product_id = line.product_id
JOIN category AS c ON c.category_id = p.category_id
WHERE o.status IN (1, 2)
GROUP BY c.category_id, c.name
HAVING COUNT(DISTINCT o.order_id) >= 2
ORDER BY sales DESC, c.name;
