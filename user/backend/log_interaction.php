<?php
// user/backend/log_interaction.php
// Logs user click/buy interactions into customer_behaviour table
// and fires the async ML pipeline to regenerate recommendations.

session_start();
ini_set('display_errors', 0);
ini_set('log_errors', 1);
require './include/db.php';

header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');
header('Access-Control-Allow-Methods: POST');
header('Access-Control-Allow-Headers: Content-Type');

if ($_SERVER['REQUEST_METHOD'] === 'OPTIONS') {
    http_response_code(200);
    exit();
}

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    echo json_encode(['success' => false, 'message' => 'POST only']);
    exit();
}

$raw = file_get_contents('php://input');
$data = json_decode($raw, true);

$user_id = intval($data['user_id'] ?? 0);
$product_id = trim($data['product_id'] ?? '');
$action = trim($data['action'] ?? '');

// Acceptam doar actiuni valide - click sau buy
if ($user_id <= 0 || empty($product_id) || !in_array($action, ['click', 'buy'])) {
    echo json_encode(['success' => false, 'message' => 'Invalid parameters']);
    exit();
}

$now = date('Y-m-d H:i:s');

try {
    if ($action === 'click') {
        // ON DUPLICATE KEY UPDATE: daca userul a mai dat click pe acelasi produs, incrementam contorul in loc sa cream un rand nou
        $stmt = $conn->prepare("
            INSERT INTO customer_behaviour (customer_id, product_id, times_clicked, times_purchased, last_clicked, last_purchased)
            VALUES (?, ?, 1, 0, ?, NULL)
            ON DUPLICATE KEY UPDATE
                times_clicked = times_clicked + 1,
                last_clicked = ?
        ");
        $stmt->bind_param("isss", $user_id, $product_id, $now, $now);
    } else {
        // action === 'buy'
        $stmt = $conn->prepare("
            INSERT INTO customer_behaviour (customer_id, product_id, times_clicked, times_purchased, last_clicked, last_purchased)
            VALUES (?, ?, 0, 1, NULL, ?)
            ON DUPLICATE KEY UPDATE
                times_purchased = times_purchased + 1,
                last_purchased = ?
        ");
        $stmt->bind_param("isss", $user_id, $product_id, $now, $now);
    }
    $stmt->execute();

    // Fire the async pipeline (export CSV -> run python -> reimport recommendations)
    // Use popen to run it in background so the browser doesn't wait
    $phpPath = 'D:\\xampp\\php\\php.exe';
    $pipelineScript = __DIR__ . '\\run_pipeline.php';
    pclose(popen("start /B \"\" \"$phpPath\" \"$pipelineScript\"", 'r'));

    echo json_encode(['success' => true, 'message' => "$action logged for product $product_id"]);
} catch (Exception $e) {
    echo json_encode(['success' => false, 'message' => $e->getMessage()]);
}
?>
