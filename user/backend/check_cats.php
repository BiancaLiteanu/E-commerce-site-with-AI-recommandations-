<?php
require 'include/db.php';
$ids = ["278821292", "455431833", "201963272", "311284828", "311283217", "311280452", "204848336"];
$placeholders = implode(',', array_fill(0, count($ids), '?'));
$sql = "SELECT product_id, category, subcategory FROM processed_products WHERE product_id IN ($placeholders)";
$stmt = $conn->prepare($sql);
$stmt->bind_param(str_repeat('s', count($ids)), ...$ids);
$stmt->execute();
$res = $stmt->get_result();
while($row = $res->fetch_assoc()) {
    echo $row['product_id'] . " - " . $row['category'] . " > " . $row['subcategory'] . "\n";
}
?>
