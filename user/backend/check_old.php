<?php
require 'include/db.php';
$res = $conn->query("SELECT * FROM processed_products WHERE images LIKE '%0219412400_1_1_1.jpg%'");
while($row = $res->fetch_assoc()) print_r($row);
?>
