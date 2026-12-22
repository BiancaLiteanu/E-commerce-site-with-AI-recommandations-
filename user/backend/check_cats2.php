<?php
require 'include/db.php';
$res = $conn->query("SELECT product_id, category, subcategory FROM processed_products WHERE product_id IN ('278821292', '455431833', '201963272', '311284828', '311283217', '311280452', '204848336')");
while($row = $res->fetch_assoc()) {
    echo $row['product_id'] . " - " . $row['category'] . " > " . $row['subcategory'] . "\n";
}
?>
