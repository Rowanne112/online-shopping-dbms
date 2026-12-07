WITH offers AS (
    SELECT p.product_id, p.category_id
    FROM product AS p
    INNER JOIN `user` AS seller ON seller.user_id = p.seller_id
    WHERE p.status = 1 AND seller.status = 1
)
SELECT c.name AS category, parent.name AS parent_category,
       COUNT(offers.product_id) AS direct_listings
FROM category AS c
LEFT JOIN category AS parent ON parent.category_id = c.parent_id
LEFT JOIN offers ON offers.category_id = c.category_id
GROUP BY c.category_id, c.name, parent.name
ORDER BY c.name;
