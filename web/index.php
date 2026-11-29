<?php
session_start();
require_once 'includes/db_config.php';

$msg = '';

// ---------- 登录 ----------
if (isset($_POST['login'])) {
    $username = trim($_POST['username'] ?? '');
    $password = $_POST['password'] ?? '';
    if ($username === '' || $password === '') {
        $msg = '用户名和密码不能为空';
    } else {
        $stmt = $conn->prepare("SELECT user_id, username, role, status FROM user WHERE username = ? AND password = MD5(?)");
        $stmt->bind_param("ss", $username, $password);
        $stmt->execute();
        $result = $stmt->get_result();
        if ($row = $result->fetch_assoc()) {
            if ($row['status'] == 0) {
                $msg = '该账号已被冻结，请联系管理员';
            } else {
                $_SESSION['logged_in'] = true;
                $_SESSION['user_id']   = $row['user_id'];
                $_SESSION['username']  = $row['username'];
                $_SESSION['role']      = $row['role'];
                header('Location: ' . ($row['role'] === 'admin' ? 'admin.php' : 'home.php'));
                exit;
            }
        } else {
            $msg = '用户名或密码错误';
        }
        $stmt->close();
    }
}

// ---------- 注册 ----------
if (isset($_POST['register'])) {
    $username = trim($_POST['r_username'] ?? '');
    $password = $_POST['r_password'] ?? '';
    $confirm  = $_POST['r_confirm'] ?? '';
    $phone    = trim($_POST['r_phone'] ?? '');
    $email    = trim($_POST['r_email'] ?? '');

    if ($username === '' || $password === '' || $phone === '') {
        $msg = '请填写用户名、密码和联系电话';
    } elseif (strlen($username) < 3 || strlen($username) > 32 || !preg_match('/^[A-Za-z0-9_\x{4e00}-\x{9fa5}]+$/u', $username)) {
        $msg = '用户名需 3-32 位，仅限中英文、数字、下划线';
    } elseif (strlen($password) < 6) {
        $msg = '密码长度至少 6 位';
    } elseif ($password !== $confirm) {
        $msg = '两次输入的密码不一致';
    } elseif ($email !== '' && !filter_var($email, FILTER_VALIDATE_EMAIL)) {
        $msg = '邮箱格式不正确';
    } else {
        $stmt = $conn->prepare("INSERT INTO user (username, password, phone, email) VALUES (?, MD5(?), ?, ?)");
        $stmt->bind_param("ssss", $username, $password, $phone, $email);
        if ($stmt->execute()) {
            $msg = '注册成功，请登录';
        } else {
            $msg = '注册失败：用户名可能已被占用';
        }
        $stmt->close();
    }
}
?>
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>校园二手物品转让平台 - 登录/注册</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<div class="wrap">
  <h1>校园二手物品转让平台</h1>
  <?php if ($msg): ?><div class="msg"><?= htmlspecialchars($msg) ?></div><?php endif; ?>

  <div class="box">
    <h2>用户登录</h2>
    <form method="post">
      <label>用户名 <input type="text" name="username" required></label>
      <label>密码   <input type="password" name="password" required></label>
      <button type="submit" name="login" value="1">登 录</button>
    </form>
  </div>

  <div class="box">
    <h2>用户注册</h2>
    <form method="post">
      <label>用户名   <input type="text" name="r_username" required></label>
      <label>密码     <input type="password" name="r_password" required></label>
      <label>确认密码 <input type="password" name="r_confirm" required></label>
      <label>联系电话 <input type="text" name="r_phone" required></label>
      <label>邮箱     <input type="email" name="r_email"></label>
      <button type="submit" name="register" value="1">注 册</button>
    </form>
  </div>
</div>
</body>
</html>
