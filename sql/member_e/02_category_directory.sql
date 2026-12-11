SELECT c.name AS category, p.name AS parent_category, COALESCE(o.n, 0) AS direct_listings
FROM category c
LEFT JOIN category p ON p.category_id = c.parent_id
LEFT JOIN (
    SELECT pr.category_id, COUNT(*) AS n
    FROM product pr JOIN `user` s ON s.user_id = pr.seller_id AND s.status = 1
    WHERE pr.status = 1 GROUP BY pr.category_id
) o ON o.category_id = c.category_id ORDER BY c.name;
