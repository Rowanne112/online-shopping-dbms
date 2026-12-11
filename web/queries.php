<?php
declare(strict_types=1);
require_once __DIR__ . '/includes/auth_check.php';
$fail = static function (int $code, string $msg, array $hdrs = []): never {
    http_response_code($code);
    header('Content-Type: text/plain; charset=utf-8');
    foreach ($hdrs as $h) header($h);
    exit($msg);
};
if (!in_array($_SERVER['REQUEST_METHOD'] ?? 'GET', ['GET', 'HEAD'], true)) $fail(405, 'Method not allowed.', ['Allow: GET, HEAD']);
if ($currentUser['role'] !== 'admin') $fail(403, 'An administrator account is required to view shopping reports.');
header("Content-Security-Policy: default-src 'self'; img-src 'self' data:");
$reports = [
    '01_restock'            => ['Single table', 'Restock queue', 'Listed products with 30 units or fewer, sorted by stock then SKU.'],
    '02_category_directory' => ['Inner, outer and self joins', 'Category directory', 'Direct listings from active sellers per category, including roots and empty categories.'],
    '03_category_sales'     => ['Grouping and aggregation', 'Sales by category', 'Categories appearing in at least two paid or completed orders, ranked by checkout sales.'],
    '04_payment_timing'     => ['Date and time', 'Time to payment', 'Monthly count, earliest payment date, and mean minutes to payment for Nov–Dec 2026 orders.'],
    '05_large_orders'       => ['Scalar subquery', 'Above-average orders', 'Paid or completed orders strictly exceeding the mean qualifying order total.'],
    '06_alternatives'       => ['Correlated subquery', 'Lower-priced alternatives', 'Available products with a strictly cheaper available option in the same category.'],
    '07_shopping_sets'      => ['Set operations', 'Saved and in the cart', 'Native UNION, INTERSECT, and EXCEPT across user1 favorites and shopping cart.'],
    '08_receipt_lines'      => ['Multi-table join', 'Receipt lines', 'Paid or completed order lines with successful payments for user2 at checkout unit prices.'],
    '09_category_buyers'    => ['Relational division', 'Accessories buyers', 'Customers who bought every Accessories product across paid or completed orders.'],
];
$id = $_GET['q'] ?? array_key_first($reports);
if (!is_string($id) || !isset($reports[$id])) $fail(404, 'Query not found.');
[$technique, $title, $description] = $reports[$id];
$path = __DIR__ . '/../sql/member_e/' . $id . '.sql';
$sql = is_readable($path) ? file_get_contents($path) : false;
if ($sql === false || trim($sql) === '') $fail(503, 'The query is temporarily unavailable.');
$cols = $rows = [];
$truncated = $failed = false;
$res = null;
try {
    $conn->query('SET SESSION max_execution_time = 5000');
    $conn->begin_transaction(MYSQLI_TRANS_START_READ_ONLY);
    $res = $conn->query($sql, MYSQLI_USE_RESULT);
    if (!$res instanceof mysqli_result) throw new RuntimeException('Non-SELECT report.');
    $cols = $res->fetch_fields();
    while (count($rows) < 1000 && ($r = $res->fetch_row()) !== null) $rows[] = $r;
    $truncated = $res->fetch_row() !== null;
} catch (Throwable $e) {
    error_log("Shopping report {$id} failed: code " . $e->getCode());
    $failed = true;
} finally {
    if ($res instanceof mysqli_result) $res->free();
    try { $conn->rollback(); } catch (Throwable) {}
}
if ($failed) $fail(503, 'The query is temporarily unavailable.');
$n = count($rows);
$countLabel = $truncated ? "{$n}+ rows (first {$n})" : ($n === 1 ? '1 row' : "{$n} rows");
?>
<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title><?= escape_html($title) ?> | Shopping queries</title>
<link rel="stylesheet" href="assets/bootstrap.min.css"><link rel="stylesheet" href="assets/auth.css"><link rel="stylesheet" href="assets/app.css"></head><body>
<?php $navCurrent = 'queries'; require __DIR__ . '/includes/app_nav.php'; ?>
<div class="container-xl py-4"><div class="row g-4">
<nav class="col-lg-3" aria-label="Shopping queries"><h2 class="h6 mb-3">Query index</h2><div class="list-group list-group-flush border-top border-bottom">
<?php foreach ($reports as $key => [, $name]): ?><a class="list-group-item list-group-item-action<?= $key === $id ? ' active fw-semibold' : '' ?>" href="?q=<?= escape_html($key) ?>#report"<?= $key === $id ? ' aria-current="page"' : '' ?>><?= escape_html($name) ?></a><?php endforeach; ?>
</div></nav>
<main id="report" class="col-lg-9"><p class="eyebrow mb-2"><?= escape_html($technique) ?></p><h1 class="display-6 fw-semibold mb-2"><?= escape_html($title) ?></h1><p class="text-muted mb-4"><?= escape_html($description) ?></p>
<section class="mb-4" aria-labelledby="results"><div class="d-flex justify-content-between align-items-baseline mb-2"><h2 id="results" class="h6 mb-0">Results</h2><span class="text-muted small"><?= escape_html($countLabel) ?></span></div>
<?php if ($n === 0): ?><p class="text-muted">No matching rows.</p><?php else: ?><div class="table-responsive bg-white border rounded" tabindex="0" role="region" aria-labelledby="results"><table class="table table-sm table-hover mb-0"><thead class="table-light"><tr><?php foreach ($cols as $c): ?><th scope="col" class="font-monospace small px-3 py-2"><?= escape_html($c->name) ?></th><?php endforeach; ?></tr></thead><tbody>
<?php foreach ($rows as $r): ?><tr><?php foreach ($r as $v): ?><td class="px-3 py-2"><?= $v === null ? '<em class="text-muted">NULL</em>' : escape_html($v) ?></td><?php endforeach; ?></tr><?php endforeach; ?>
</tbody></table></div><?php endif; ?></section>
<section aria-labelledby="statement"><h2 id="statement" class="h6 mb-2">SQL statement</h2><pre class="bg-dark text-light p-3 rounded overflow-auto mb-0 small" tabindex="0"><code><?= escape_html(rtrim($sql)) ?></code></pre></section>
</main></div></div></body></html>
