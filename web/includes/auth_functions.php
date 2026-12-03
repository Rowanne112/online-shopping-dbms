<?php
declare(strict_types=1);

// Verify the public credential, not a particular salt/hash encoding: a rehash
// must not turn a known demonstration password into a production credential.
function public_demo_password(string $username): ?string {
    $name = strtolower($username);
    return match (true) {
        $name === 'admin' => 'admin123',
        $name === 'frozen' => 'Frozen123!',
        preg_match('/\Auser(?:[1-9]|10)\z/',$name) === 1 => 'u1pass123',
        default => null,
    };
}
function password_hash_enabled(string $hash, string $username): bool {
    if (getenv('APP_ENV') === 'demo') return true;
    $demo = public_demo_password($username);
    return $demo === null || !password_verify($demo,$hash);
}

function valid_password_input(string $password): bool {
    return strlen($password) <= 72 && !str_contains($password,"\0")
        && preg_match('//u',$password) === 1
        && preg_match_all('/./us',$password) >= 8;
}

function registration_error(array $f): string {
    if (!preg_match('/\A[A-Za-z0-9_]{3,32}\z/',$f['username']))
        return 'Choose a username with 3-32 letters, numbers or underscores.';
    if (!valid_password_input($f['password']))
        return 'Use at least 8 characters and at most 72 UTF-8 bytes, without null characters.';
    if ($f['password'] !== $f['confirm']) return 'Your passwords do not match.';
    if (!preg_match('/\A\+?[1-9][0-9]{6,14}\z/',$f['phone']))
        return 'Use 7-15 digits, optionally starting with +, with no spaces or separators.';
    if ($f['email'] !== '' && (strlen($f['email']) > 254 || !filter_var($f['email'],FILTER_VALIDATE_EMAIL)))
        return 'Enter a valid email address or leave it blank.';
    return '';
}
function register_user(mysqli $conn, array $fields): string {
    $error = registration_error($fields);
    if ($error !== '') return $error;
    $hash = password_hash($fields['password'],PASSWORD_DEFAULT);
    $email = $fields['email'] === '' ? null : $fields['email'];
    $stmt = $conn->prepare("INSERT INTO `user`(username,password,phone,email,role,status) VALUES(?,?,?,?,'user',1)");
    $stmt->bind_param('ssss',$fields['username'],$hash,$fields['phone'],$email);
    try { $stmt->execute(); }
    catch (mysqli_sql_exception $error) {
        if ($error->getCode() === 1062) return 'That username or email is already in use.';
        throw $error;
    } finally { $stmt->close(); }
    return '';
}
function authenticate_user(mysqli $conn, string $username, string $password): ?array {
    if (!preg_match('/\A[A-Za-z0-9_]{3,32}\z/',$username) || !valid_password_input($password)) return null;
    $stmt = $conn->prepare('SELECT user_id,username,password,role,status FROM `user` WHERE username=?');
    $stmt->bind_param('s',$username);
    $stmt->execute();
    $user = $stmt->get_result()->fetch_assoc();
    $stmt->close();
    // Unknown users still perform a password verification using this valid dummy hash.
    $fallback = '$2y$12$9LDYQLhRYfLFTtYP5.WDJONwGei7vEMcKAqxQZiGxdAjBtmgdCnaW';
    $valid = password_verify($password,$user['password'] ?? $fallback);
    if (!$user || !$valid || (int)$user['status'] !== 1
        || !password_hash_enabled($user['password'],$user['username'])) return null;
    if (password_needs_rehash($user['password'],PASSWORD_DEFAULT)) {
        $hash = password_hash($password,PASSWORD_DEFAULT);
        $previous = $user['password'];
        $stmt = $conn->prepare('UPDATE `user` SET password=? WHERE user_id=? AND password=?');
        $stmt->bind_param('sis',$hash,$user['user_id'],$previous);
        $stmt->execute();
        $updated = $stmt->affected_rows === 1;
        $stmt->close();
        if (!$updated) return null;
    }
    $demo = public_demo_password($user['username']);
    $user['used_demo_password'] = $demo !== null && hash_equals($demo,$password);
    unset($user['password']);
    return $user;
}
