WITH u AS (SELECT user_id FROM `user` WHERE username = 'user1'),
     s AS (SELECT product_id FROM favorite JOIN u USING (user_id)),
     b AS (SELECT product_id FROM cart JOIN u USING (user_id))
SELECT m.membership, p.sku, p.title FROM (
  SELECT 1 AS seq, 'Either list' AS membership, product_id
  FROM (SELECT product_id FROM s UNION SELECT product_id FROM b) x
  UNION ALL SELECT 2, 'Both lists', product_id
  FROM (SELECT product_id FROM s INTERSECT SELECT product_id FROM b) x
  UNION ALL SELECT 3, 'Saved only', product_id
  FROM (SELECT product_id FROM s EXCEPT SELECT product_id FROM b) x
) m JOIN product p USING (product_id) ORDER BY m.seq, p.sku;
