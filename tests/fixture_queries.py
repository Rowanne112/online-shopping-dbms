"""Read-only Member C fixture probes, not Member E's submitted query demo."""
QUERIES = {
    'single_table': "SELECT product_id FROM product WHERE stock=0 AND status=1",
    'inner_join': "SELECT p.product_id,c.name,u.username FROM product p JOIN category c USING(category_id) JOIN user u ON p.seller_id=u.user_id WHERE p.product_id=1",
    'outer_join': "SELECT c.category_id FROM category c LEFT JOIN product p USING(category_id) WHERE p.product_id IS NULL ORDER BY c.category_id",
    'self_join': "SELECT c.category_id FROM category c JOIN category parent ON c.parent_id=parent.category_id WHERE parent.category_id=1 ORDER BY c.category_id",
    'aggregate_group_order': "SELECT a.user_id AS buyer_id,SUM(oi.quantity) AS units,SUM(oi.quantity*oi.unit_price) AS total FROM `order` o JOIN address a USING(address_id) JOIN order_item oi USING(order_id) WHERE o.status IN(1,2) GROUP BY a.user_id ORDER BY total DESC,a.user_id",
    'date_time': "SELECT DATE(order_time),YEAR(order_time),MONTH(order_time) FROM `order` WHERE order_id=12",
    'subquery': "SELECT product_id FROM product WHERE price>(SELECT AVG(price) FROM product) ORDER BY product_id",
    'correlated_subquery': "SELECT p.product_id FROM product p WHERE p.price>(SELECT AVG(other.price) FROM product other WHERE other.category_id=p.category_id) ORDER BY p.product_id",
    'union': "SELECT product_id FROM favorite WHERE user_id=2 UNION SELECT product_id FROM cart WHERE user_id=2 ORDER BY product_id",
    'intersect': "SELECT product_id FROM favorite WHERE user_id=2 INTERSECT SELECT product_id FROM cart WHERE user_id=2 ORDER BY product_id",
    'except': "SELECT product_id FROM favorite WHERE user_id=2 EXCEPT SELECT product_id FROM cart WHERE user_id=2 ORDER BY product_id",
    'multi_table_join': "SELECT o.order_id,COUNT(*) FROM `order` o JOIN address a USING(address_id) JOIN user u ON a.user_id=u.user_id JOIN order_item oi USING(order_id) JOIN product p USING(product_id) JOIN category c USING(category_id) JOIN payment pay ON o.order_id=pay.order_id WHERE u.username='user1' AND pay.status='success' GROUP BY o.order_id ORDER BY o.order_id",
    'division': "SELECT u.username FROM user u WHERE NOT EXISTS(SELECT 1 FROM product p WHERE p.category_id=2 AND NOT EXISTS(SELECT 1 FROM `order` o JOIN address a USING(address_id) JOIN order_item oi USING(order_id) WHERE a.user_id=u.user_id AND oi.product_id=p.product_id AND o.status IN(1,2))) ORDER BY u.user_id",
}
