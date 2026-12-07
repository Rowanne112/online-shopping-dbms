<?php
declare(strict_types=1);
require_once __DIR__ . '/includes/auth_check.php';

// The reports include several customers' purchases and saved products.
if ($currentUser['role'] !== 'admin') {
    http_response_code(403);
    exit('An administrator account is required to view shopping reports.');
}

$reports = [
    '01_restock' => ['Single table', 'Restock queue',
        'Which listed products have 30 units or fewer left? The lowest stock comes first, with SKU breaking ties.'],
    '02_category_directory' => ['Inner, outer and self joins', 'Category directory',
        'Count direct listings from active sellers. Joining categories to their parents shows the hierarchy. The left joins keep root and empty categories visible.'],
    '03_category_sales' => ['Grouping and aggregation', 'Sales by category',
        'Which categories appear in at least two paid or completed orders? Count each order once per category and rank sales by quantity times checkout price.'],
    '04_payment_timing' => ['Date and time', 'Time to payment',
        'For orders placed in November and December 2026, group successful payments on paid or completed orders by order month. Measure elapsed seconds before averaging in minutes.'],
    '05_large_orders' => ['Scalar subquery', 'Above-average orders',
        'Which paid or completed orders exceed the mean value of those orders? The summary view totals checkout lines, and the subquery supplies one benchmark for all orders.'],
    '06_alternatives' => ['Correlated subquery', 'Lower-priced alternatives',
        'Find listed, in-stock products with a cheaper listed, in-stock alternative. For each candidate, the inner query compares prices within its own category.'],
    '07_shopping_sets' => ['Set operations', 'Saved and in the cart',
        'For user1, UNION lists products on either list, INTERSECT finds products on both, and EXCEPT shows favorites still outside the cart. Each block compares product IDs.'],
    '08_receipt_lines' => ['Multi-table join', 'Receipt lines',
        'Trace user2 through shipping addresses to paid or completed orders with successful payments. Each row shows one receipt line at its checkout price.'],
    '09_category_buyers' => ['Relational division', 'Accessories buyers',
        'Which customers bought every Accessories product across paid or completed orders? A missing product rules a buyer out. An empty category yields no buyers.'],
];

$id = $_GET['q'] ?? array_key_first($reports);
if (!is_string($id) || !isset($reports[$id])) {
    http_response_code(404);
    exit('Query not found.');
}
[$technique, $title, $description] = $reports[$id];
$sql = file_get_contents(__DIR__ . '/../sql/member_e/' . $id . '.sql');
if ($sql === false) {
    http_response_code(503);
    exit('The query is temporarily unavailable.');
}
try {
    $result = $conn->query($sql);
} catch (mysqli_sql_exception $error) {
    error_log('Shopping report ' . $id . ' failed with code ' . $error->getCode());
    http_response_code(503);
    exit('The query is temporarily unavailable.');
}
?>
<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title><?= escape_html($title) ?> | Shopping queries</title>
    <link rel="stylesheet" href="assets/auth.css">
    <link rel="stylesheet" href="assets/queries.css">
</head>
<body>
<header class="site-header">
    <a class="brand" href="account.php"><span class="brand-symbol" aria-hidden="true">S</span>Online Shopping Platform</a>
    <a href="account.php">Your account</a>
</header>
<div class="query-layout">
    <nav class="query-nav" aria-label="Shopping queries">
        <h2>Query index</h2>
        <ol>
            <?php foreach ($reports as $key => [, $name]): ?>
                <li><a href="?q=<?= escape_html($key) ?>#report"<?= $key === $id ? ' aria-current="page"' : '' ?>>
                    <?= escape_html($name) ?>
                </a></li>
            <?php endforeach; ?>
        </ol>
    </nav>
    <main id="report">
        <p class="eyebrow"><?= escape_html($technique) ?></p>
        <h1><?= escape_html($title) ?></h1>
        <p class="query-description"><?= escape_html($description) ?></p>
        <section aria-labelledby="results">
            <div class="section-heading"><h2 id="results">Results</h2>
                <span><?= $result->num_rows ?> <?= $result->num_rows === 1 ? 'row' : 'rows' ?></span>
            </div>
            <?php if ($result->num_rows === 0): ?>
                <p>No matching rows.</p>
            <?php else: ?>
                <div class="result-scroll" tabindex="0" role="region" aria-labelledby="results">
                    <table>
                        <thead><tr>
                            <?php foreach ($result->fetch_fields() as $field): ?>
                                <th scope="col"><?= escape_html($field->name) ?></th>
                            <?php endforeach; ?>
                        </tr></thead>
                        <tbody>
                            <?php while ($row = $result->fetch_row()): ?>
                                <tr>
                                    <?php foreach ($row as $value): ?>
                                        <td><?= $value === null ? '<em>NULL</em>' : escape_html($value) ?></td>
                                    <?php endforeach; ?>
                                </tr>
                            <?php endwhile; ?>
                        </tbody>
                    </table>
                </div>
            <?php endif; ?>
        </section>
        <section aria-labelledby="statement">
            <div class="section-heading"><h2 id="statement">SQL statement</h2></div>
            <pre tabindex="0"><code><?= escape_html(rtrim($sql)) ?></code></pre>
        </section>
    </main>
</div>
</body>
</html>
