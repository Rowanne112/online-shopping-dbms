-- Member B integrated 3NF contract, for review on a NEW database only.
-- Mirrors the current team schema; this creates a scratch copy, not a migration.
-- MySQL 8.0.31+; the creating account needs DDL/TRIGGER privileges.
CREATE DATABASE `member_b_normalized_review` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE `member_b_normalized_review`;
SET NAMES utf8mb4;

CREATE TABLE `user` (
    `user_id` int NOT NULL,
    `username` varchar(32) NOT NULL,
    `password` varchar(255) NOT NULL,
    `role` enum('user','admin') NOT NULL DEFAULT 'user',
    `phone` varchar(20) NOT NULL,
    `email` varchar(254) NULL,
    `status` tinyint NOT NULL DEFAULT 1,
    `register_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE `category` (
    `category_id` int NOT NULL,
    `parent_id` int NULL,
    `name` varchar(64) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE `product` (
    `product_id` int NOT NULL,
    `seller_id` int NOT NULL,
    `category_id` int NOT NULL,
    `sku` varchar(40) NOT NULL,
    `title` varchar(128) NOT NULL,
    `description` text NOT NULL,
    `specification` varchar(255) NOT NULL DEFAULT '',
    `price` decimal(10,2) NOT NULL,
    `stock` int NOT NULL DEFAULT 0,
    `status` tinyint NOT NULL DEFAULT 1,
    `post_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE `address` (
    `address_id` int NOT NULL,
    `user_id` int NOT NULL,
    `recipient` varchar(64) NOT NULL,
    `phone` varchar(20) NOT NULL,
    `region` varchar(128) NOT NULL,
    `street` varchar(255) NOT NULL,
    `postal_code` varchar(16) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE `order` (
    `order_id` int NOT NULL,
    `address_id` int NOT NULL,
    `status` tinyint NOT NULL DEFAULT 0,
    `order_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE `order_item` (
    `order_item_id` int NOT NULL,
    `order_id` int NOT NULL,
    `product_id` int NOT NULL,
    `quantity` int NOT NULL,
    `unit_price` decimal(10,2) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE `payment` (
    `payment_id` int NOT NULL,
    `order_id` int NOT NULL,
    `amount` decimal(12,2) NOT NULL,
    `method` enum('alipay','wechat','card') NOT NULL DEFAULT 'card',
    `status` enum('pending','success','failed') NOT NULL DEFAULT 'pending',
    `transaction_ref` varchar(64) NULL,
    `paid_time` datetime NULL
) ENGINE=InnoDB;

CREATE TABLE `favorite` (
    `user_id` int NOT NULL,
    `product_id` int NOT NULL,
    `fav_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE `cart` (
    `user_id` int NOT NULL,
    `product_id` int NOT NULL,
    `quantity` int NOT NULL DEFAULT 1,
    `add_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE `complaint` (
    `complaint_id` int NOT NULL,
    `order_item_id` int NOT NULL,
    `category` enum('not_as_described','not_delivered','damaged','other') NOT NULL,
    `reason` varchar(255) NOT NULL,
    `handle_advice` varchar(255) NULL,
    `handle_time` datetime NULL,
    `status` tinyint NOT NULL DEFAULT 0
) ENGINE=InnoDB;

CREATE TABLE `notice` (
    `notice_id` int NOT NULL,
    `publisher_id` int NOT NULL,
    `title` varchar(128) NOT NULL,
    `content` text NOT NULL,
    `publish_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

ALTER TABLE `user` ADD PRIMARY KEY (`user_id`);
ALTER TABLE `category` ADD PRIMARY KEY (`category_id`);
ALTER TABLE `product` ADD PRIMARY KEY (`product_id`);
ALTER TABLE `address` ADD PRIMARY KEY (`address_id`);
ALTER TABLE `order` ADD PRIMARY KEY (`order_id`);
ALTER TABLE `order_item` ADD PRIMARY KEY (`order_item_id`);
ALTER TABLE `payment` ADD PRIMARY KEY (`payment_id`);
ALTER TABLE `favorite` ADD PRIMARY KEY (`user_id`,`product_id`);
ALTER TABLE `cart` ADD PRIMARY KEY (`user_id`,`product_id`);
ALTER TABLE `complaint` ADD PRIMARY KEY (`complaint_id`);
ALTER TABLE `notice` ADD PRIMARY KEY (`notice_id`);
ALTER TABLE `user` MODIFY `user_id` INT NOT NULL AUTO_INCREMENT;
ALTER TABLE `user` ADD CONSTRAINT `uq_user_username` UNIQUE (`username`);
ALTER TABLE `user` ADD CONSTRAINT `uq_user_email` UNIQUE (`email`);
ALTER TABLE `category` MODIFY `category_id` INT NOT NULL AUTO_INCREMENT;
ALTER TABLE `category` ADD CONSTRAINT `uq_category_name` UNIQUE (`name`);
ALTER TABLE `product` MODIFY `product_id` INT NOT NULL AUTO_INCREMENT;
ALTER TABLE `product` ADD CONSTRAINT `uq_product_sku` UNIQUE (`sku`);
ALTER TABLE `address` MODIFY `address_id` INT NOT NULL AUTO_INCREMENT;
ALTER TABLE `order` MODIFY `order_id` INT NOT NULL AUTO_INCREMENT;
ALTER TABLE `order_item` MODIFY `order_item_id` INT NOT NULL AUTO_INCREMENT;
ALTER TABLE `order_item` ADD CONSTRAINT `uq_order_product` UNIQUE (`order_id`,`product_id`);
ALTER TABLE `payment` MODIFY `payment_id` INT NOT NULL AUTO_INCREMENT;
ALTER TABLE `payment` ADD CONSTRAINT `uq_payment_order` UNIQUE (`order_id`);
ALTER TABLE `payment` ADD CONSTRAINT `uq_payment_ref` UNIQUE (`transaction_ref`);
ALTER TABLE `complaint` MODIFY `complaint_id` INT NOT NULL AUTO_INCREMENT;
ALTER TABLE `notice` MODIFY `notice_id` INT NOT NULL AUTO_INCREMENT;
ALTER TABLE `category` ADD CONSTRAINT `fk_category_parent` FOREIGN KEY (`parent_id`) REFERENCES `category` (`category_id`);
ALTER TABLE `product` ADD CONSTRAINT `fk_product_seller` FOREIGN KEY (`seller_id`) REFERENCES `user` (`user_id`);
ALTER TABLE `product` ADD CONSTRAINT `fk_product_category` FOREIGN KEY (`category_id`) REFERENCES `category` (`category_id`);
ALTER TABLE `address` ADD CONSTRAINT `fk_address_user` FOREIGN KEY (`user_id`) REFERENCES `user` (`user_id`);
ALTER TABLE `order` ADD CONSTRAINT `fk_order_address` FOREIGN KEY (`address_id`) REFERENCES `address` (`address_id`);
ALTER TABLE `order_item` ADD CONSTRAINT `fk_order_item_order` FOREIGN KEY (`order_id`) REFERENCES `order` (`order_id`);
ALTER TABLE `order_item` ADD CONSTRAINT `fk_order_item_product` FOREIGN KEY (`product_id`) REFERENCES `product` (`product_id`);
ALTER TABLE `payment` ADD CONSTRAINT `fk_payment_order` FOREIGN KEY (`order_id`) REFERENCES `order` (`order_id`);
ALTER TABLE `favorite` ADD CONSTRAINT `fk_favorite_user` FOREIGN KEY (`user_id`) REFERENCES `user` (`user_id`) ON DELETE CASCADE;
ALTER TABLE `favorite` ADD CONSTRAINT `fk_favorite_product` FOREIGN KEY (`product_id`) REFERENCES `product` (`product_id`) ON DELETE CASCADE;
ALTER TABLE `cart` ADD CONSTRAINT `fk_cart_user` FOREIGN KEY (`user_id`) REFERENCES `user` (`user_id`) ON DELETE CASCADE;
ALTER TABLE `cart` ADD CONSTRAINT `fk_cart_product` FOREIGN KEY (`product_id`) REFERENCES `product` (`product_id`) ON DELETE CASCADE;
ALTER TABLE `complaint` ADD CONSTRAINT `fk_complaint_order_item` FOREIGN KEY (`order_item_id`) REFERENCES `order_item` (`order_item_id`);
ALTER TABLE `notice` ADD CONSTRAINT `fk_notice_publisher` FOREIGN KEY (`publisher_id`) REFERENCES `user` (`user_id`);
ALTER TABLE `user` ADD CONSTRAINT `ck_user_status` CHECK (status IN (0,1));
ALTER TABLE `product` ADD CONSTRAINT `ck_product_price` CHECK (price > 0);
ALTER TABLE `product` ADD CONSTRAINT `ck_product_stock` CHECK (stock >= 0);
ALTER TABLE `product` ADD CONSTRAINT `ck_product_status` CHECK (status IN (0,1));
ALTER TABLE `order` ADD CONSTRAINT `ck_order_status` CHECK (status IN (0,1,2,3));
ALTER TABLE `order_item` ADD CONSTRAINT `ck_order_item_quantity` CHECK (quantity BETWEEN 1 AND 9999);
ALTER TABLE `order_item` ADD CONSTRAINT `ck_order_item_price` CHECK (unit_price > 0);
ALTER TABLE `payment` ADD CONSTRAINT `ck_payment_amount` CHECK (amount > 0);
ALTER TABLE `payment` ADD CONSTRAINT `ck_payment_success` CHECK ((status='success' AND paid_time IS NOT NULL AND transaction_ref IS NOT NULL) OR (status<>'success' AND paid_time IS NULL));
ALTER TABLE `cart` ADD CONSTRAINT `ck_cart_quantity` CHECK (quantity BETWEEN 1 AND 9999);
ALTER TABLE `complaint` ADD CONSTRAINT `ck_complaint_status` CHECK (status IN (0,1));
ALTER TABLE `complaint` ADD CONSTRAINT `ck_complaint_handling` CHECK ((status=0 AND handle_time IS NULL) OR (status=1 AND handle_time IS NOT NULL AND handle_advice IS NOT NULL));
CREATE INDEX `idx_product_category_status_price` ON `product` (`category_id`,`status`,`price`);
CREATE INDEX `idx_product_status_time` ON `product` (`status`,`post_time`);
CREATE INDEX `idx_product_title` ON `product` (`title`);
CREATE INDEX `idx_order_address_time` ON `order` (`address_id`,`order_time`);
CREATE INDEX `idx_order_status_time` ON `order` (`status`,`order_time`);
CREATE INDEX `idx_payment_status_time` ON `payment` (`status`,`paid_time`);
CREATE INDEX `idx_notice_time` ON `notice` (`publish_time`);

CREATE VIEW `v_product_browse` AS
SELECT p.product_id,p.seller_id,p.category_id,p.sku,p.title,p.description,
       p.specification,p.price,p.stock,p.status,p.post_time,
       c.name AS category_name,u.username AS seller
FROM product p JOIN category c ON p.category_id=c.category_id
JOIN `user` u ON p.seller_id=u.user_id;

CREATE VIEW `v_order_summary` AS
SELECT o.order_id,a.user_id AS buyer_id,o.address_id,o.status,o.order_time,
       COUNT(oi.order_item_id) AS line_count,
       COALESCE(SUM(oi.quantity*oi.unit_price),0.00) AS amount
FROM `order` o JOIN address a ON a.address_id=o.address_id
LEFT JOIN order_item oi ON oi.order_id=o.order_id
GROUP BY o.order_id,a.user_id,o.address_id,o.status,o.order_time;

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
