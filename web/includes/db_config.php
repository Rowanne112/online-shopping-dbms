<?php
declare(strict_types=1);

// Environment variables override local configuration. Never commit real credentials.
function db_connect(): mysqli
{
    static $connection = null;
    if ($connection instanceof mysqli) return $connection;
    $localFile = __DIR__ . '/db_config.local.php';
    $local = is_file($localFile) ? require $localFile : [];
    if (!is_array($local)) throw new RuntimeException('Invalid local database configuration.');
    $value = static function (string $key, string $default) use ($local): string {
        $env = getenv($key);
        $result = $env !== false ? $env : ($local[$key] ?? $default);
        if (!is_string($result)) throw new RuntimeException('Database settings must be strings.');
        return $result;
    };
    $username = $value('DB_USER','');
    $password = $value('DB_PASSWORD','');
    $port = filter_var($value('DB_PORT','3306'),FILTER_VALIDATE_INT,['options'=>['min_range'=>1,'max_range'=>65535]]);
    if ($username === '' || $port === false || !extension_loaded('mysqli')) {
        throw new RuntimeException('Explicit database configuration is required.');
    }
    if (getenv('APP_ENV') !== 'demo' && (strtolower($username) === 'root' || $password === '')) {
        throw new RuntimeException('A dedicated database account and password are required.');
    }
    mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT);
    $connection = new mysqli($value('DB_HOST','127.0.0.1'),$username,$password,
        $value('DB_NAME','online_shopping'),$port);
    $connection->set_charset('utf8mb4');
    $connection->query("SET SESSION sql_mode='ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION'");
    return $connection;
}
try {
    $conn = db_connect(); // Retained for D's mysqli functions and pages.
} catch (mysqli_sql_exception | RuntimeException $error) {
    error_log('Shopping database connection unavailable; code ' . $error->getCode());
    http_response_code(503);
    exit('The service is temporarily unavailable. Please try again later.');
}
