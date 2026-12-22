<?php
require 'include/db.php';
$res = $conn->query("SELECT * FROM product_similarities WHERE product_id = '204848336'");
while($row = $res->fetch_assoc()) {
    print_r($row);
}
?>
