<?php
require 'include/db.php';
$res = $conn->query('SELECT * FROM product_similarities LIMIT 5');
while($row = $res->fetch_assoc()) print_r($row);
?>
