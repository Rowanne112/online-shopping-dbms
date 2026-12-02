<?php
declare(strict_types=1);
require_once __DIR__ . '/includes/session.php';
$error = '';
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    if (!csrf_valid($_POST['csrf_token'] ?? null)) {
        http_response_code(403);
        $error = 'Your form has expired. Please try again.';
    } else {
        end_session();
        header('Location: index.php',true,303);
        exit;
    }
}
// A valid sign-out must revoke the local session even when MySQL is unavailable.
// GET still checks the current user before showing a confirmation.
if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    require_once __DIR__ . '/includes/auth_check.php';
}
?>
<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Sign out | Online Shopping Platform</title><link rel="stylesheet" href="assets/bootstrap.min.css"><link rel="stylesheet" href="assets/auth.css"></head><body><main class="container logout-layout"><section class="auth-card"><p class="eyebrow">See you next time</p><h1>Sign out?</h1><p>You are signed in as <?= escape_html(input_string($_SESSION,'username')) ?>.</p>
<?php if ($error !== ''): ?><div class="alert alert-danger" role="alert"><?= escape_html($error) ?></div><?php endif; ?>
<form method="post" action="logout.php"><input type="hidden" name="csrf_token" value="<?= csrf_token() ?>"><button class="btn btn-primary" type="submit">Sign out</button> <a class="btn btn-outline-secondary" href="account.php">Stay signed in</a></form></section></main></body></html>
