WITH shopper AS (
    SELECT user_id FROM `user` WHERE username = 'user1'
), saved AS (
    SELECT product_id FROM favorite JOIN shopper USING (user_id)
), basket AS (
    SELECT product_id FROM cart JOIN shopper USING (user_id)
), either_list AS (
    SELECT product_id FROM saved UNION SELECT product_id FROM basket
), both_lists AS (
    SELECT product_id FROM saved INTERSECT SELECT product_id FROM basket
), saved_only AS (
    SELECT product_id FROM saved EXCEPT SELECT product_id FROM basket
), memberships AS (
    SELECT 1 AS seq, 'Either list' AS membership, product_id FROM either_list
    UNION ALL
    SELECT 2, 'Both lists', product_id FROM both_lists
    UNION ALL
    SELECT 3, 'Saved only', product_id FROM saved_only
)
SELECT m.membership, p.sku, p.title
FROM memberships AS m
JOIN product AS p ON p.product_id = m.product_id
ORDER BY m.seq, p.sku;
