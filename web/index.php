<?php
declare(strict_types=1);
require_once __DIR__ . '/includes/session.php';
if (!in_array($_SERVER['REQUEST_METHOD'],['GET','HEAD','POST'],true)) {
    header('Allow: GET, HEAD, POST');
    http_response_code(405);
    exit('This request method is not supported.');
}
if (($_SESSION['logged_in'] ?? false) === true) {
    header('Location: account.php',true,303);
    exit;
}
require_once __DIR__ . '/includes/db_config.php';
require_once __DIR__ . '/includes/auth_functions.php';
require_once __DIR__ . '/includes/login_rate_limit.php';
$message = input_string($_SESSION,'flash');
unset($_SESSION['flash']);
$success = $message !== '';
$fields = ['username'=>'','phone'=>'','email'=>''];
$loginUsername = '';
$registration = false;
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $registration = isset($_POST['register']);
    if (!csrf_valid($_POST['csrf_token'] ?? null)) {
        http_response_code(403);
        $message = 'Your form has expired. Please try again.';
    } elseif (isset($_POST['login']) === isset($_POST['register'])
        || input_string($_POST,$registration ? 'register' : 'login') !== '1') {
        http_response_code(400);
        $message = 'Choose sign in or create account.';
    } else {
        try {
            if ($registration) {
                $malformed = false;
                foreach (['r_username','r_password','r_confirm','r_phone','r_email'] as $key) {
                    if (array_key_exists($key,$_POST) && !is_string($_POST[$key])) $malformed = true;
                }
                $fields = ['username'=>trim(input_string($_POST,'r_username')),
                    'password'=>input_string($_POST,'r_password'),'confirm'=>input_string($_POST,'r_confirm'),
                    'phone'=>input_string($_POST,'r_phone'),'email'=>trim(input_string($_POST,'r_email'))];
                $message = $malformed ? 'Enter valid text for each registration field.' : register_user($conn,$fields);
                if ($message === '') {
                    $_SESSION['flash'] = 'Registration successful. Sign in to your new account.';
                    header('Location: index.php',true,303);
                    exit;
                }
            } else {
                $loginUsername = trim(input_string($_POST,'username'));
                $password = input_string($_POST,'password');
                if ($loginUsername === '' || $password === '') {
                    $message = 'Enter your username and password.';
                } else {
                    $reservation = login_rate_reserve($loginUsername);
                    $retry = $reservation['retry_after'];
                    if ($retry > 0) {
                        http_response_code(429);
                        header('Retry-After: '.$retry);
                        $message = 'Too many sign-in attempts. Please try again later.';
                        $user = null;
                    } else {
                        try {
                            $user = authenticate_user($conn,$loginUsername,$password);
                        } catch (mysqli_sql_exception $error) {
                            login_rate_complete($reservation['ticket'],'unavailable');
                            throw $error;
                        }
                        login_rate_complete($reservation['ticket'],$user ? 'success' : 'failure');
                    }
                    if ($user) {
                        session_regenerate_id(true);
                        $_SESSION = ['logged_in'=>true,'user_id'=>(int)$user['user_id'],
                            'username'=>$user['username'],'role'=>$user['role'],'last_activity'=>time(),
                            'auth_environment'=>getenv('APP_ENV') === 'demo' ? 'demo' : 'production',
                            'used_demo_password'=>$user['used_demo_password']];
                        header('Location: account.php',true,303);
                        exit;
                    }
                    if ($retry === 0) $message = 'Invalid username or password. Please try again.';
                }
            }
        } catch (mysqli_sql_exception | RuntimeException $error) {
            error_log('Shopping authentication operation failed; code '.$error->getCode());
            http_response_code(503);
            $message = 'The service is temporarily unavailable. Please try again later.';
        }
    }
    $success = false;
}
?>
<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sign in or register | Online Shopping Platform</title>
<link rel="stylesheet" href="assets/bootstrap.min.css"><link rel="stylesheet" href="assets/auth.css">
<script src="assets/auth.js" defer></script></head><body>
<header class="site-header"><a class="brand" href="index.php"><span class="brand-symbol" aria-hidden="true">S</span>Online Shopping Platform</a><span class="header-note">Your next find starts here</span></header>
<main class="container auth-layout">
<section class="intro" aria-labelledby="welcome-title"><p class="eyebrow">A little more everyday possibility</p>
<h1 id="welcome-title">Good finds.<br>A place of your own.</h1><p class="intro-copy">Create an account or sign in to your shopping space.</p>
<div class="intro-art" aria-hidden="true"><div class="bag bag-back"></div><div class="bag bag-front"><span>S</span></div><span class="art-dot"></span></div><p class="intro-caption">One account. A simpler start.</p></section>
<section class="auth-card" aria-labelledby="account-title"><p class="eyebrow">Welcome to your account</p><h2 id="account-title">Make yourself at home.</h2>
<?php if ($message !== ''): ?><div class="alert <?= $success ? 'alert-success' : 'alert-danger' ?>" role="alert"><?= escape_html($message) ?></div><?php endif; ?>
<nav class="auth-tabs" aria-label="Account forms"><a href="#sign-in" class="<?= !$registration ? 'active' : '' ?>">Sign in</a><a href="#create-account" class="<?= $registration ? 'active' : '' ?>">Create account</a></nav>
<div id="sign-in" class="form-section"<?= $registration ? ' hidden' : '' ?>><h3 class="visually-hidden">Sign in</h3>
<form method="post" action="index.php"><input type="hidden" name="csrf_token" value="<?= csrf_token() ?>">
<label class="form-label" for="username">Username</label><input class="form-control" id="username" name="username" maxlength="32" autocomplete="username" value="<?= escape_html($loginUsername) ?>" required>
<label class="form-label" for="password">Password</label><input class="form-control" id="password" name="password" type="password" maxlength="72" autocomplete="current-password" required>
<button class="btn btn-primary w-100" type="submit" name="login" value="1">Sign in <span aria-hidden="true">&rarr;</span></button></form>
<p class="form-note">New here? <a href="#create-account">Create your account</a>.</p></div>
<div id="create-account" class="form-section"<?= !$registration ? ' hidden' : '' ?>><h3 class="visually-hidden">Create account</h3>
<form method="post" action="index.php"><input type="hidden" name="csrf_token" value="<?= csrf_token() ?>">
<label class="form-label" for="r_username">Username</label><input class="form-control" id="r_username" name="r_username" minlength="3" maxlength="32" pattern="[A-Za-z0-9_]{3,32}" autocomplete="username" aria-describedby="username-help" value="<?= escape_html($fields['username']) ?>" required><div id="username-help" class="form-text">3-32 letters, numbers or underscores.</div>
<div class="row gx-3"><div class="col-sm-6"><label class="form-label" for="r_password">Password</label><input class="form-control" id="r_password" name="r_password" type="password" maxlength="72" autocomplete="new-password" aria-describedby="password-help" required></div>
<div class="col-sm-6"><label class="form-label" for="r_confirm">Confirm password</label><input class="form-control" id="r_confirm" name="r_confirm" type="password" maxlength="72" autocomplete="new-password" required></div></div><div id="password-help" class="form-text">At least 8 characters; at most 72 UTF-8 bytes.</div>
<label class="form-label" for="r_phone">Phone number</label><input class="form-control" id="r_phone" name="r_phone" type="tel" minlength="7" maxlength="16" pattern="\+?[1-9][0-9]{6,14}" aria-describedby="phone-help" autocomplete="tel" value="<?= escape_html($fields['phone']) ?>" required><div id="phone-help" class="form-text">7-15 digits, optional leading +; no spaces.</div>
<label class="form-label" for="r_email">Email <span class="optional">(optional)</span></label><input class="form-control" id="r_email" name="r_email" type="email" maxlength="254" autocomplete="email" value="<?= escape_html($fields['email']) ?>">
<button class="btn btn-primary w-100" type="submit" name="register" value="1">Create account <span aria-hidden="true">&rarr;</span></button></form><p class="form-note">Already have an account? <a href="#sign-in">Sign in</a>.</p></div>
<noscript><style>.form-section[hidden]{display:block!important}.auth-tabs{display:none}.form-section+.form-section{margin-top:2rem}</style></noscript>
</section></main><footer class="site-footer">Online Shopping Platform <span>Simple beginnings. Everyday discoveries.</span></footer></body></html>
