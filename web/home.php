<?php
require_once 'includes/auth_check.php';
require_once 'includes/db_functions.php';

$msg = '';
$uid = $_SESSION['user_id'];

// ---------- 发布物品 ----------
if (isset($_POST['post_item'])) {
    $title = trim($_POST['title'] ?? '');
    $cat   = (int)($_POST['category_id'] ?? 0);
    $year  = ($_POST['buy_year'] ?? '') !== '' ? $_POST['buy_year'] : null;
    $cond  = $_POST['condition'] ?? '九成新';
    $price = (float)($_POST['price'] ?? 0);
    $loc   = trim($_POST['location'] ?? '');
    if ($title === '' || $cat <= 0 || $price <= 0 || $loc === '') {
        $msg = '请完整填写物品信息（价格须大于 0）';
    } elseif (addItem($conn, $uid, $cat, $title, $year, $cond, $price, $loc)) {
        $msg = '物品发布成功';
    } else {
        $msg = '发布失败，请稍后重试';
    }
}

// ---------- 下单（模拟支付） ----------
if (isset($_POST['buy'])) {
    $itemId = (int)$_POST['item_id'];
    $pay    = $_POST['pay_method'] ?? 'alipay';
    $rs = $conn->query("SELECT price, status, seller_id FROM item WHERE item_id = $itemId");
    $item = $rs->fetch_assoc();
    if (!$item || $item['status'] != 1) {
        $msg = '该物品已不在售';
    } elseif ($item['seller_id'] == $uid) {
        $msg = '不能购买自己发布的物品';
    } elseif (createOrder($conn, $uid, $itemId, $item['price'], $pay)) {
        $msg = '下单成功，物品已标记为已售';
    } else {
        $msg = '下单失败';
    }
}

// ---------- 收藏 / 加购物车 ----------
if (isset($_POST['fav']))    { addFavorite($conn, $uid, (int)$_POST['item_id']); $msg = '已加入收藏'; }
if (isset($_POST['cart']))   { addToCart($conn, $uid, (int)$_POST['item_id']);   $msg = '已加入购物车'; }

// ---------- 查询 ----------
$keyword = trim($_POST['keyword'] ?? $_GET['kw'] ?? '');
$catFilter = (int)($_POST['cat_filter'] ?? $_GET['cat'] ?? 0);
$items = browseItems($conn, $keyword, $catFilter);
$cats  = getCategories($conn);
$orders = userOrders($conn, $uid);
?>
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>校园二手物品转让平台 - 浏览大厅</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<div class="wrap wide">
  <div class="topbar">
    <h1>校园二手物品转让平台</h1>
    <span>你好，<?= htmlspecialchars($_SESSION['username']) ?>
      <?php if ($_SESSION['role']==='admin'): ?>（管理员）<?php endif; ?>
      | <a href="logout.php">退出</a></span>
  </div>
  <?php if ($msg): ?><div class="msg"><?= htmlspecialchars($msg) ?></div><?php endif; ?>

  <form method="post" class="filter">
    <input type="text" name="keyword" placeholder="搜索物品名称" value="<?= htmlspecialchars($keyword) ?>">
    <select name="cat_filter">
      <option value="0">全部类别</option>
      <?php while ($c = $cats->fetch_assoc()): ?>
        <option value="<?= $c['category_id'] ?>" <?= $catFilter==$c['category_id']?'selected':'' ?>><?= htmlspecialchars($c['name']) ?></option>
      <?php endwhile; ?>
    </select>
    <button type="submit">查 询</button>
  </form>

  <div class="cols">
    <div class="col">
      <h2>在售物品</h2>
      <table>
        <tr><th>ID</th><th>名称</th><th>类别</th><th>卖家</th><th>新旧</th><th>价格</th><th>位置</th><th>操作</th></tr>
        <?php while ($it = $items->fetch_assoc()): ?>
        <tr>
          <td><?= $it['item_id'] ?></td>
          <td><?= htmlspecialchars($it['title']) ?></td>
          <td><?= htmlspecialchars($it['category_name']) ?></td>
          <td><?= htmlspecialchars($it['seller']) ?></td>
          <td><?= htmlspecialchars($it['condition']) ?></td>
          <td>￥<?= number_format($it['price'],2) ?></td>
          <td><?= htmlspecialchars($it['location']) ?></td>
          <td class="ops">
            <form method="post" class="inline"><input type="hidden" name="item_id" value="<?= $it['item_id'] ?>">
              <button type="submit" name="buy" value="1">下单</button></form>
            <form method="post" class="inline"><input type="hidden" name="item_id" value="<?= $it['item_id'] ?>">
              <button type="submit" name="fav" value="1">收藏</button></form>
            <form method="post" class="inline"><input type="hidden" name="item_id" value="<?= $it['item_id'] ?>">
              <button type="submit" name="cart" value="1">加购</button></form>
          </td>
        </tr>
        <?php endwhile; ?>
      </table>

      <h2>我的订单</h2>
      <table>
        <tr><th>订单号</th><th>物品</th><th>金额</th><th>支付方式</th><th>状态</th><th>时间</th></tr>
        <?php while ($o = $orders->fetch_assoc()): ?>
        <tr>
          <td><?= $o['order_id'] ?></td>
          <td><?= htmlspecialchars($o['item_title']) ?></td>
          <td>￥<?= number_format($o['amount'],2) ?></td>
          <td><?= $o['pay_method'] ?></td>
          <td><?= ['待付款','已付款','已完成','已取消'][$o['status']] ?></td>
          <td><?= $o['order_time'] ?></td>
        </tr>
        <?php endwhile; ?>
      </table>
    </div>

    <div class="col">
      <h2>发布二手物品</h2>
      <form method="post" class="card">
        <label>物品名称 <input type="text" name="title" required></label>
        <label>物品类别
          <select name="category_id" required>
            <option value="">请选择</option>
            <?php $cats2 = getCategories($conn); while ($c = $cats2->fetch_assoc()): ?>
              <option value="<?= $c['category_id'] ?>"><?= htmlspecialchars($c['name']) ?></option>
            <?php endwhile; ?>
          </select>
        </label>
        <label>购买年份 <input type="number" name="buy_year" min="2000" max="2026" placeholder="如 2024"></label>
        <label>新旧程度
          <select name="condition">
            <option>全新</option><option>九成新</option><option>八成新</option><option>有明显使用痕迹</option>
          </select>
        </label>
        <label>转让价格 <input type="number" step="0.01" min="0.01" name="price" required></label>
        <label>交易位置 <input type="text" name="location" placeholder="如 粤海校区学生宿舍区" required></label>
        <button type="submit" name="post_item" value="1">发 布</button>
      </form>
    </div>
  </div>
</div>
</body>
</html>
