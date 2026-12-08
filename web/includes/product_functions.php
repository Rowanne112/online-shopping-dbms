<?php
declare(strict_types=1);

/** Member D Product helpers. Leaves C's db_functions.php untouched. */

function product_status_label(int $status): string
{
    return match ($status) {
        0 => 'Unlisted',
        1 => 'Listed',
        default => 'Unknown',
    };
}

function product_can_manage(array $user, array $product): bool
{
    return ($user['role'] ?? '') === 'admin'
        || (int)$user['user_id'] === (int)$product['seller_id'];
}

function product_categories(mysqli $conn): mysqli_result
{
    $stmt = $conn->prepare('SELECT category_id, parent_id, name FROM category ORDER BY name, category_id');
    $stmt->execute();
    return $stmt->get_result();
}

function product_category_exists(mysqli $conn, int $categoryId): bool
{
    $stmt = $conn->prepare('SELECT category_id FROM category WHERE category_id=? LIMIT 1');
    $stmt->bind_param('i', $categoryId);
    $stmt->execute();
    $row = $stmt->get_result()->fetch_assoc();
    $stmt->close();
    return $row !== null;
}

function product_list(mysqli $conn, string $keyword, int $categoryId, bool $includeAll): mysqli_result
{
    $sql = 'SELECT p.product_id, p.seller_id, p.category_id, p.sku, p.title, p.description,
                   p.specification, p.price, p.stock, p.status, p.post_time,
                   c.name AS category_name, u.username AS seller
            FROM product p
            JOIN category c ON p.category_id = c.category_id
            JOIN `user` u ON p.seller_id = u.user_id
            WHERE 1=1';
    $types = '';
    $params = [];
    if (!$includeAll) {
        $sql .= ' AND p.status = 1';
    }
    if ($keyword !== '') {
        $sql .= ' AND p.title LIKE ?';
        $types .= 's';
        $params[] = '%' . $keyword . '%';
    }
    if ($categoryId > 0) {
        $sql .= ' AND p.category_id = ?';
        $types .= 'i';
        $params[] = $categoryId;
    }
    $sql .= ' ORDER BY p.post_time DESC, p.product_id DESC';
    $stmt = $conn->prepare($sql);
    if ($params) {
        $stmt->bind_param($types, ...$params);
    }
    $stmt->execute();
    return $stmt->get_result();
}

function product_get(mysqli $conn, int $productId): ?array
{
    $stmt = $conn->prepare(
        'SELECT p.product_id, p.seller_id, p.category_id, p.sku, p.title, p.description,
                p.specification, p.price, p.stock, p.status, p.post_time,
                c.name AS category_name, u.username AS seller
         FROM product p
         JOIN category c ON p.category_id = c.category_id
         JOIN `user` u ON p.seller_id = u.user_id
         WHERE p.product_id=? LIMIT 1'
    );
    $stmt->bind_param('i', $productId);
    $stmt->execute();
    $row = $stmt->get_result()->fetch_assoc();
    $stmt->close();
    return $row ?: null;
}

function product_references(mysqli $conn, int $productId): array
{
    $stmt = $conn->prepare(
        'SELECT (SELECT COUNT(*) FROM order_item WHERE product_id=?) AS order_count,
                (SELECT COUNT(*) FROM favorite WHERE product_id=?) AS favorite_count,
                (SELECT COUNT(*) FROM cart WHERE product_id=?) AS cart_count'
    );
    $stmt->bind_param('iii', $productId, $productId, $productId);
    $stmt->execute();
    $row = $stmt->get_result()->fetch_assoc() ?: [];
    $stmt->close();
    return [
        'order_count' => (int)($row['order_count'] ?? 0),
        'favorite_count' => (int)($row['favorite_count'] ?? 0),
        'cart_count' => (int)($row['cart_count'] ?? 0),
    ];
}

function product_delete_block_message(array $refs): ?string
{
    $parts = [];
    if ($refs['order_count'] > 0) {
        $parts[] = $refs['order_count'] . ' order line(s)';
    }
    if ($refs['favorite_count'] > 0) {
        $parts[] = $refs['favorite_count'] . ' favorite record(s)';
    }
    if ($refs['cart_count'] > 0) {
        $parts[] = $refs['cart_count'] . ' cart record(s)';
    }
    if (!$parts) {
        return null;
    }
    return 'Cannot delete this product because it is referenced by ' . implode(', ', $parts) . '.';
}

function product_constraint_message(mysqli_sql_exception $error): string
{
    return match ($error->getCode()) {
        1062 => 'A product with this SKU already exists.',
        1451 => 'Cannot delete this product because it is referenced by existing records.',
        1452 => 'Please choose a valid category.',
        3819 => 'The submitted values violate a product constraint.',
        default => 'The product could not be saved. Please check your input.',
    };
}

function product_read_fields(array $source): array
{
    $priceRaw = trim(input_string($source, 'price'));
    $stockRaw = trim(input_string($source, 'stock'));
    $statusRaw = trim(input_string($source, 'status'));
    return [
        'sku' => trim(input_string($source, 'sku')),
        'title' => trim(input_string($source, 'title')),
        'description' => trim(input_string($source, 'description')),
        'specification' => trim(input_string($source, 'specification')),
        'category_id' => (int)input_string($source, 'category_id'),
        'price_raw' => $priceRaw,
        'stock_raw' => $stockRaw,
        'status_raw' => $statusRaw,
        'price' => is_numeric($priceRaw) ? round((float)$priceRaw, 2) : null,
        'stock' => preg_match('/^-?\d+$/', $stockRaw) === 1 ? (int)$stockRaw : null,
        'status' => preg_match('/^[01]$/', $statusRaw) === 1 ? (int)$statusRaw : null,
    ];
}

function product_validate(mysqli $conn, array $fields): array
{
    $errors = [];
    if ($fields['sku'] === '' || strlen($fields['sku']) > 40
        || preg_match('/^[A-Za-z0-9][A-Za-z0-9._-]{0,39}$/', $fields['sku']) !== 1) {
        $errors[] = 'SKU is required, at most 40 characters, and may use letters, digits, dots, hyphens or underscores.';
    }
    if ($fields['title'] === '' || strlen($fields['title']) > 128) {
        $errors[] = 'Title is required and must be at most 128 characters.';
    }
    if ($fields['description'] === '') {
        $errors[] = 'Description is required.';
    }
    if (strlen($fields['specification']) > 255) {
        $errors[] = 'Specification must be at most 255 characters.';
    }
    if ($fields['category_id'] <= 0 || !product_category_exists($conn, $fields['category_id'])) {
        $errors[] = 'Please select a valid category.';
    }
    if ($fields['price'] === null || $fields['price'] <= 0) {
        $errors[] = 'Price must be greater than zero.';
    }
    if ($fields['stock'] === null) {
        $errors[] = 'Stock must be a whole number.';
    } elseif ($fields['stock'] < 0) {
        $errors[] = 'Stock cannot be negative.';
    }
    if ($fields['status'] === null) {
        $errors[] = 'Please choose Listed or Unlisted.';
    }
    return $errors;
}

function product_create(mysqli $conn, int $sellerId, array $fields): array
{
    try {
        $stmt = $conn->prepare(
            'INSERT INTO product (seller_id, category_id, sku, title, description, specification, price, stock, status)
             VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)'
        );
        $stmt->bind_param(
            'iissssdii',
            $sellerId,
            $fields['category_id'],
            $fields['sku'],
            $fields['title'],
            $fields['description'],
            $fields['specification'],
            $fields['price'],
            $fields['stock'],
            $fields['status']
        );
        $stmt->execute();
        $id = (int)$conn->insert_id;
        $stmt->close();
        return ['ok' => true, 'id' => $id];
    } catch (mysqli_sql_exception $error) {
        error_log('Product create failed; code ' . $error->getCode());
        return ['ok' => false, 'error' => product_constraint_message($error)];
    }
}

function product_update(mysqli $conn, int $productId, array $fields): array
{
    try {
        $stmt = $conn->prepare(
            'UPDATE product
             SET category_id=?, sku=?, title=?, description=?, specification=?, price=?, stock=?, status=?
             WHERE product_id=?'
        );
        $stmt->bind_param(
            'issssdiii',
            $fields['category_id'],
            $fields['sku'],
            $fields['title'],
            $fields['description'],
            $fields['specification'],
            $fields['price'],
            $fields['stock'],
            $fields['status'],
            $productId
        );
        $stmt->execute();
        $stmt->close();
        return ['ok' => true];
    } catch (mysqli_sql_exception $error) {
        error_log('Product update failed; code ' . $error->getCode());
        return ['ok' => false, 'error' => product_constraint_message($error)];
    }
}

function product_delete(mysqli $conn, int $productId): array
{
    try {
        $stmt = $conn->prepare('DELETE FROM product WHERE product_id=?');
        $stmt->bind_param('i', $productId);
        $stmt->execute();
        $affected = $stmt->affected_rows;
        $stmt->close();
        if ($affected < 1) {
            return ['ok' => false, 'error' => 'Product not found.'];
        }
        return ['ok' => true];
    } catch (mysqli_sql_exception $error) {
        error_log('Product delete failed; code ' . $error->getCode());
        return ['ok' => false, 'error' => product_constraint_message($error)];
    }
}
