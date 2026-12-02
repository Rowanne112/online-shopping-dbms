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
        return $env !== false ? $env : (string) ($local[$key] ?? $default);
    };
    mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT);
    $connection = new mysqli($value('DB_HOST','127.0.0.1'), $value('DB_USER','root'),
        $value('DB_PASSWORD',''), $value('DB_NAME','online_shopping'), (int)$value('DB_PORT','3306'));
    $connection->set_charset('utf8mb4');
    return $connection;
}
try {
    $conn = db_connect(); // Retained for D's mysqli functions and pages.
} catch (mysqli_sql_exception | RuntimeException $error) {
    error_log('Shopping database connection unavailable; code ' . $error->getCode());
    http_response_code(503);
    exit('The service is temporarily unavailable. Please try again later.');
}
