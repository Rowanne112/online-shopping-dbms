SELECT u.user_id, u.username FROM (
  SELECT a.user_id
  FROM category c JOIN product p ON p.category_id = c.category_id
  JOIN order_item oi ON oi.product_id = p.product_id
  JOIN `order` o ON o.order_id = oi.order_id AND o.status IN (1, 2)
  JOIN address a ON a.address_id = o.address_id
  WHERE c.name = 'Accessories' GROUP BY a.user_id
  HAVING COUNT(DISTINCT oi.product_id) = (
    SELECT COUNT(*) FROM product rp
    JOIN category rc ON rc.category_id = rp.category_id WHERE rc.name = 'Accessories'
  )
) b JOIN `user` u ON u.user_id = b.user_id AND u.role = 'user'
ORDER BY u.user_id;
