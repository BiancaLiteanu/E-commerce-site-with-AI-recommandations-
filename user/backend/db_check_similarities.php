<?php
require 'include/db.php';
$res = $conn->query('SHOW COLUMNS FROM product_similarities');
while($row = $res->fetch_assoc()) {
    echo $row['Field'] . "\n";
}
?>
