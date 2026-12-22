<?php
$output = '["278821292", "455431833", "201963272", "311284828", "311283217", "311280452", "204848336"]';
$jsonStartIndex = strpos($output, '["');
$jsonEndIndex = strrpos($output, ']');
$jsonStr = substr($output, $jsonStartIndex, $jsonEndIndex - $jsonStartIndex + 1);
$productIds = json_decode($jsonStr, true);

require 'include/db.php';

$placeholders = implode(',', array_fill(0, count($productIds), '?'));
$sql = "SELECT * FROM processed_products WHERE product_id IN ($placeholders)";
$stmt = $conn->prepare($sql);

if (!$stmt) {
    echo "Prepare failed: " . $conn->error;
    exit;
}

$types = str_repeat('s', count($productIds));
$stmt->bind_param($types, ...$productIds);
$stmt->execute();
$result = $stmt->get_result();

$products = [];
while ($row = $result->fetch_assoc()) {
    $products[] = $row;
}
echo json_encode(['products' => $products]);
?>
