<?php
declare(strict_types=1);
require_once __DIR__ . '/includes/auth_check.php';
$isAdmin = $currentUser['role'] === 'admin';
?>
<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Your account | Online Shopping Platform</title><link rel="stylesheet" href="assets/bootstrap.min.css"><link rel="stylesheet" href="assets/auth.css"><link rel="stylesheet" href="assets/app.css"></head><body>
<?php $navCurrent = 'account'; require __DIR__ . '/includes/app_nav.php'; ?>
<main class="container account-layout"><p class="eyebrow">Your account</p><div class="account-heading"><h1>Hello, <?= escape_html($currentUser['username']) ?>.</h1><span class="role-badge"><?= $isAdmin ? 'Administrator' : 'Customer' ?></span></div><p class="account-intro">Welcome back. Here are your account details.</p>
<nav class="shortcut-row" aria-label="Shortcuts">
<a class="shortcut-card" href="product.php?action=list"><h2>Products</h2><p>List, add and update catalogue rows.</p></a>
<?php if ($isAdmin): ?><a class="shortcut-card" href="queries.php"><h2>Reports</h2><p>Nine SQL demonstrations for the course.</p></a><?php endif; ?>
</nav>
<section class="profile-card" aria-labelledby="details-title"><div class="profile-heading"><div class="avatar" aria-hidden="true"><?= escape_html(strtoupper(substr($currentUser['username'],0,1))) ?></div><div><h2 id="details-title">Account details</h2><p>Active account</p></div></div>
<dl class="profile-details"><div><dt>Username</dt><dd><?= escape_html($currentUser['username']) ?></dd></div><div><dt>Role</dt><dd><?= $isAdmin ? 'Administrator' : 'Customer' ?></dd></div><div><dt>Phone number</dt><dd><?= escape_html($currentUser['phone']) ?></dd></div><div><dt>Email</dt><dd><?= escape_html($currentUser['email'] ?? 'Not provided') ?></dd></div><div><dt>Member since</dt><dd><?= escape_html(substr($currentUser['register_time'],0,10)) ?></dd></div></dl></section>
<aside class="session-note"><span class="status-dot" aria-hidden="true"></span>You are signed in. For your privacy, your session ends after 30 minutes of inactivity.</aside></main><footer class="site-footer">Online Shopping Platform <span>A space for your everyday discoveries.</span></footer></body></html>
