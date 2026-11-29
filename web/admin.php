<?php
require_once 'includes/auth_check.php';
require_once 'includes/db_functions.php';

if ($_SESSION['role'] !== 'admin') { header('Location: home.php'); exit; }

$msg = '';

// ---------- 管理员：下架违规物品 ----------
if (isset($_POST['take_down'])) {
    $msg = takeDownItem($conn, (int)$_POST['item_id']) ? '已下架该物品' : '下架失败';
}

// ---------- 管理员：处理投诉（调用存储过程） ----------
if (isset($_POST['handle'])) {
    $advice = trim($_POST['advice'] ?? '');
    if ($advice === '') {
        $msg = '请填写处理意见';
    } else {
        $msg = handleComplaint($conn, (int)$_POST['complaint_id'], $advice)
            ? '处理成功（存储过程已执行，累计3次违规将自动冻结卖家账号）' : '处理失败';
    }
}

$complaints = listComplaints($conn);
$items = $conn->query(
    "SELECT i.item_id, i.title, i.status, u.username AS seller
     FROM item i JOIN user u ON i.seller_id = u.user_id ORDER BY i.item_id");
$users = $conn->query("SELECT user_id, username, role, status FROM user ORDER BY user_id");
?>
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>校园二手物品转让平台 - 管理后台</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<div class="wrap wide">
  <div class="topbar">
    <h1>管理后台</h1>
    <span>管理员：<?= htmlspecialchars($_SESSION['username']) ?> | <a href="logout.php">退出</a></span>
  </div>
  <?php if ($msg): ?><div class="msg"><?= htmlspecialchars($msg) ?></div><?php endif; ?>

  <div class="cols">
    <div class="col">
      <h2>物品管理（浏览/下架违规）</h2>
      <table>
        <tr><th>ID</th><th>名称</th><th>卖家</th><th>状态</th><th>操作</th></tr>
        <?php while ($it = $items->fetch_assoc()): ?>
        <tr>
          <td><?= $it['item_id'] ?></td>
          <td><?= htmlspecialchars($it['title']) ?></td>
          <td><?= htmlspecialchars($it['seller']) ?></td>
          <td><?= ['已下架','在售','已售'][$it['status']] ?></td>
          <td>
            <?php if ($it['status'] == 1): ?>
            <form method="post" class="inline">
              <input type="hidden" name="item_id" value="<?= $it['item_id'] ?>">
              <button type="submit" name="take_down" value="1">下架</button>
            </form>
            <?php else: ?>—<?php endif; ?>
          </td>
        </tr>
        <?php endwhile; ?>
      </table>

      <h2>用户管理</h2>
      <table>
        <tr><th>ID</th><th>用户名</th><th>角色</th><th>状态</th></tr>
        <?php while ($u = $users->fetch_assoc()): ?>
        <tr>
          <td><?= $u['user_id'] ?></td>
          <td><?= htmlspecialchars($u['username']) ?></td>
          <td><?= $u['role']==='admin'?'管理员':'普通用户' ?></td>
          <td><?= $u['status']==1?'正常':'已冻结' ?></td>
        </tr>
        <?php endwhile; ?>
      </table>
    </div>

    <div class="col">
      <h2>投诉处理</h2>
      <?php while ($c = $complaints->fetch_assoc()): ?>
      <div class="card">
        <p><b>#<?= $c['complaint_id'] ?></b>
           订单 <?= $c['order_id'] ?>（<?= htmlspecialchars($c['item_title']) ?>，￥<?= number_format($c['amount'],2) ?>）</p>
        <p>类别：<?= htmlspecialchars($c['category']) ?> | 状态：<?= $c['status']?'已处理':'待处理' ?></p>
        <p>原因：<?= htmlspecialchars($c['reason']) ?></p>
        <?php if ($c['status']): ?>
          <p>处理意见：<?= htmlspecialchars($c['handle_advice']) ?>（<?= $c['handle_time'] ?>）</p>
        <?php else: ?>
          <form method="post">
            <input type="hidden" name="complaint_id" value="<?= $c['complaint_id'] ?>">
            <input type="text" name="advice" placeholder="输入处理意见" required>
            <button type="submit" name="handle" value="1">处理</button>
          </form>
        <?php endif; ?>
      </div>
      <?php endwhile; ?>
    </div>
  </div>
</div>
</body>
</html>
