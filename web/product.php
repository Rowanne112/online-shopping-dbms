<?php
declare(strict_types=1);
require_once __DIR__ . '/includes/auth_check.php';
require_once __DIR__ . '/includes/product_functions.php';

$isAdmin = $currentUser['role'] === 'admin';
$action = input_string($_GET, 'action');
if (!in_array($action, ['list', 'add', 'edit', 'delete'], true)) {
    $action = 'list';
}

$errors = [];
$notice = '';
$noticeMap = [
    'created' => 'Product created successfully.',
    'updated' => 'Product updated successfully.',
    'deleted' => 'Product deleted successfully.',
];
$flash = input_string($_GET, 'notice');
if (isset($noticeMap[$flash])) {
    $notice = $noticeMap[$flash];
}

$editRow = null;
$fields = product_read_fields($_POST);

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    if (!csrf_valid($_POST['csrf_token'] ?? null)) {
        http_response_code(403);
        $errors[] = 'Your form has expired. Please try again.';
        $action = $action === 'delete' ? 'list' : $action;
    } elseif ($action === 'add') {
        $errors = product_validate($conn, $fields);
        if (!$errors) {
            $result = product_create($conn, (int)$currentUser['user_id'], $fields);
            if ($result['ok']) {
                header('Location: product.php?action=list&notice=created', true, 303);
                exit;
            }
            $errors[] = $result['error'];
        }
    } elseif ($action === 'edit') {
        $productId = (int)input_string($_POST, 'product_id');
        if ($productId <= 0) {
            $productId = (int)input_string($_GET, 'id');
        }
        $editRow = product_get($conn, $productId);
        if ($editRow === null) {
            $errors[] = 'Product not found.';
            $action = 'list';
        } elseif (!product_can_manage($currentUser, $editRow)) {
            $errors[] = 'Permission denied: only the seller or an administrator can edit this product.';
            $action = 'list';
            $editRow = null;
        } else {
            $errors = product_validate($conn, $fields);
            if (!$errors) {
                $result = product_update($conn, $productId, $fields);
                if ($result['ok']) {
                    header('Location: product.php?action=list&notice=updated', true, 303);
                    exit;
                }
                $errors[] = $result['error'];
            }
        }
    } elseif ($action === 'delete') {
        $productId = (int)input_string($_POST, 'product_id');
        $target = product_get($conn, $productId);
        if ($target === null) {
            $errors[] = 'Product not found.';
        } elseif (!product_can_manage($currentUser, $target)) {
            $errors[] = 'Permission denied: only the seller or an administrator can delete this product.';
        } else {
            $blocked = product_delete_block_message(product_references($conn, $productId));
            if ($blocked !== null) {
                $errors[] = $blocked;
            } else {
                $result = product_delete($conn, $productId);
                if ($result['ok']) {
                    header('Location: product.php?action=list&notice=deleted', true, 303);
                    exit;
                }
                $errors[] = $result['error'];
            }
        }
        $action = 'list';
    }
}

if ($action === 'edit' && $_SERVER['REQUEST_METHOD'] !== 'POST') {
    $productId = (int)input_string($_GET, 'id');
    $editRow = product_get($conn, $productId);
    if ($editRow === null) {
        $errors[] = 'Product not found.';
        $action = 'list';
    } elseif (!product_can_manage($currentUser, $editRow)) {
        $errors[] = 'Permission denied: only the seller or an administrator can edit this product.';
        $action = 'list';
        $editRow = null;
    } else {
        $fields = [
            'sku' => $editRow['sku'],
            'title' => $editRow['title'],
            'description' => $editRow['description'],
            'specification' => (string)$editRow['specification'],
            'category_id' => (int)$editRow['category_id'],
            'price_raw' => (string)$editRow['price'],
            'stock_raw' => (string)$editRow['stock'],
            'status_raw' => (string)$editRow['status'],
            'price' => (float)$editRow['price'],
            'stock' => (int)$editRow['stock'],
            'status' => (int)$editRow['status'],
        ];
    }
}

if ($action === 'delete' && $_SERVER['REQUEST_METHOD'] !== 'POST') {
    $action = 'list';
}

$keyword = trim(input_string($_GET, 'q'));
$categoryId = (int)input_string($_GET, 'category_id');
$scope = ($isAdmin && input_string($_GET, 'scope') === 'all') ? 'all' : 'active';
$items = [];
if ($action === 'list') {
    $result = product_list($conn, $keyword, $categoryId, $scope === 'all');
    while ($row = $result->fetch_assoc()) {
        $items[] = $row;
    }
}

function product_selected($current, $expected): string
{
    return (string)$current === (string)$expected ? ' selected' : '';
}

function product_field_error(array $errors, string $needle): ?string
{
    foreach ($errors as $error) {
        if (stripos($error, $needle) !== false) {
            return $error;
        }
    }
    return null;
}
?>
<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Product management | Online Shopping Platform</title>
    <link rel="stylesheet" href="assets/bootstrap.min.css">
    <link rel="stylesheet" href="assets/auth.css">
    <link rel="stylesheet" href="assets/app.css">
    <link rel="stylesheet" href="css/product.css">
</head>
<body>
<?php $navCurrent = 'product'; require __DIR__ . '/includes/app_nav.php'; ?>
<main class="container product-layout">
    <p class="eyebrow">Catalogue</p>
    <div class="product-heading">
        <h1>Product management</h1>
        <span class="role-badge"><?= $isAdmin ? 'Administrator' : 'Customer' ?></span>
    </div>
    <p class="product-intro">Filter, add and update listings. Sellers can change only their own products; administrators can review every status.</p>

    <?php if ($notice !== ''): ?>
        <div class="alert alert-success product-banner" role="status"><?= escape_html($notice) ?></div>
    <?php endif; ?>
    <?php if ($errors): ?>
        <div class="alert alert-danger product-banner" id="product-errors" role="alert" tabindex="-1">
            <strong>There is a problem</strong>
            <ul>
                <?php foreach ($errors as $error): ?>
                    <li><?= escape_html($error) ?></li>
                <?php endforeach; ?>
            </ul>
        </div>
    <?php endif; ?>

    <?php if ($action === 'add' || $action === 'edit'): ?>
        <?php
            $isEdit = $action === 'edit';
            $errSku = product_field_error($errors, 'SKU');
            $errTitle = product_field_error($errors, 'Title');
            $errDescription = product_field_error($errors, 'Description');
            $errSpec = product_field_error($errors, 'Specification');
            $errCategory = product_field_error($errors, 'category');
            $errPrice = product_field_error($errors, 'Price');
            $errStock = product_field_error($errors, 'Stock');
            $errStatus = product_field_error($errors, 'Listed or Unlisted');
        ?>
        <div class="product-form">
            <h2><?= $isEdit ? 'Edit product' : 'Add product' ?></h2>
            <p class="hint"><?= $isEdit
                ? 'Seller: ' . escape_html((string)$editRow['seller']) . ' · SKU stays unique across the catalogue.'
                : 'The signed-in account becomes the seller. SKU must be unique.' ?></p>
            <form method="post" action="<?= $isEdit
                ? 'product.php?action=edit&id=' . (int)$editRow['product_id']
                : 'product.php?action=add' ?>">
                <input type="hidden" name="csrf_token" value="<?= csrf_token() ?>">
                <?php if ($isEdit): ?>
                    <input type="hidden" name="product_id" value="<?= (int)$editRow['product_id'] ?>">
                <?php endif; ?>
                <label class="form-label" for="sku">SKU</label>
                <input class="form-control" id="sku" name="sku" maxlength="40" required
                       value="<?= escape_html($fields['sku']) ?>"
                       aria-describedby="sku-help<?= $errSku ? ' sku-error' : '' ?>"
                       <?= $errSku ? 'aria-invalid="true"' : '' ?>>
                <p class="field-help" id="sku-help">Letters, digits, dots, hyphens or underscores. At most 40 characters.</p>
                <?php if ($errSku): ?><p class="field-error" id="sku-error"><?= escape_html($errSku) ?></p><?php endif; ?>
                <label class="form-label" for="title">Title</label>
                <input class="form-control" id="title" name="title" maxlength="128" required
                       value="<?= escape_html($fields['title']) ?>"
                       <?= $errTitle ? 'aria-invalid="true" aria-describedby="title-error"' : '' ?>>
                <?php if ($errTitle): ?><p class="field-error" id="title-error"><?= escape_html($errTitle) ?></p><?php endif; ?>
                <label class="form-label" for="description">Description</label>
                <textarea class="form-control" id="description" name="description" rows="4" required
                          <?= $errDescription ? 'aria-invalid="true" aria-describedby="description-error"' : '' ?>><?= escape_html($fields['description']) ?></textarea>
                <?php if ($errDescription): ?><p class="field-error" id="description-error"><?= escape_html($errDescription) ?></p><?php endif; ?>
                <label class="form-label" for="specification">Specification</label>
                <input class="form-control" id="specification" name="specification" maxlength="255"
                       value="<?= escape_html($fields['specification']) ?>">
                <?php if ($errSpec): ?><p class="field-error"><?= escape_html($errSpec) ?></p><?php endif; ?>
                <label class="form-label" for="category_id">Category</label>
                <select class="form-control" id="category_id" name="category_id" required
                        <?= $errCategory ? 'aria-invalid="true" aria-describedby="category-error"' : '' ?>>
                    <option value="0">Select a category</option>
                    <?php $categories = product_categories($conn); while ($category = $categories->fetch_assoc()): ?>
                        <option value="<?= (int)$category['category_id'] ?>"<?= product_selected($fields['category_id'], $category['category_id']) ?>>
                            <?= escape_html($category['name']) ?>
                        </option>
                    <?php endwhile; ?>
                </select>
                <?php if ($errCategory): ?><p class="field-error" id="category-error"><?= escape_html($errCategory) ?></p><?php endif; ?>
                <div class="form-grid">
                    <div>
                        <label class="form-label" for="price">Price</label>
                        <input class="form-control" id="price" name="price" type="number" step="0.01" min="0.01" required
                               value="<?= escape_html($fields['price_raw']) ?>"
                               <?= $errPrice ? 'aria-invalid="true" aria-describedby="price-error"' : '' ?>>
                        <?php if ($errPrice): ?><p class="field-error" id="price-error"><?= escape_html($errPrice) ?></p><?php endif; ?>
                    </div>
                    <div>
                        <label class="form-label" for="stock">Stock</label>
                        <input class="form-control" id="stock" name="stock" type="number" step="1" min="0" required
                               value="<?= escape_html($fields['stock_raw']) ?>"
                               <?= $errStock ? 'aria-invalid="true" aria-describedby="stock-error"' : '' ?>>
                        <?php if ($errStock): ?><p class="field-error" id="stock-error"><?= escape_html($errStock) ?></p><?php endif; ?>
                    </div>
                    <div>
                        <label class="form-label" for="status">Status</label>
                        <select class="form-control" id="status" name="status">
                            <option value="1"<?= product_selected($fields['status_raw'] !== '' ? $fields['status_raw'] : '1', '1') ?>>Listed</option>
                            <option value="0"<?= product_selected($fields['status_raw'], '0') ?>>Unlisted</option>
                        </select>
                        <?php if ($errStatus): ?><p class="field-error"><?= escape_html($errStatus) ?></p><?php endif; ?>
                    </div>
                </div>
                <div class="form-actions">
                    <button class="btn btn-primary" type="submit"><?= $isEdit ? 'Save changes' : 'Create product' ?></button>
                    <a class="btn btn-outline-secondary" href="product.php?action=list">Cancel</a>
                </div>
            </form>
        </div>
    <?php else: ?>
        <div class="product-toolbar">
            <form class="filter" method="get" action="product.php">
                <input type="hidden" name="action" value="list">
                <div class="filter-field search">
                    <label class="form-label" for="q">Search</label>
                    <input class="form-control" id="q" type="search" name="q" placeholder="Search by title" value="<?= escape_html($keyword) ?>">
                </div>
                <div class="filter-field">
                    <label class="form-label" for="filter-category">Category</label>
                    <select class="form-control" id="filter-category" name="category_id">
                        <option value="0">All categories</option>
                        <?php $categories = product_categories($conn); while ($category = $categories->fetch_assoc()): ?>
                            <option value="<?= (int)$category['category_id'] ?>"<?= product_selected($categoryId, $category['category_id']) ?>>
                                <?= escape_html($category['name']) ?>
                            </option>
                        <?php endwhile; ?>
                    </select>
                </div>
                <?php if ($isAdmin): ?>
                    <div class="filter-field">
                        <label class="form-label" for="filter-scope">Status</label>
                        <select class="form-control" id="filter-scope" name="scope">
                            <option value="active"<?= product_selected($scope, 'active') ?>>Listed only</option>
                            <option value="all"<?= product_selected($scope, 'all') ?>>All statuses</option>
                        </select>
                    </div>
                <?php endif; ?>
                <div class="filter-actions">
                    <button class="btn btn-primary" type="submit">Apply filters</button>
                    <a class="btn btn-outline-secondary" href="product.php?action=list">Reset</a>
                </div>
            </form>
            <a class="btn btn-primary toolbar-cta" href="product.php?action=add">Add product</a>
        </div>
        <p class="hint"><?= $scope === 'all' ? 'Showing every status.' : 'Showing listed products only.' ?>
            <?= count($items) === 1 ? '1 row.' : count($items) . ' rows.' ?></p>
        <div class="product-table-wrap" tabindex="0" role="region" aria-label="Product listings">
            <table class="product-table">
                <thead>
                <tr>
                    <th>ID</th><th>SKU</th><th>Title</th><th>Category</th><th>Seller</th>
                    <th>Price</th><th>Stock</th><th>Status</th><th>Posted</th><th>Actions</th>
                </tr>
                </thead>
                <tbody>
                <?php if ($items): ?>
                    <?php foreach ($items as $row): ?>
                        <?php $canManage = product_can_manage($currentUser, $row); ?>
                        <tr>
                            <td class="id"><?= (int)$row['product_id'] ?></td>
                            <td class="sku"><?= escape_html($row['sku']) ?></td>
                            <td class="title-cell"><?= escape_html($row['title']) ?></td>
                            <td><?= escape_html($row['category_name']) ?></td>
                            <td><?= escape_html($row['seller']) ?></td>
                            <td class="price"><?= number_format((float)$row['price'], 2) ?></td>
                            <td class="stock<?= (int)$row['stock'] === 0 ? ' stock-low' : '' ?>"><?= (int)$row['stock'] ?></td>
                            <td><span class="status-pill <?= (int)$row['status'] === 1 ? 'listed' : 'unlisted' ?>"><?= escape_html(product_status_label((int)$row['status'])) ?></span></td>
                            <td><?= escape_html($row['post_time']) ?></td>
                            <td class="ops">
                                <?php if ($canManage): ?>
                                    <a class="mini-link" href="product.php?action=edit&id=<?= (int)$row['product_id'] ?>">Edit</a>
                                    <form class="inline-form" method="post" action="product.php?action=delete"
                                          onsubmit="return confirm('Delete this product? This cannot be undone.');">
                                        <input type="hidden" name="csrf_token" value="<?= csrf_token() ?>">
                                        <input type="hidden" name="product_id" value="<?= (int)$row['product_id'] ?>">
                                        <button class="btn btn-danger btn-sm" type="submit">Delete</button>
                                    </form>
                                <?php else: ?>
                                    <span class="muted">Read only</span>
                                <?php endif; ?>
                            </td>
                        </tr>
                    <?php endforeach; ?>
                <?php else: ?>
                    <tr><td class="empty" colspan="10">
                        <div class="empty-state">
                            <span>No products match the current filters.</span>
                            <a href="product.php?action=add">Add product</a>
                        </div>
                    </td></tr>
                <?php endif; ?>
                </tbody>
            </table>
        </div>
    <?php endif; ?>
</main>
<footer class="site-footer">Online Shopping Platform <span>Product catalogue for the course project.</span></footer>
<?php if ($errors): ?>
<script>document.getElementById('product-errors')?.focus();</script>
<?php endif; ?>
</body>
</html>
