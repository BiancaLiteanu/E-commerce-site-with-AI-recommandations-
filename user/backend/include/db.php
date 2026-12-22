<?php
// Conexiunea principala la baza de date, folosita de majoritatea scripturilor backend
// Folosim mysqli (nu PDO) pentru ca avem nevoie de bind_param cu tipuri explicite
mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT);

$dbHost = '127.0.0.1';
$dbUser = 'root';
$dbPass = 'nimeni20';
$dbName = 'eshop';
$dbPort = 3307; // XAMPP ruleaza pe 3307 in loc de 3306 implicit

$conn = new mysqli($dbHost, $dbUser, $dbPass, $dbName, $dbPort);
if ($conn->connect_errno) {
    echo json_encode(['error' => $conn->connect_error]);
    exit();
}