<?php
// Cauta produse dupa cuvinte cheie in nume sau descriere
ini_set('display_errors', 0);
ini_set('log_errors', 1);
require './include/db.php';

header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');

if($_SERVER['REQUEST_METHOD'] === "GET") {
    $search = isset($_GET['q']) ? $_GET['q'] : '';

    if (empty($search)) {
        echo json_encode(['products' => []]);
        exit();
    }

    // % inainte si dupa = cautam cuvantul oriunde in text, nu doar la inceput
    $likeSearch = '%' . $search . '%';
    
    $stmt = $conn->prepare("SELECT * FROM processed_products WHERE name LIKE ? OR description LIKE ?");
    $stmt->bind_param("ss", $likeSearch, $likeSearch);
    $stmt->execute();
    $result = $stmt->get_result();
    
    $products = array();
    while($row = $result->fetch_assoc()) {
        array_push($products, $row);
    }
    
    echo json_encode(['products' => $products]);
    exit();
}
?>
