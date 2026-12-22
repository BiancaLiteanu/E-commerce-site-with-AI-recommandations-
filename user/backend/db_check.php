<?php
require 'include/db.php';
$res = $conn->query('SHOW COLUMNS FROM processed_products');
while($row = $res->fetch_assoc()) {
    echo $row['Field'] . "\n";
}
?>
