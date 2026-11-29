<?php
// 数据访问函数库（校园二手物品转让平台）
if (!function_exists('db_connect')) {
    require_once __DIR__ . '/db_config.php';
}

function getCategories($conn) {
    return $conn->query("SELECT * FROM category ORDER BY category_id");
}

function browseItems($conn, $keyword = '', $categoryId = 0) {
    $sql = "SELECT * FROM v_item_browse WHERE status = 1";
    $args = [];
    if ($keyword !== '') { $sql .= " AND title LIKE ?"; $args[] = "%$keyword%"; }
    if ($categoryId > 0) { $sql .= " AND category_id = ?"; $args[] = $categoryId; }
    $sql .= " ORDER BY post_time DESC";
    $stmt = $conn->prepare($sql);
    if ($args) {
        $types = str_repeat($categoryId > 0 && $keyword !== '' ? 'si' : ($keyword !== '' ? 's' : 'i'), count($args));
        $stmt->bind_param($types, ...$args);
    }
    $stmt->execute();
    return $stmt->get_result();
}

function addItem($conn, $sellerId, $categoryId, $title, $buyYear, $cond, $price, $location) {
    $stmt = $conn->prepare(
        "INSERT INTO item (seller_id, category_id, title, buy_year, `condition`, price, location)
         VALUES (?, ?, ?, ?, ?, ?, ?)");
    $stmt->bind_param("iissids", $sellerId, $categoryId, $title, $buyYear, $cond, $price, $location);
    $ok = $stmt->execute();
    $stmt->close();
    return $ok;
}

function updateItem($conn, $itemId, $title, $cond, $price, $location) {
    $stmt = $conn->prepare(
        "UPDATE item SET title = ?, `condition` = ?, price = ?, location = ? WHERE item_id = ?");
    $stmt->bind_param("ssdsi", $title, $cond, $price, $location, $itemId);
    $ok = $stmt->execute();
    $stmt->close();
    return $ok;
}

function deleteItem($conn, $itemId) {
    $stmt = $conn->prepare("DELETE FROM item WHERE item_id = ?");
    $stmt->bind_param("i", $itemId);
    $ok = $stmt->execute();
    $stmt->close();
    return $ok;
}

function takeDownItem($conn, $itemId) {   // 管理员下架违规物品
    $stmt = $conn->prepare("UPDATE item SET status = 0 WHERE item_id = ?");
    $stmt->bind_param("i", $itemId);
    $ok = $stmt->execute();
    $stmt->close();
    return $ok;
}

function createOrder($conn, $buyerId, $itemId, $amount, $payMethod) {
    $stmt = $conn->prepare(
        "INSERT INTO `order` (buyer_id, item_id, amount, pay_method, status) VALUES (?, ?, ?, ?, 1)");
    $stmt->bind_param("iids", $buyerId, $itemId, $amount, $payMethod);
    $ok = $stmt->execute();   // 触发器自动把物品置为已售
    $stmt->close();
    return $ok;
}

function addFavorite($conn, $userId, $itemId) {
    $stmt = $conn->prepare(
        "INSERT IGNORE INTO favorite (user_id, item_id) VALUES (?, ?)");
    $stmt->bind_param("ii", $userId, $itemId);
    $stmt->execute();
    $stmt->close();
}

function addToCart($conn, $userId, $itemId) {
    $stmt = $conn->prepare(
        "INSERT INTO cart (user_id, item_id, quantity) VALUES (?, ?, 1)
         ON DUPLICATE KEY UPDATE quantity = quantity + 1");
    $stmt->bind_param("ii", $userId, $itemId);
    $stmt->execute();
    $stmt->close();
}

function addComplaint($conn, $orderId, $userId, $category, $reason) {
    $stmt = $conn->prepare(
        "INSERT INTO complaint (order_id, complainant_id, category, reason) VALUES (?, ?, ?, ?)");
    $stmt->bind_param("iiss", $orderId, $userId, $category, $reason);
    $ok = $stmt->execute();
    $stmt->close();
    return $ok;
}

function listComplaints($conn) {
    return $conn->query(
        "SELECT c.*, o.amount, i.title AS item_title
         FROM complaint c
         JOIN `order` o ON c.order_id = o.order_id
         JOIN item i    ON o.item_id  = i.item_id
         ORDER BY c.complaint_id DESC");
}

function handleComplaint($conn, $complaintId, $advice) {   // 调用存储过程
    $stmt = $conn->prepare("CALL sp_handle_complaint(?, ?)");
    $stmt->bind_param("is", $complaintId, $advice);
    $ok = $stmt->execute();
    $stmt->close();
    return $ok;
}

function userOrders($conn, $userId) {
    $stmt = $conn->prepare(
        "SELECT o.*, i.title AS item_title FROM `order` o
         JOIN item i ON o.item_id = i.item_id
         WHERE o.buyer_id = ? ORDER BY o.order_time DESC");
    $stmt->bind_param("i", $userId);
    $stmt->execute();
    return $stmt->get_result();
}
