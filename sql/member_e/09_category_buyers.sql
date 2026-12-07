WITH required_products AS (
    SELECT p.product_id
    FROM product AS p
    JOIN category AS c ON c.category_id = p.category_id
    WHERE c.name = 'Accessories'
), purchases AS (
    SELECT a.user_id, line.product_id
    FROM address AS a
    JOIN `order` AS o ON o.address_id = a.address_id
    JOIN order_item AS line ON line.order_id = o.order_id
    WHERE o.status IN (1, 2)
)
SELECT buyer.user_id, buyer.username
FROM `user` AS buyer
WHERE buyer.role = 'user'
  AND EXISTS (SELECT 1 FROM required_products)
  AND NOT EXISTS (
      SELECT 1 FROM required_products AS required_product
      WHERE NOT EXISTS (
          SELECT 1 FROM purchases
          WHERE purchases.user_id = buyer.user_id
            AND purchases.product_id = required_product.product_id
      )
  )
ORDER BY buyer.user_id;
