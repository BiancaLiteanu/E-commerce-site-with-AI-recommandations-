<?php
// Pagina cosului de cumparaturi - citeste produsele direct din sesiunea PHP
session_start();

$cartItems = $_SESSION['cart'] ?? [];
// Calculam totalul inainte de a randare HTML
$totalPrice = 0;
foreach ($cartItems as $item) {
    $totalPrice += ($item['price'] * $item['quantity']);
}
?>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Your Shopping Cart</title>
    <link rel="stylesheet" href="style.css">
    <script src="https://kit.fontawesome.com/9b92096c7e.js" crossorigin="anonymous"></script>
    <style>
        .cart-container { max-width: 1000px; margin: 40px auto; padding: 20px; background: #fff; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }
        .cart-table { width: 100%; border-collapse: collapse; margin-top: 20px; }
        .cart-table th, .cart-table td { padding: 15px; border-bottom: 1px solid #ddd; text-align: left; }
        .cart-table th { background-color: #f8f9fa; color: #333; }
        .cart-item-img { width: 80px; height: 80px; object-fit: cover; border-radius: 4px; }
        .cart-summary { margin-top: 30px; text-align: right; font-size: 24px; font-weight: bold; color: #d9534f; }
        .checkout-btn { background-color: rgb(51,129,249); color: white; border: none; padding: 15px 30px; font-size: 18px; border-radius: 6px; cursor: pointer; margin-top: 20px; display: inline-block; text-decoration: none; }
        .checkout-btn:hover { background-color: #216be6; }
        .empty-cart { text-align: center; padding: 50px; color: #777; font-size: 18px; }
        .remove-btn { color: #d9534f; cursor: pointer; background: none; border: none; font-size: 16px; }
        .remove-btn:hover { text-decoration: underline; }
    </style>
</head>
<body style="background-color: aliceblue; font-family: Roboto, sans-serif; margin: 0;">

<header>
    <div class="heading">
        <div class="left-heading">
            <div class="logo">
                <a href="/user/frontend/index.php">
                    <img src="/images/pngtree-store-icon-in-line-style-png-image_1736161.jpg" alt="Logo"/>
                </a>
            </div>
        </div>
        <div class="right-heading">
            <a href="index.php" style="color: white; text-decoration: none; font-weight: bold; margin-right: 20px;"><i class="fas fa-arrow-left"></i> Back to Store</a>
        </div>
    </div>
</header>

<div class="cart-container">
    <h2><i class="fas fa-shopping-cart"></i> Your Shopping Cart</h2>
    
    <?php if (empty($cartItems)): ?>
        <div class="empty-cart">
            <i class="fas fa-box-open fa-4x" style="margin-bottom: 20px; color: #ccc;"></i><br>
            Your cart is currently empty.<br><br>
            <a href="index.php" class="checkout-btn">Start Shopping</a>
        </div>
    <?php else: ?>
        <table class="cart-table">
            <thead>
                <tr>
                    <th>Product</th>
                    <th>Name</th>
                    <th>Price</th>
                    <th>Quantity</th>
                    <th>Subtotal</th>
                    <th>Action</th>
                </tr>
            </thead>
            <tbody>
                <?php foreach ($cartItems as $id => $item): ?>
                    <tr>
                        <td><img src="<?= htmlspecialchars($item['image']) ?>" class="cart-item-img" alt="Product"></td>
                        <td style="font-weight: bold;"><?= htmlspecialchars($item['name']) ?></td>
                        <td><?= number_format($item['price'], 2) ?> LEI</td>
                        <td><?= (int)$item['quantity'] ?></td>
                        <td style="font-weight: bold;"><?= number_format($item['price'] * $item['quantity'], 2) ?> LEI</td>
                        <td>
                            <button class="remove-btn" onclick="removeItem('<?= htmlspecialchars($id) ?>')"><i class="fas fa-trash"></i> Remove</button>
                        </td>
                    </tr>
                <?php endforeach; ?>
            </tbody>
        </table>
        
        <div class="cart-summary">
            Total: <?= number_format($totalPrice, 2) ?> LEI
        </div>
        
        <div style="text-align: right;">
            <a href="#" class="checkout-btn"><i class="fas fa-credit-card"></i> Proceed to Checkout</a>
        </div>
    <?php endif; ?>
</div>

<script>
function removeItem(id) {
    if(confirm('Remove this item from your cart?')) {
        const formData = new URLSearchParams();
        formData.append('action', 'remove');
        formData.append('id', id);

        fetch('../backend/cart_handler.php', {
            method: 'POST',
            body: formData
        }).then(() => {
            window.location.reload();
        });
    }
}
</script>

</body>
</html>
