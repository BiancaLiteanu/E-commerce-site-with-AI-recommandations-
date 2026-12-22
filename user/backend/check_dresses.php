<?php
require 'include/db.php';
$res = $conn->query("SELECT product_id FROM processed_products WHERE category='Woman' AND subcategory='Dresses' LIMIT 10");
$arr = [];
while($row = $res->fetch_assoc()) $arr[] = $row['product_id'];
echo implode(", ", $arr);
?>
