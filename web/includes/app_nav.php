<?php
declare(strict_types=1);
/** Signed-in header. Set $navCurrent to account|product|queries before including. */
$navCurrent = $navCurrent ?? '';
$navRole = $currentUser['role'] ?? ($_SESSION['role'] ?? '');
$navAdmin = $navRole === 'admin';
?>
<header class="site-header">
    <a class="brand" href="account.php"><span class="brand-symbol" aria-hidden="true">S</span>Online Shopping Platform</a>
    <nav class="header-actions" aria-label="Main">
        <a href="account.php"<?= $navCurrent === 'account' ? ' aria-current="page"' : '' ?>>Your account</a>
        <a href="product.php?action=list"<?= $navCurrent === 'product' ? ' aria-current="page"' : '' ?>>Products</a>
        <?php if ($navAdmin): ?>
            <a href="queries.php"<?= $navCurrent === 'queries' ? ' aria-current="page"' : '' ?>>Reports</a>
        <?php endif; ?>
        <form method="post" action="logout.php">
            <input type="hidden" name="csrf_token" value="<?= csrf_token() ?>">
            <button class="btn btn-outline-secondary btn-sm" type="submit">Sign out</button>
        </form>
    </nav>
</header>
