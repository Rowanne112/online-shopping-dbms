<?php
declare(strict_types=1);
require_once __DIR__ . '/session.php';
if (($_SESSION['logged_in'] ?? false) !== true
    || !isset($_SESSION['user_id'],$_SESSION['last_activity'])
    || time()-(int)$_SESSION['last_activity'] > 1800
    || (getenv('APP_ENV') !== 'demo' && (($_SESSION['auth_environment'] ?? '') !== 'production'
        || ($_SESSION['used_demo_password'] ?? true) !== false))) {
    end_session();
    header('Location: index.php',true,303);
    exit;
}
require_once __DIR__ . '/db_config.php';
require_once __DIR__ . '/auth_functions.php';
try {
    $stmt = $conn->prepare('SELECT user_id,username,password,role,phone,email,status,register_time FROM `user` WHERE user_id=?');
    $stmt->bind_param('i',$_SESSION['user_id']);
    $stmt->execute();
    $currentUser = $stmt->get_result()->fetch_assoc();
    $stmt->close();
} catch (mysqli_sql_exception $error) {
    error_log('Shopping account lookup unavailable; code '.$error->getCode());
    http_response_code(503);
    exit('The service is temporarily unavailable. Please try again later.');
}
if (!$currentUser || (int)$currentUser['status'] !== 1
    || !password_hash_enabled($currentUser['password'],$currentUser['username'])) {
    end_session();
    header('Location: index.php',true,303);
    exit;
}
unset($currentUser['password']);
$_SESSION['username'] = $currentUser['username'];
$_SESSION['role'] = $currentUser['role'];
$_SESSION['last_activity'] = time();
// D: remove this temporary boundary after porting these campus-trade pages to Product.
$entryFile = realpath($_SERVER['SCRIPT_FILENAME'] ?? '');
foreach (['home.php','admin.php'] as $legacyPage) {
    $legacyFile = realpath(__DIR__ . '/../' . $legacyPage);
    if ($entryFile !== false && $legacyFile !== false
        && (PHP_OS_FAMILY === 'Windows'
            ? strcasecmp($entryFile,$legacyFile) === 0 : $entryFile === $legacyFile)) {
        header('Location: account.php',true,303);
        exit;
    }
}
