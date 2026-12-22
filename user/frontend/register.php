<?php
session_start();
require '../backend/db_config.php';

$error = '';
$success = '';

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $username = trim($_POST['username'] ?? '');
    $email = trim($_POST['email'] ?? '');
    $password = $_POST['password'] ?? '';

    if (empty($username) || empty($email) || empty($password)) {
        $error = "All fields are required.";
    } elseif (!filter_var($email, FILTER_VALIDATE_EMAIL)) {
        $error = "Invalid email format.";
    } else {
        // Verificam daca exista deja un cont cu acelasi email sau username
        $stmt = $pdo->prepare("SELECT id FROM users WHERE email = :email OR username = :username");
        $stmt->execute(['email' => $email, 'username' => $username]);
        if ($stmt->fetch()) {
            $error = "Email or Username already exists.";
        } else {
            // Parola nu se salveaza niciodata in clar - password_hash genereaza un hash bcrypt
            $hashedPassword = password_hash($password, PASSWORD_DEFAULT);
            $stmt = $pdo->prepare("INSERT INTO users (username, email, password) VALUES (:username, :email, :password)");
            if ($stmt->execute(['username' => $username, 'email' => $email, 'password' => $hashedPassword])) {
                $newUserId = $pdo->lastInsertId();

                // Append new user to users.csv so the Python ML pipeline knows about them
                $csvPath = __DIR__ . '/../../datasets/users.csv';
                $fp = fopen($csvPath, 'a');
                if ($fp) {
                    $created_at = date('Y-m-d H:i:s');
                    fputcsv($fp, [$newUserId, $username, $email, $password, $created_at]);
                    fclose($fp);
                }

                // Dupa inregistrare, logam userul automat si il redirectam la pagina principala
                $_SESSION['user_id'] = $newUserId;
                $_SESSION['username'] = $username;
                header("Location: index.php");
                exit();
            } else {
                $error = "Registration failed. Please try again.";
            }
        }
    }
}
?>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Register - Eshop</title>
    <style>
        body { font-family: "Roboto", sans-serif; background-color: aliceblue; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; }
        .auth-container { background: #fff; padding: 30px; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); width: 100%; max-width: 400px; }
        .auth-container h2 { text-align: center; color: #003; margin-top: 0; }
        .form-group { margin-bottom: 15px; }
        .form-group label { display: block; margin-bottom: 5px; color: #333; }
        .form-group input { width: 100%; padding: 10px; border: 1px solid #ccc; border-radius: 4px; box-sizing: border-box; }
        .btn { width: 100%; padding: 10px; background-color: rgb(51,129,249); color: white; border: none; border-radius: 4px; cursor: pointer; font-size: 16px; margin-top: 10px;}
        .btn:hover { background-color: #216be6; }
        .error { color: #d9534f; background: #fdf7f7; padding: 10px; border: 1px solid #d9534f; border-radius: 4px; margin-bottom: 15px; font-size: 14px; }
        .success { color: #5cb85c; background: #f4fdf4; padding: 10px; border: 1px solid #5cb85c; border-radius: 4px; margin-bottom: 15px; font-size: 14px; }
        .link { text-align: center; margin-top: 15px; font-size: 14px; }
        .link a { color: rgb(51,129,249); text-decoration: none; }
    </style>
</head>
<body>
    <div class="auth-container">
        <h2>Register</h2>
        <?php if ($error): ?> <div class="error"><?= htmlspecialchars($error) ?></div> <?php endif; ?>
        <?php if ($success): ?> <div class="success"><?= $success ?></div> <?php endif; ?>
        <form action="register.php" method="POST">
            <div class="form-group">
                <label for="username">Username</label>
                <input type="text" id="username" name="username" required value="<?= htmlspecialchars($_POST['username'] ?? '') ?>">
            </div>
            <div class="form-group">
                <label for="email">Email</label>
                <input type="email" id="email" name="email" required value="<?= htmlspecialchars($_POST['email'] ?? '') ?>">
            </div>
            <div class="form-group">
                <label for="password">Password</label>
                <input type="password" id="password" name="password" required>
            </div>
            <button type="submit" class="btn">Register</button>
        </form>
        <div class="link">Already have an account? <a href="login.php">Log in</a><br><br><a href="index.php">Back to Store</a></div>
    </div>
</body>
</html>
