<?php
// 数据库连接配置（校园二手物品转让平台）
$conn = new mysqli('localhost', 'root', '', 'campus_trade');
if ($conn->connect_error) {
    die("Connection failed: " . $conn->connect_error);
}
$conn->set_charset("utf8mb4");
