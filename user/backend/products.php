<?php
// Returneaza produsele dintr-o categorie si subcategorie date ca parametri GET
ini_set('display_errors', 0);
ini_set('log_errors', 1);
require './include/db.php';

header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');

if($_SERVER['REQUEST_METHOD'] === "GET") {
    $category = isset($_GET['category']) ? $_GET['category'] : '';
    $subcategory = isset($_GET['subcategory']) ? $_GET['subcategory'] : '';

    // Folosim prepared statement ca sa evitam SQL injection
    $stmt = $conn->prepare("SELECT * FROM processed_products WHERE category = ? AND subcategory = ?");
    $stmt->bind_param("ss", $category, $subcategory);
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
