<?php
declare(strict_types=1);

// State is atomically replaced under a separate stable lock. Tickets preserve
// other in-flight checks and cannot settle activity in a later time window.
function login_rate_state(callable $action): mixed {
    $configured = getenv('LOGIN_RATE_LIMIT_DIR');
    $directory = $configured !== false ? $configured : dirname(__DIR__,2).'/.local/login-rate-limit';
    if ($directory === '' || (!is_dir($directory) && !@mkdir($directory,0700,true) && !is_dir($directory)))
        throw new RuntimeException('Sign-in protection storage is unavailable.');
    $resolved = realpath($directory);
    $web = realpath(dirname(__DIR__));
    $normalize = static fn(string $path): string => PHP_OS_FAMILY === 'Windows' ? strtolower($path) : $path;
    if ($resolved === false || $web === false || str_starts_with($normalize($resolved).DIRECTORY_SEPARATOR,$normalize($web).DIRECTORY_SEPARATOR))
        throw new RuntimeException('Sign-in protection storage must be outside the web root.');
    $ip = $_SERVER['REMOTE_ADDR'] ?? '';
    if (!filter_var($ip,FILTER_VALIDATE_IP)) $ip = 'unknown';
    $file = $resolved.DIRECTORY_SEPARATOR.hash('sha256',$ip).'.json';
    if (is_link($file) || is_link($file.'.lock')) throw new RuntimeException('Invalid sign-in protection storage.');
    $lock = @fopen($file.'.lock','c+');
    if ($lock === false) throw new RuntimeException('Sign-in protection storage is unavailable.');
    $temporary = null;
    try {
        if (!flock($lock,LOCK_EX)) throw new RuntimeException('Cannot lock sign-in protection storage.');
        $now = time();
        $changed = !file_exists($file);
        if ($changed) $state = ['start'=>$now,'failures'=>0,'users'=>[],'pending'=>[]];
        else {
            if (!is_file($file) || filesize($file) > 65536) throw new RuntimeException('Invalid sign-in protection state.');
            $raw = @file_get_contents($file);
            if ($raw === false || $raw === '') throw new RuntimeException('Invalid sign-in protection state.');
            $state = json_decode($raw,true,512,JSON_THROW_ON_ERROR);
        }
        if (!is_array($state) || !isset($state['start'],$state['failures'],$state['users'],$state['pending'])
            || !is_int($state['start']) || !is_int($state['failures']) || $state['failures'] < 0
            || !is_array($state['users']) || !is_array($state['pending']))
            throw new RuntimeException('Invalid sign-in protection state.');
        foreach ($state['users'] as $key=>$count) {
            if (!is_string($key) || !preg_match('/\A[a-f0-9]{64}\z/',$key) || !is_int($count) || $count < 0)
                throw new RuntimeException('Invalid sign-in protection state.');
        }
        foreach ($state['pending'] as $ticket=>$key) {
            if (!is_string($ticket) || !preg_match('/\A[a-f0-9]{32}\z/',$ticket)
                || !is_string($key) || !preg_match('/\A[a-f0-9]{64}\z/',$key))
                throw new RuntimeException('Invalid sign-in protection state.');
        }
        if ($now-$state['start'] >= 900) {
            $state = ['start'=>$now,'failures'=>0,'users'=>[],'pending'=>[]];
            $changed = true;
        }
        $result = $action($state,$now,$changed);
        if ($changed) {
            $encoded = json_encode($state,JSON_THROW_ON_ERROR);
            $temporary = $file.'.'.bin2hex(random_bytes(8)).'.tmp';
            $handle = @fopen($temporary,'x');
            if ($handle === false) throw new RuntimeException('Cannot save sign-in protection state.');
            try {
                $offset = 0;
                while ($offset < strlen($encoded)) {
                    $written = fwrite($handle,substr($encoded,$offset));
                    if ($written === false || $written === 0) throw new RuntimeException('Cannot save sign-in protection state.');
                    $offset += $written;
                }
                if (!fflush($handle) || !fsync($handle)) throw new RuntimeException('Cannot sync sign-in protection state.');
            } finally { fclose($handle); }
            if (!@rename($temporary,$file)) throw new RuntimeException('Cannot commit sign-in protection state.');
            $temporary = null;
        }
        return $result;
    } catch (JsonException $error) {
        throw new RuntimeException('Invalid sign-in protection state.',0,$error);
    } finally {
        if ($temporary !== null) @unlink($temporary);
        flock($lock,LOCK_UN);
        fclose($lock);
    }
}

function login_rate_reserve(string $username): array {
    $key = hash('sha256',strtolower($username));
    return login_rate_state(static function(array &$state,int $now,bool &$changed) use ($key): array {
        $inFlight = count(array_filter($state['pending'],static fn(string $user): bool => $user === $key));
        if ($state['failures']+count($state['pending']) >= 20 || ($state['users'][$key] ?? 0)+$inFlight >= 5)
            return ['retry_after'=>max(1,min(900,$state['start']+900-$now)),'ticket'=>null];
        $ticket = bin2hex(random_bytes(16));
        $state['pending'][$ticket] = $key;
        $changed = true;
        return ['retry_after'=>0,'ticket'=>$ticket];
    });
}

function login_rate_complete(string $ticket, string $outcome): void {
    if (!in_array($outcome,['success','failure','unavailable'],true)) throw new InvalidArgumentException('Invalid sign-in outcome.');
    login_rate_state(static function(array &$state,int $now,bool &$changed) use ($ticket,$outcome) {
        if (!isset($state['pending'][$ticket])) return null;
        $key = $state['pending'][$ticket];
        unset($state['pending'][$ticket]);
        if ($outcome === 'failure') {
            $state['failures']++;
            $state['users'][$key] = ($state['users'][$key] ?? 0)+1;
        } elseif ($outcome === 'success') unset($state['users'][$key]);
        $changed = true;
        return null;
    });
}
