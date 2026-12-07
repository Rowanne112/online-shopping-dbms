SELECT o.order_id, p.title, c.name AS category, pay.method,
       line.quantity, line.unit_price, line.quantity * line.unit_price AS line_total
FROM `user` AS buyer
JOIN address AS a ON a.user_id = buyer.user_id
JOIN `order` AS o ON o.address_id = a.address_id
JOIN order_item AS line ON line.order_id = o.order_id
JOIN product AS p ON p.product_id = line.product_id
JOIN category AS c ON c.category_id = p.category_id
JOIN payment AS pay ON pay.order_id = o.order_id
WHERE buyer.username = 'user2' AND o.status IN (1, 2) AND pay.status = 'success'
ORDER BY o.order_time, o.order_id, line.order_item_id;
