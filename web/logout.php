<?php
declare(strict_types=1);
require_once __DIR__ . '/includes/session.php';
$error = '';
$method = $_SERVER['REQUEST_METHOD'];
if (!in_array($method,['GET','HEAD','POST'],true)) {
    header('Allow: GET, HEAD, POST');
    http_response_code(405);
    $error = 'This request method is not supported.';
} elseif ($method === 'POST') {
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
if (in_array($method,['GET','HEAD'],true)) {
    require_once __DIR__ . '/includes/auth_check.php';
}
$signedIn = ($_SESSION['logged_in'] ?? false) === true;
?>
<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Sign out | Online Shopping Platform</title><link rel="stylesheet" href="assets/bootstrap.min.css"><link rel="stylesheet" href="assets/auth.css"><link rel="stylesheet" href="assets/app.css"></head><body>
<?php if ($signedIn) { $navCurrent = 'logout'; require __DIR__ . '/includes/app_nav.php'; } ?>
<main class="container logout-layout"><section class="auth-card"><p class="eyebrow">See you next time</p><h1>Sign out?</h1><?php if ($signedIn): ?><p>You are signed in as <?= escape_html(input_string($_SESSION,'username')) ?>.</p><?php endif; ?>
<?php if ($error !== ''): ?><div class="alert alert-danger" role="alert"><?= escape_html($error) ?></div><?php endif; ?>
<?php if ($signedIn): ?><form method="post" action="logout.php"><input type="hidden" name="csrf_token" value="<?= csrf_token() ?>"><button class="btn btn-primary" type="submit">Sign out</button> <a class="btn btn-outline-secondary" href="account.php">Stay signed in</a></form><?php else: ?><a class="btn btn-primary" href="index.php">Sign in</a><?php endif; ?></section></main></body></html>
