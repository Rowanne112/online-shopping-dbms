<?php
declare(strict_types=1);
require_once __DIR__ . '/includes/auth_check.php';
$isAdmin = $currentUser['role'] === 'admin';
?>
<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Your account | Online Shopping Platform</title><link rel="stylesheet" href="assets/bootstrap.min.css"><link rel="stylesheet" href="assets/auth.css"></head><body>
<header class="site-header"><a class="brand" href="account.php"><span class="brand-symbol" aria-hidden="true">S</span>Online Shopping Platform</a><form method="post" action="logout.php"><input type="hidden" name="csrf_token" value="<?= csrf_token() ?>"><button class="btn btn-outline-secondary btn-sm" type="submit">Sign out</button></form></header>
<main class="container account-layout"><p class="eyebrow">Your account</p><div class="account-heading"><h1>Hello, <?= escape_html($currentUser['username']) ?>.</h1><span class="role-badge"><?= $isAdmin ? 'Administrator' : 'Customer' ?></span></div><p class="account-intro">Welcome back. Here are your account details.</p>
<section class="profile-card" aria-labelledby="details-title"><div class="profile-heading"><div class="avatar" aria-hidden="true"><?= escape_html(strtoupper(substr($currentUser['username'],0,1))) ?></div><div><h2 id="details-title">Account details</h2><p>Active account</p></div></div>
<dl class="profile-details"><div><dt>Username</dt><dd><?= escape_html($currentUser['username']) ?></dd></div><div><dt>Role</dt><dd><?= $isAdmin ? 'Administrator' : 'Customer' ?></dd></div><div><dt>Phone number</dt><dd><?= escape_html($currentUser['phone']) ?></dd></div><div><dt>Email</dt><dd><?= escape_html($currentUser['email'] ?? 'Not provided') ?></dd></div><div><dt>Member since</dt><dd><?= escape_html(substr($currentUser['register_time'],0,10)) ?></dd></div></dl></section>
<aside class="session-note"><span class="status-dot" aria-hidden="true"></span>You are signed in. For your privacy, your session ends after 30 minutes of inactivity.</aside></main><footer class="site-footer">Online Shopping Platform <span>A space for your everyday discoveries.</span></footer></body></html>
