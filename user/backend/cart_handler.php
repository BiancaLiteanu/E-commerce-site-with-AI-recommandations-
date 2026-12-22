<?php
// user/backend/cart_handler.php
// Cosul de cumparaturi e stocat in sesiunea PHP, nu in baza de date
// Asta inseamna ca se reseteaza la logout sau la expirarea sesiunii
session_start();
header('Content-Type: application/json');

// Initializam cosul ca array gol daca e prima vizita
if (!isset($_SESSION['cart'])) {
    $_SESSION['cart'] = [];
}

$action = $_GET['action'] ?? ($_POST['action'] ?? '');
$response = ['success' => false, 'message' => 'Invalid action'];

switch ($action) {
    case 'add':
        $raw_data = file_get_contents("php://input");
        $data = json_decode($raw_data, true) ?? $_POST;
        
        $id = $data['id'] ?? '';
        $name = $data['name'] ?? '';
        $price = floatval($data['price'] ?? 0);
        $image = $data['image'] ?? '';
        
        if ($id) {
            // Daca produsul e deja in cos, crestem cantitatea; altfel adaugam un rand nou
            if (isset($_SESSION['cart'][$id])) {
                $_SESSION['cart'][$id]['quantity']++;
            } else {
                $_SESSION['cart'][$id] = [
                    'id' => $id,
                    'name' => $name,
                    'price' => $price,
                    'image' => $image,
                    'quantity' => 1
                ];
            }
            $response = ['success' => true, 'message' => 'Item added to cart', 'cartCount' => array_sum(array_column($_SESSION['cart'], 'quantity'))];
        } else {
            $response = ['success' => false, 'message' => 'Missing product ID'];
        }
        break;

    case 'remove':
        $id = $_POST['id'] ?? ($_GET['id'] ?? '');
        if ($id && isset($_SESSION['cart'][$id])) {
            unset($_SESSION['cart'][$id]);
            $response = ['success' => true, 'message' => 'Item removed from cart'];
        }
        break;

    case 'clear':
        $_SESSION['cart'] = [];
        $response = ['success' => true, 'message' => 'Cart cleared'];
        break;

    case 'get':
        $totalItems = array_sum(array_column($_SESSION['cart'], 'quantity'));
        $totalPrice = array_reduce($_SESSION['cart'], function($carry, $item) {
            return $carry + ($item['price'] * $item['quantity']);
        }, 0);
        
        $response = [
            'success' => true, 
            'cart' => array_values($_SESSION['cart']),
            'totalItems' => $totalItems,
            'totalPrice' => number_format($totalPrice, 2)
        ];
        break;
}

echo json_encode($response);
exit();
?>
