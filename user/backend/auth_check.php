<?php
// user/backend/auth_check.php
// Include this at the top of any page to require login

if (session_status() === PHP_SESSION_NONE) {
    session_start();
}

if (!isset($_SESSION['user_id'])) {
    header('Location: login.php');
    exit();
}
?>
