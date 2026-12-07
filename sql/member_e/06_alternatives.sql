SELECT p.sku, p.title, p.price
FROM product AS p
WHERE p.status = 1 AND p.stock > 0
  AND EXISTS (
      SELECT 1
      FROM product AS alternative
      WHERE alternative.category_id = p.category_id
        AND alternative.status = 1 AND alternative.stock > 0
        AND alternative.price < p.price
  )
ORDER BY p.price DESC, p.sku;
