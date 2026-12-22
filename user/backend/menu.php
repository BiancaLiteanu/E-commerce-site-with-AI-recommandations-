<?php
require './include/db.php';

header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');

if($_SERVER['REQUEST_METHOD'] === "GET") {
    $stmt = "SELECT name FROM category WHERE status = 1;";
    
    if($result = $conn->query($stmt)) {
        $arr = array();
        
       
        while($row = $result->fetch_assoc()) {
           
            array_push($arr, $row['name']);
        }
        
        echo json_encode(['categories' => $arr]);
    } else {
        http_response_code(500);
        echo json_encode(['error' => 'Something went wrong with the query!']);
    }
    exit();
}