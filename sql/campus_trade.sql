-- ============================================================
-- 校园二手物品转让平台 数据库脚本
-- 课程：数据库系统    实验：Database Design LAB
-- 选题：校园二手物品转让平台
-- 实体(8): 用户、物品类别、物品、订单、投诉、收藏、购物车、公告
-- 联系(7): 发布、购买、归属、收藏、加购、投诉、公告发布
-- 包含：视图1、索引1(非主键非外键)、触发器1、存储过程1
-- ============================================================
CREATE DATABASE IF NOT EXISTS campus_trade
  DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
USE campus_trade;

-- ---------- 1. 用户表（实体：用户，含普通用户与管理员） ----------
CREATE TABLE user (
    user_id     INT PRIMARY KEY AUTO_INCREMENT COMMENT '用户ID',
    username    VARCHAR(32)  NOT NULL UNIQUE COMMENT '用户名',
    password    VARCHAR(64)  NOT NULL COMMENT '密码(散列存储)',
    role        ENUM('user','admin') NOT NULL DEFAULT 'user' COMMENT '角色',
    phone       VARCHAR(20)  NOT NULL COMMENT '联系电话',
    email       VARCHAR(64)  NULL COMMENT '邮箱',
    status      TINYINT NOT NULL DEFAULT 1 COMMENT '1正常 0冻结(违规处理)',
    register_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) COMMENT='用户实体';

-- ---------- 2. 物品类别表（实体：物品类别） ----------
CREATE TABLE category (
    category_id INT PRIMARY KEY AUTO_INCREMENT COMMENT '类别ID',
    name        VARCHAR(32) NOT NULL COMMENT '类别名称'
) COMMENT='物品类别实体';

-- ---------- 3. 物品表（实体：物品） ----------
CREATE TABLE item (
    item_id     INT PRIMARY KEY AUTO_INCREMENT COMMENT '物品ID',
    seller_id   INT NOT NULL COMMENT '发布者(外键)',
    category_id INT NOT NULL COMMENT '所属类别(外键)',
    title       VARCHAR(64) NOT NULL COMMENT '物品名称',
    buy_year    YEAR        NULL COMMENT '购买年份',
    `condition` ENUM('全新','九成新','八成新','有明显使用痕迹') NOT NULL COMMENT '新旧程度',
    price       DECIMAL(10,2) NOT NULL COMMENT '转让价格',
    location    VARCHAR(64) NOT NULL COMMENT '交易位置',
    status      TINYINT NOT NULL DEFAULT 1 COMMENT '1在售 2已售 0下架(违规)',
    post_time   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '发布时间',
    CONSTRAINT fk_item_seller   FOREIGN KEY (seller_id)   REFERENCES user(user_id),
    CONSTRAINT fk_item_category FOREIGN KEY (category_id) REFERENCES category(category_id),
    CHECK (price > 0)
) COMMENT='物品实体';

-- ---------- 4. 订单表（实体：订单） ----------
CREATE TABLE `order` (
    order_id    INT PRIMARY KEY AUTO_INCREMENT COMMENT '订单ID',
    buyer_id    INT NOT NULL COMMENT '买家(外键)',
    item_id     INT NOT NULL UNIQUE COMMENT '被购物品(外键,一单一品)',
    amount      DECIMAL(10,2) NOT NULL COMMENT '成交金额',
    pay_method  ENUM('alipay','wechat','card') NOT NULL DEFAULT 'alipay' COMMENT '模拟支付方式',
    status      TINYINT NOT NULL DEFAULT 0 COMMENT '0待付款 1已付款 2已完成 3已取消',
    order_time  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '下单时间',
    CONSTRAINT fk_order_buyer FOREIGN KEY (buyer_id) REFERENCES user(user_id),
    CONSTRAINT fk_order_item  FOREIGN KEY (item_id)  REFERENCES item(item_id)
) COMMENT='订单实体';

-- ---------- 5. 投诉表（实体：投诉） ----------
CREATE TABLE complaint (
    complaint_id   INT PRIMARY KEY AUTO_INCREMENT COMMENT '投诉ID',
    order_id       INT NOT NULL COMMENT '相关订单(外键)',
    complainant_id INT NOT NULL COMMENT '投诉人(外键)',
    category      ENUM('商品不符','卖家不发货','恶意交易','其他') NOT NULL COMMENT '投诉类别',
    reason        VARCHAR(255) NOT NULL COMMENT '投诉原因',
    handle_advice VARCHAR(255) NULL COMMENT '管理员处理意见',
    handle_time   DATETIME NULL COMMENT '处理时间',
    status        TINYINT NOT NULL DEFAULT 0 COMMENT '0待处理 1已处理',
    CONSTRAINT fk_cplt_order  FOREIGN KEY (order_id)       REFERENCES `order`(order_id),
    CONSTRAINT fk_cplt_user   FOREIGN KEY (complainant_id) REFERENCES user(user_id)
) COMMENT='投诉实体';

-- ---------- 6. 收藏表（实体：收藏，用户-物品 M:N） ----------
CREATE TABLE favorite (
    user_id  INT NOT NULL COMMENT '收藏用户(外键)',
    item_id  INT NOT NULL COMMENT '收藏物品(外键)',
    fav_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '收藏时间',
    PRIMARY KEY (user_id, item_id),
    CONSTRAINT fk_fav_user FOREIGN KEY (user_id) REFERENCES user(user_id),
    CONSTRAINT fk_fav_item FOREIGN KEY (item_id) REFERENCES item(item_id)
) COMMENT='收藏实体(用户与物品联系的物化)';

-- ---------- 7. 购物车表（实体：购物车，用户-物品 M:N） ----------
CREATE TABLE cart (
    user_id   INT NOT NULL COMMENT '用户(外键)',
    item_id   INT NOT NULL COMMENT '物品(外键)',
    quantity  INT NOT NULL DEFAULT 1 COMMENT '数量',
    add_time  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '加入时间',
    PRIMARY KEY (user_id, item_id),
    CONSTRAINT fk_cart_user FOREIGN KEY (user_id) REFERENCES user(user_id),
    CONSTRAINT fk_cart_item FOREIGN KEY (item_id) REFERENCES item(item_id)
) COMMENT='购物车实体';

-- ---------- 8. 公告表（实体：公告，管理员发布） ----------
CREATE TABLE notice (
    notice_id   INT PRIMARY KEY AUTO_INCREMENT COMMENT '公告ID',
    publisher_id INT NOT NULL COMMENT '发布管理员(外键)',
    title       VARCHAR(64) NOT NULL COMMENT '标题',
    content     TEXT NOT NULL COMMENT '内容',
    publish_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '发布时间',
    CONSTRAINT fk_notice_admin FOREIGN KEY (publisher_id) REFERENCES user(user_id)
) COMMENT='公告实体';

-- ---------- 索引（非主键、非外键） ----------
-- 在物品标题上建普通索引，加速关键词浏览查询
CREATE INDEX idx_item_title ON item(title);

-- ---------- 视图 ----------
-- 浏览视图：将物品与卖家、类别名称连接，供前台浏览页直接查询
CREATE VIEW v_item_browse AS
SELECT i.item_id, i.title, c.name AS category_name, u.username AS seller,
       i.`condition`, i.price, i.location, i.status, i.post_time
FROM item i
JOIN category c ON i.category_id = c.category_id
JOIN user u     ON i.seller_id  = u.user_id;

-- ---------- 触发器 ----------
-- 下单后自动将物品状态改为"已售"(2)，保证订单与物品状态一致
DELIMITER //
CREATE TRIGGER trg_order_after_insert
AFTER INSERT ON `order`
FOR EACH ROW
BEGIN
    UPDATE item SET status = 2 WHERE item_id = NEW.item_id;
END//
DELIMITER ;

-- ---------- 存储过程 ----------
-- 处理投诉：写入处理意见、更新状态，并对三次以上违规的卖家冻结账号
DELIMITER //
CREATE PROCEDURE sp_handle_complaint(
    IN p_complaint_id INT,
    IN p_advice VARCHAR(255)
)
BEGIN
    DECLARE v_seller_id INT;
    DECLARE v_violations INT;
    -- 标记投诉已处理
    UPDATE complaint
    SET handle_advice = p_advice, handle_time = NOW(), status = 1
    WHERE complaint_id = p_complaint_id;
    -- 找到被投诉订单的卖家
    SELECT i.seller_id INTO v_seller_id
    FROM complaint c
    JOIN `order` o ON c.order_id = o.order_id
    JOIN item i    ON o.item_id  = i.item_id
    WHERE c.complaint_id = p_complaint_id;
    -- 统计该卖家被有效投诉次数
    SELECT COUNT(*) INTO v_violations
    FROM complaint c
    JOIN `order` o ON c.order_id = o.order_id
    JOIN item i    ON o.item_id  = i.item_id
    WHERE i.seller_id = v_seller_id AND c.status = 1;
    -- 3 次及以上违规 -> 冻结账号
    IF v_violations >= 3 THEN
        UPDATE user SET status = 0 WHERE user_id = v_seller_id;
    END IF;
END//
DELIMITER ;

-- ---------- 基础测试数据 ----------
INSERT INTO user (username, password, role, phone, email) VALUES
('admin',   MD5('admin123'), 'admin', '13800000001', 'admin@example.edu'),
('user1', MD5('u1pass123'), 'user',  '13800000002', 'user1@example.edu'),
('user2',MD5('u2pass123'), 'user',  '13800000003', 'user2@example.edu'),
('user3',  MD5('u3pass123'), 'user',  '13800000004', NULL),
('user4',    MD5('u4pass123'), 'user',  '13800000005', 'user4@example.edu');

INSERT INTO category (name) VALUES
('数码电子'), ('图书教材'), ('生活用品'), ('运动户外'), ('服饰鞋包');

INSERT INTO item (seller_id, category_id, title, buy_year, `condition`, price, location) VALUES
(2, 1, 'iPhone 13 128G 星光色', 2022, '九成新', 2800.00, '粤海校区学生宿舍区'),
(2, 2, '高等数学 同济第七版 上下册', 2025, '八成新', 25.00,  '粤海校区图书馆'),
(3, 4, '迪卡侬跑步鞋 42码', 2024, '九成新', 80.00,   '丽湖校区操场'),
(4, 3, '小米台灯 Pro', 2025, '全新', 99.00,          '粤海校区实验楼'),
(3, 5, 'Nike 卫衣 M码', 2024, '有明显使用痕迹', 60.00, '丽湖校区宿舍区');

INSERT INTO `order` (buyer_id, item_id, amount, pay_method, status) VALUES
(3, 4, 99.00,  'alipay', 1),
(4, 2, 25.00,  'wechat', 1),
(5, 3, 80.00,  'card',   0);

INSERT INTO complaint (order_id, complainant_id, category, reason) VALUES
(1, 4, '商品不符', '实物与描述的新旧程度不符，要求退货'),
(2, 5, '卖家不发货', '付款后三天仍未发货，联系不上卖家');

INSERT INTO favorite (user_id, item_id) VALUES (3, 1), (4, 1), (5, 2);

INSERT INTO cart (user_id, item_id, quantity) VALUES (5, 1, 1), (5, 5, 1);

INSERT INTO notice (publisher_id, title, content) VALUES
(1, '平台交易规范', '请买卖双方通过站内订单交易，谨防线下诈骗。');
