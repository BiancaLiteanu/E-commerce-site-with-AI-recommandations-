<?php
// user/backend/logout.php
session_start();
session_unset();   // sterge toate variabilele din sesiune (user_id, username, cart etc.)
session_destroy(); // distruge sesiunea de pe server
header("Location: ../frontend/login.php");
exit();
?>
