<?php
require 'include/db.php';
$res = $conn->query('SELECT COUNT(*) as c FROM product_similarities');
$row = $res->fetch_assoc();
echo "Rows: " . $row['c'] . "\n";
?>
