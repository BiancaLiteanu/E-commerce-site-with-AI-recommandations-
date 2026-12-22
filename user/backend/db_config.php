<?php
// user/backend/db_config.php
// Conexiune PDO folosita de register.php si login.php
// PDO permite parametri cu nume (:email, :username) in loc de ? - mai usor de citit
$dbHost = '127.0.0.1';
$dbUser = 'root';
$dbPass = 'nimeni20';
$dbName = 'eshop';
$dbPort = 3307;

try {
    $dsn = "mysql:host=$dbHost;port=$dbPort;dbname=$dbName;charset=utf8mb4";
    $pdo = new PDO($dsn, $dbUser, $dbPass, [
        PDO::ATTR_ERRMODE            => PDO::ERRMODE_EXCEPTION,
        PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
        PDO::ATTR_EMULATE_PREPARES   => false,
    ]);
} catch (PDOException $e) {
    die("Database Connection failed: " . $e->getMessage());
}
?>
