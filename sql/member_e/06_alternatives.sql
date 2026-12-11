WITH f AS (
    SELECT category_id, MIN(price) AS min_price
    FROM product WHERE status = 1 AND stock > 0 GROUP BY category_id
)
SELECT p.sku, p.title, p.price FROM product p
WHERE p.status = 1 AND p.stock > 0
  AND p.price > (SELECT f.min_price FROM f WHERE f.category_id = p.category_id)
ORDER BY p.price DESC, p.sku;
