SELECT o.order_id, p.title, c.name AS category, pay.method,
       oi.quantity, oi.unit_price, oi.quantity * oi.unit_price AS line_total
FROM `user` u JOIN address a ON a.user_id = u.user_id
JOIN `order` o ON o.address_id = a.address_id
JOIN order_item oi ON oi.order_id = o.order_id
JOIN product p ON p.product_id = oi.product_id
JOIN category c ON c.category_id = p.category_id
JOIN payment pay ON pay.order_id = o.order_id
WHERE u.username = 'user2' AND o.status IN (1, 2) AND pay.status = 'success'
ORDER BY o.order_time, o.order_id, oi.order_item_id;
