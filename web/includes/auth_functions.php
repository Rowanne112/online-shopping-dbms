<?php
declare(strict_types=1);

function registration_error(array $f): string {
    if (!preg_match('/\A[A-Za-z0-9_]{3,32}\z/',$f['username']))
        return 'Choose a username with 3-32 letters, numbers or underscores.';
    if (strlen($f['password']) < 8 || strlen($f['password']) > 72 || str_contains($f['password'],"\0"))
        return 'Use a password with 8-72 bytes and no null characters.';
    if ($f['password'] !== $f['confirm']) return 'Your passwords do not match.';
    if (!preg_match('/\A[0-9+() -]{6,20}\z/',$f['phone']) || !preg_match('/[0-9]{3}/',$f['phone']))
        return 'Enter a valid phone number with 6-20 characters.';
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
    if ($username === '' || strlen($username) > 32 || strlen($password) > 72) return null;
    $stmt = $conn->prepare('SELECT user_id,username,password,role,status FROM `user` WHERE username=?');
    $stmt->bind_param('s',$username);
    $stmt->execute();
    $user = $stmt->get_result()->fetch_assoc();
    $stmt->close();
    // Unknown users still perform a password verification using this valid dummy hash.
    $fallback = '$2y$12$9LDYQLhRYfLFTtYP5.WDJONwGei7vEMcKAqxQZiGxdAjBtmgdCnaW';
    $valid = password_verify($password,$user['password'] ?? $fallback);
    if (!$user || !$valid || (int)$user['status'] !== 1) return null;
    if (password_needs_rehash($user['password'],PASSWORD_DEFAULT)) {
        $hash = password_hash($password,PASSWORD_DEFAULT);
        $stmt = $conn->prepare('UPDATE `user` SET password=? WHERE user_id=?');
        $stmt->bind_param('si',$hash,$user['user_id']);
        $stmt->execute();
        $stmt->close();
    }
    unset($user['password']);
    return $user;
}
