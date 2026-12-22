<?php
require 'd:/xampp/htdocs/user/backend/include/db.php';

echo "Categories:\n";
$res = $conn->query("SELECT * FROM category");
if($res) {
    while($row = $res->fetch_assoc()) {
        print_r($row);
    }
}

echo "\nTables:\n";
$res = $conn->query("SHOW TABLES");
if($res) {
    while($row = $res->fetch_row()) {
        echo $row[0] . "\n";
    }
}
