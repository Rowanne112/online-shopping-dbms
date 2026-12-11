SELECT sku, title, stock, price
FROM product
WHERE status = 1 AND stock <= 30 ORDER BY stock, sku;
