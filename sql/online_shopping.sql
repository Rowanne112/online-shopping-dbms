-- Online Shopping Platform: Member C database deliverable.
-- MySQL 8.0.31+ (enforced CHECK constraints and native set operations), InnoDB, utf8mb4.
-- Run on a NEW database. This script never drops existing data.
-- Do not use mysql --force: an existing table must stop the import.
-- The legacy campus_trade.sql is reference material, not a prerequisite.
CREATE DATABASE IF NOT EXISTS online_shopping
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE online_shopping;
SET NAMES utf8mb4;

CREATE TABLE `user` (
    user_id INT NOT NULL,
    username VARCHAR(32) NOT NULL,
    password VARCHAR(255) NOT NULL COMMENT 'PHP password_hash output; never MD5 or plaintext',
    role ENUM('user','admin') NOT NULL DEFAULT 'user',
    phone VARCHAR(20) NOT NULL,
    email VARCHAR(254) NULL,
    status TINYINT NOT NULL DEFAULT 1 COMMENT '1 active, 0 frozen',
    register_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB COMMENT='Registered customers and administrators';

CREATE TABLE category (
    category_id INT NOT NULL,
    parent_id INT NULL,
    name VARCHAR(64) NOT NULL
) ENGINE=InnoDB COMMENT='Product categories with optional parent category';

CREATE TABLE product (
    product_id INT NOT NULL,
    seller_id INT NOT NULL,
    category_id INT NOT NULL,
    sku VARCHAR(40) NOT NULL,
    title VARCHAR(128) NOT NULL,
    description TEXT NOT NULL,
    specification VARCHAR(255) NOT NULL DEFAULT '',
    price DECIMAL(10,2) NOT NULL,
    stock INT NOT NULL DEFAULT 0,
    status TINYINT NOT NULL DEFAULT 1 COMMENT '1 listed, 0 unlisted',
    post_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB COMMENT='Products; current stock is available inventory';

CREATE TABLE address (
    address_id INT NOT NULL,
    user_id INT NOT NULL,
    recipient VARCHAR(64) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    region VARCHAR(128) NOT NULL,
    street VARCHAR(255) NOT NULL,
    postal_code VARCHAR(16) NOT NULL
) ENGINE=InnoDB COMMENT='Customer shipping addresses; used addresses must be retained';

CREATE TABLE `order` (
    order_id INT NOT NULL,
    address_id INT NOT NULL,
    status TINYINT NOT NULL DEFAULT 0 COMMENT '0 pending, 1 paid, 2 completed, 3 cancelled',
    order_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB COMMENT='Order headers; totals are derived from order_item';

CREATE TABLE order_item (
    order_item_id INT NOT NULL,
    order_id INT NOT NULL,
    product_id INT NOT NULL,
    quantity INT NOT NULL,
    unit_price DECIMAL(10,2) NOT NULL COMMENT 'Immutable price snapshot at checkout'
) ENGINE=InnoDB COMMENT='Association between orders and products; supports multiple products';

CREATE TABLE payment (
    payment_id INT NOT NULL,
    order_id INT NOT NULL,
    amount DECIMAL(12,2) NOT NULL,
    method ENUM('alipay','wechat','card') NOT NULL DEFAULT 'card',
    status ENUM('pending','success','failed') NOT NULL DEFAULT 'pending',
    transaction_ref VARCHAR(64) NULL,
    paid_time DATETIME NULL
) ENGINE=InnoDB COMMENT='Order to Payment is 1:0..1; simulated payments only';

CREATE TABLE favorite (
    user_id INT NOT NULL,
    product_id INT NOT NULL,
    fav_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB COMMENT='Customer product favorites';

CREATE TABLE cart (
    user_id INT NOT NULL,
    product_id INT NOT NULL,
    quantity INT NOT NULL DEFAULT 1,
    add_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB COMMENT='Customer shopping cart lines';

CREATE TABLE complaint (
    complaint_id INT NOT NULL,
    order_item_id INT NOT NULL,
    category ENUM('not_as_described','not_delivered','damaged','other') NOT NULL,
    reason VARCHAR(255) NOT NULL,
    handle_advice VARCHAR(255) NULL,
    handle_time DATETIME NULL,
    status TINYINT NOT NULL DEFAULT 0 COMMENT '0 pending, 1 handled'
) ENGINE=InnoDB COMMENT='Buyer complaint about a specific order line';

CREATE TABLE notice (
    notice_id INT NOT NULL,
    publisher_id INT NOT NULL,
    title VARCHAR(128) NOT NULL,
    content TEXT NOT NULL,
    publish_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB COMMENT='Platform announcements';

-- Adopted Member B 3NF contract: buyer identity is derived through Address;
-- complaint ownership follows Order Item -> Order -> Address -> User.
-- Request-level authorization remains application work (see docs/member-c/handoff.md).

-- Phase 2: add all primary keys with ALTER TABLE, as required by the rubric.
ALTER TABLE `user` ADD PRIMARY KEY (user_id);
ALTER TABLE category ADD PRIMARY KEY (category_id);
ALTER TABLE product ADD PRIMARY KEY (product_id);
ALTER TABLE address ADD PRIMARY KEY (address_id);
ALTER TABLE `order` ADD PRIMARY KEY (order_id);
ALTER TABLE order_item ADD PRIMARY KEY (order_item_id);
ALTER TABLE payment ADD PRIMARY KEY (payment_id);
ALTER TABLE favorite ADD PRIMARY KEY (user_id,product_id);
ALTER TABLE cart ADD PRIMARY KEY (user_id,product_id);
ALTER TABLE complaint ADD PRIMARY KEY (complaint_id);
ALTER TABLE notice ADD PRIMARY KEY (notice_id);

-- Phase 3: enable generated IDs only AFTER their supporting keys exist.
ALTER TABLE `user` MODIFY user_id INT NOT NULL AUTO_INCREMENT;
ALTER TABLE category MODIFY category_id INT NOT NULL AUTO_INCREMENT;
ALTER TABLE product MODIFY product_id INT NOT NULL AUTO_INCREMENT;
ALTER TABLE address MODIFY address_id INT NOT NULL AUTO_INCREMENT;
ALTER TABLE `order` MODIFY order_id INT NOT NULL AUTO_INCREMENT;
ALTER TABLE order_item MODIFY order_item_id INT NOT NULL AUTO_INCREMENT;
ALTER TABLE payment MODIFY payment_id INT NOT NULL AUTO_INCREMENT;
ALTER TABLE complaint MODIFY complaint_id INT NOT NULL AUTO_INCREMENT;
ALTER TABLE notice MODIFY notice_id INT NOT NULL AUTO_INCREMENT;

-- Phase 4: explicit unique/foreign keys and domain constraints.
ALTER TABLE `user`
    ADD CONSTRAINT uq_user_username UNIQUE (username),
    ADD CONSTRAINT uq_user_email UNIQUE (email),
    ADD CONSTRAINT ck_user_status CHECK (status IN (0,1));
ALTER TABLE category
    ADD CONSTRAINT uq_category_name UNIQUE (name),
    ADD CONSTRAINT fk_category_parent FOREIGN KEY (parent_id) REFERENCES category(category_id);
ALTER TABLE product
    ADD CONSTRAINT uq_product_sku UNIQUE (sku),
    ADD CONSTRAINT fk_product_seller FOREIGN KEY (seller_id) REFERENCES `user`(user_id),
    ADD CONSTRAINT fk_product_category FOREIGN KEY (category_id) REFERENCES category(category_id),
    ADD CONSTRAINT ck_product_price CHECK (price > 0),
    ADD CONSTRAINT ck_product_stock CHECK (stock >= 0),
    ADD CONSTRAINT ck_product_status CHECK (status IN (0,1));
ALTER TABLE address
    ADD CONSTRAINT fk_address_user FOREIGN KEY (user_id) REFERENCES `user`(user_id);
ALTER TABLE `order`
    ADD CONSTRAINT fk_order_address FOREIGN KEY (address_id) REFERENCES address(address_id),
    ADD CONSTRAINT ck_order_status CHECK (status IN (0,1,2,3));
ALTER TABLE order_item
    ADD CONSTRAINT uq_order_product UNIQUE (order_id,product_id),
    ADD CONSTRAINT fk_order_item_order FOREIGN KEY (order_id) REFERENCES `order`(order_id),
    ADD CONSTRAINT fk_order_item_product FOREIGN KEY (product_id) REFERENCES product(product_id),
    ADD CONSTRAINT ck_order_item_quantity CHECK (quantity BETWEEN 1 AND 9999),
    ADD CONSTRAINT ck_order_item_price CHECK (unit_price > 0);
ALTER TABLE payment
    ADD CONSTRAINT uq_payment_order UNIQUE (order_id),
    ADD CONSTRAINT uq_payment_ref UNIQUE (transaction_ref),
    ADD CONSTRAINT fk_payment_order FOREIGN KEY (order_id) REFERENCES `order`(order_id),
    ADD CONSTRAINT ck_payment_amount CHECK (amount > 0),
    ADD CONSTRAINT ck_payment_success CHECK (
        (status='success' AND paid_time IS NOT NULL AND transaction_ref IS NOT NULL)
        OR (status<>'success' AND paid_time IS NULL));
ALTER TABLE favorite
    ADD CONSTRAINT fk_favorite_user FOREIGN KEY (user_id) REFERENCES `user`(user_id) ON DELETE CASCADE,
    ADD CONSTRAINT fk_favorite_product FOREIGN KEY (product_id) REFERENCES product(product_id) ON DELETE CASCADE;
ALTER TABLE cart
    ADD CONSTRAINT fk_cart_user FOREIGN KEY (user_id) REFERENCES `user`(user_id) ON DELETE CASCADE,
    ADD CONSTRAINT fk_cart_product FOREIGN KEY (product_id) REFERENCES product(product_id) ON DELETE CASCADE,
    ADD CONSTRAINT ck_cart_quantity CHECK (quantity BETWEEN 1 AND 9999);
ALTER TABLE complaint
    ADD CONSTRAINT fk_complaint_order_item FOREIGN KEY (order_item_id)
        REFERENCES order_item(order_item_id),
    ADD CONSTRAINT ck_complaint_status CHECK (status IN (0,1)),
    ADD CONSTRAINT ck_complaint_handling CHECK (
        (status=0 AND handle_time IS NULL) OR
        (status=1 AND handle_time IS NOT NULL AND handle_advice IS NOT NULL));
ALTER TABLE notice
    ADD CONSTRAINT fk_notice_publisher FOREIGN KEY (publisher_id) REFERENCES `user`(user_id);

-- Non-key indexes for actual filtering, ordering and reporting paths.
CREATE INDEX idx_product_category_status_price ON product(category_id,status,price);
CREATE INDEX idx_product_status_time ON product(status,post_time);
CREATE INDEX idx_product_title ON product(title);
CREATE INDEX idx_order_address_time ON `order`(address_id,order_time);
CREATE INDEX idx_order_status_time ON `order`(status,order_time);
CREATE INDEX idx_payment_status_time ON payment(status,paid_time);
CREATE INDEX idx_notice_time ON notice(publish_time);

CREATE VIEW v_product_browse AS
SELECT p.product_id,p.seller_id,p.category_id,p.sku,p.title,p.description,
       p.specification,p.price,p.stock,p.status,p.post_time,
       c.name AS category_name,u.username AS seller
FROM product p JOIN category c ON p.category_id=c.category_id
JOIN `user` u ON p.seller_id=u.user_id;

CREATE VIEW v_order_summary AS
SELECT o.order_id,a.user_id AS buyer_id,o.address_id,o.status,o.order_time,
       COUNT(oi.order_item_id) AS line_count,
       COALESCE(SUM(oi.quantity*oi.unit_price),0.00) AS amount
FROM `order` o JOIN address a ON a.address_id=o.address_id
LEFT JOIN order_item oi ON oi.order_id=o.order_id
GROUP BY o.order_id,a.user_id,o.address_id,o.status,o.order_time;

-- Member B trigger with user-approved byte-exact string comparisons.
-- The utf8mb4_unicode_ci collation otherwise permits case/accent/space-only edits.
DELIMITER //
CREATE TRIGGER `trg_address_immutable` BEFORE UPDATE ON `address`
FOR EACH ROW
BEGIN
    IF NOT ((NEW.`address_id` <=> OLD.`address_id`)
        AND (NEW.`user_id` <=> OLD.`user_id`)
        AND (CAST(NEW.`recipient` AS BINARY) <=> CAST(OLD.`recipient` AS BINARY))
        AND (CAST(NEW.`phone` AS BINARY) <=> CAST(OLD.`phone` AS BINARY))
        AND (CAST(NEW.`region` AS BINARY) <=> CAST(OLD.`region` AS BINARY))
        AND (CAST(NEW.`street` AS BINARY) <=> CAST(OLD.`street` AS BINARY))
        AND (CAST(NEW.`postal_code` AS BINARY) <=> CAST(OLD.`postal_code` AS BINARY))) THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Address rows are immutable; insert a new address.';
    END IF;
END//
DELIMITER ;

-- DEMO DATA ONLY: public course accounts; do not import into a deployed service.
-- The PHP module permits these seeded hashes only when APP_ENV=demo.
-- Deterministic fictional demonstration data (not real customer data).
-- Hash values below are generated by PHP password_hash, not SQL MD5.
START TRANSACTION;
-- admin: admin123; user1..user10: u1pass123; frozen: Frozen123! (disabled).
INSERT INTO `user`(user_id,username,password,role,phone,email,status,register_time) VALUES
(1,'admin','$2y$12$wmugYJnL4dNR/h2lWjj0We33eP1whAbbrKGPeU0RMLcikaLiHB2Rm','admin','13800000001','admin@example.com',1,'2026-10-01 09:00:00'),
(2,'user1','$2y$12$9LDYQLhRYfLFTtYP5.WDJONwGei7vEMcKAqxQZiGxdAjBtmgdCnaW','user','13800000002','user1@example.com',1,'2026-10-02 09:00:00'),
(3,'user2','$2y$12$9LDYQLhRYfLFTtYP5.WDJONwGei7vEMcKAqxQZiGxdAjBtmgdCnaW','user','13800000003','user2@example.com',1,'2026-10-03 09:00:00'),
(4,'user3','$2y$12$9LDYQLhRYfLFTtYP5.WDJONwGei7vEMcKAqxQZiGxdAjBtmgdCnaW','user','13800000004','user3@example.com',1,'2026-10-04 09:00:00'),
(5,'user4','$2y$12$9LDYQLhRYfLFTtYP5.WDJONwGei7vEMcKAqxQZiGxdAjBtmgdCnaW','user','13800000005','user4@example.com',1,'2026-10-05 09:00:00'),
(6,'user5','$2y$12$9LDYQLhRYfLFTtYP5.WDJONwGei7vEMcKAqxQZiGxdAjBtmgdCnaW','user','13800000006','user5@example.com',1,'2026-10-06 09:00:00'),
(7,'user6','$2y$12$9LDYQLhRYfLFTtYP5.WDJONwGei7vEMcKAqxQZiGxdAjBtmgdCnaW','user','13800000007','user6@example.com',1,'2026-10-07 09:00:00'),
(8,'user7','$2y$12$9LDYQLhRYfLFTtYP5.WDJONwGei7vEMcKAqxQZiGxdAjBtmgdCnaW','user','13800000008','user7@example.com',1,'2026-10-08 09:00:00'),
(9,'user8','$2y$12$9LDYQLhRYfLFTtYP5.WDJONwGei7vEMcKAqxQZiGxdAjBtmgdCnaW','user','13800000009','user8@example.com',1,'2026-10-09 09:00:00'),
(10,'user9','$2y$12$9LDYQLhRYfLFTtYP5.WDJONwGei7vEMcKAqxQZiGxdAjBtmgdCnaW','user','13800000010','user9@example.com',1,'2026-10-10 09:00:00'),
(11,'user10','$2y$12$9LDYQLhRYfLFTtYP5.WDJONwGei7vEMcKAqxQZiGxdAjBtmgdCnaW','user','13800000011',NULL,1,'2026-10-11 09:00:00'),
(12,'frozen','$2y$12$vpg1NNxGXF2cLnCTOgzfqOa5enHJ5ijf3fjKxN46vyYOQP1R3tmQG','user','13800000012','frozen@example.com',0,'2026-10-12 09:00:00');

INSERT INTO category(category_id,parent_id,name) VALUES
(1,NULL,'Electronics'),(2,1,'Accessories'),(3,1,'Computers'),
(4,NULL,'Home'),(5,4,'Kitchen'),(6,NULL,'Books'),(7,NULL,'Sports'),
(8,NULL,'Clothing'),(9,NULL,'Stationery'),(10,NULL,'Travel');

INSERT INTO product(product_id,seller_id,category_id,sku,title,description,specification,price,stock,status,post_time) VALUES
(1,1,2,'ACC-001','Wireless Mouse','Compact wireless mouse.','Black, USB receiver',99.90,50,1,'2026-10-01 09:00:00'),
(2,1,2,'ACC-002','USB-C Cable','Durable charging cable.','White, 1 meter',49.90,100,1,'2026-10-02 09:00:00'),
(3,1,2,'ACC-003','Laptop Stand','Adjustable aluminum stand.','Silver',129.00,30,1,'2026-10-03 09:00:00'),
(4,1,3,'COM-001','Notebook Computer','Portable study computer.','16 GB RAM, 512 GB SSD',3999.00,12,1,'2026-10-04 09:00:00'),
(5,1,4,'HOM-001','Desk Lamp','LED lamp for reading.','Three brightness levels',89.00,40,1,'2026-10-05 09:00:00'),
(6,1,5,'KIT-001','Travel Mug','Reusable insulated mug.','450 ml',59.00,60,1,'2026-10-06 09:00:00'),
(7,1,6,'BOK-001','Database Workbook','Practice exercises for SQL.','English edition',68.00,25,1,'2026-10-07 09:00:00'),
(8,1,7,'SPT-001','Yoga Mat','Non-slip exercise mat.','Blue, 6 mm',79.00,0,1,'2026-10-08 09:00:00'),
(9,1,8,'CLO-001','Cotton T-Shirt','Everyday cotton shirt.','Medium, navy',39.00,35,1,'2026-10-09 09:00:00'),
(10,1,9,'STA-001','Notebook Set','Three ruled notebooks.','A5, 80 pages each',24.00,80,1,'2026-10-10 09:00:00'),
(11,1,4,'HOM-002','Storage Box','Foldable storage box.','Gray, 20 liters',29.00,45,1,'2026-10-11 09:00:00'),
(12,1,7,'SPT-002','Skipping Rope','Adjustable skipping rope.','Black, 3 meters',19.00,20,0,'2026-10-12 09:00:00');

INSERT INTO address(address_id,user_id,recipient,phone,region,street,postal_code) VALUES
(1,2,'Alex Demo','13800000002','Shenzhen, Guangdong','1 Example Road','518000'),
(2,2,'Alex Demo','13800000002','Shenzhen, Guangdong','2 Example Road','518000'),
(3,3,'Blair Demo','13800000003','Guangzhou, Guangdong','3 Example Road','510000'),
(4,4,'Casey Demo','13800000004','Shenzhen, Guangdong','4 Example Road','518000'),
(5,5,'Drew Demo','13800000005','Shanghai','5 Example Road','200000'),
(6,6,'Eden Demo','13800000006','Beijing','6 Example Road','100000'),
(7,7,'Frankie Demo','13800000007','Chengdu, Sichuan','7 Example Road','610000'),
(8,8,'Gray Demo','13800000008','Hangzhou, Zhejiang','8 Example Road','310000'),
(9,9,'Harper Demo','13800000009','Nanjing, Jiangsu','9 Example Road','210000'),
(10,10,'Indigo Demo','13800000010','Suzhou, Jiangsu','10 Example Road','215000'),
(11,11,'Jules Demo','13800000011','Wuhan, Hubei','11 Example Road','430000');

INSERT INTO `order`(order_id,address_id,status,order_time) VALUES
(1,1,2,'2026-11-01 10:00:00'),(2,2,1,'2026-11-03 10:00:00'),
(3,3,2,'2026-11-05 10:00:00'),(4,4,1,'2026-11-07 10:00:00'),
(5,5,0,'2026-11-09 10:00:00'),(6,6,3,'2026-11-11 10:00:00'),
(7,7,2,'2026-11-13 10:00:00'),(8,8,1,'2026-11-15 10:00:00'),
(9,9,2,'2026-11-17 10:00:00'),(10,10,0,'2026-11-19 10:00:00'),
(11,3,2,'2026-11-21 10:00:00'),(12,4,2,'2026-12-01 10:00:00');

INSERT INTO order_item(order_item_id,order_id,product_id,quantity,unit_price) VALUES
(1,1,1,1,99.90),(2,1,2,1,49.90),
(3,2,3,1,129.00),(4,2,10,2,24.00),
(5,3,4,1,3999.00),(6,3,5,1,89.00),
(7,4,6,2,59.00),(8,4,7,1,68.00),
(9,5,1,1,99.90),(10,5,9,2,39.00),
(11,6,3,1,129.00),(12,6,10,1,24.00),
(13,7,5,1,89.00),(14,7,11,2,29.00),
(15,8,2,2,49.90),(16,8,6,1,59.00),
(17,9,7,1,68.00),(18,9,9,1,39.00),
(19,10,10,3,24.00),(20,10,11,1,29.00),
(21,11,1,1,95.00),(22,11,7,1,68.00),
(23,12,6,1,59.00),(24,12,9,1,39.00);

-- Exact seed totals are derived from the immutable order-line prices.
INSERT INTO payment(order_id,amount,method,status,transaction_ref,paid_time)
SELECT order_id,amount,
    CASE MOD(order_id,3) WHEN 0 THEN 'alipay' WHEN 1 THEN 'card' ELSE 'wechat' END,
    CASE status WHEN 0 THEN 'pending' WHEN 3 THEN 'failed' ELSE 'success' END,
    CASE WHEN status IN (1,2) THEN CONCAT('DEMO-',LPAD(order_id,6,'0')) ELSE NULL END,
    CASE WHEN status IN (1,2) THEN DATE_ADD(order_time,INTERVAL 5 MINUTE) ELSE NULL END
FROM v_order_summary ORDER BY order_id;

INSERT INTO favorite(user_id,product_id) VALUES
(2,1),(2,2),(3,1),(3,4),(4,6),(5,7),(6,9),(7,10),(8,11),(9,5),(10,3),(11,2);
INSERT INTO cart(user_id,product_id,quantity) VALUES
(2,1,1),(2,3,2),(3,2,1),(4,5,1),(5,6,3),(6,7,1),
(7,9,2),(8,10,1),(9,11,2),(10,1,1),(11,6,1),(11,7,2);

INSERT INTO complaint(order_item_id,category,reason,handle_advice,handle_time,status) VALUES
(1,'damaged','The package was dented.','Replacement arranged.','2026-11-04 12:00:00',1),
(2,'not_as_described','Cable color differs from the description.',NULL,NULL,0),
(5,'other','Please provide an invoice.','Invoice sent.','2026-11-08 12:00:00',1),
(6,'damaged','Lamp cover arrived cracked.',NULL,NULL,0),
(13,'not_as_described','Brightness differs from the description.',NULL,NULL,0),
(14,'damaged','Storage box has a torn corner.',NULL,NULL,0),
(17,'other','A page is missing.','Replacement arranged.','2026-11-20 12:00:00',1),
(18,'not_as_described','The shirt size differs.',NULL,NULL,0),
(21,'other','Please explain the warranty.',NULL,NULL,0),
(23,'damaged','Mug lid was damaged.',NULL,NULL,0);

INSERT INTO notice(publisher_id,title,content,publish_time) VALUES
(1,'Welcome','Welcome to the Online Shopping Platform.','2026-11-01 08:00:00'),
(1,'Account Safety','Keep your password private.','2026-11-02 08:00:00'),
(1,'Shipping Addresses','Check your shipping address before checkout.','2026-11-03 08:00:00'),
(1,'Payment Demo','All payments in this course project are simulated.','2026-11-04 08:00:00'),
(1,'Product Availability','A listed product may temporarily be out of stock.','2026-11-05 08:00:00'),
(1,'Shopping Cart','Your cart does not reserve inventory.','2026-11-06 08:00:00'),
(1,'Favorites','Save products for later using favorites.','2026-11-07 08:00:00'),
(1,'Order History','Historical order prices are retained.','2026-11-08 08:00:00'),
(1,'Customer Support','Report issues against the relevant order line.','2026-11-09 08:00:00'),
(1,'Demo Data','All customer information is fictional.','2026-11-10 08:00:00');
COMMIT;
