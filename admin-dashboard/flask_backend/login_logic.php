<?php
session_start();
include "db.php"; // connection file with $conn

header('Content-Type: application/json');

// Get raw POST data and decode JSON (if React sends JSON)
$data = json_decode(file_get_contents("php://input"), true);
$username = $data['username'] ?? '';
$password = $data['password'] ?? '';

if ($username === 'admin' && $password === 'admin123') {
    $_SESSION['username'] = 'admin';
    $_SESSION['role'] = 'admin';
    echo json_encode(["status" => "success", "role" => "admin"]);
    exit;
}

$sql = "SELECT * FROM user_accounts WHERE email = ?";
$stmt = $conn->prepare($sql);
$stmt->bind_param("s", $username);
$stmt->execute();
$result = $stmt->get_result();

if ($result && $user = $result->fetch_assoc()) {
    if (password_verify($password, $user['password_hash'])) {
        $_SESSION['username'] = $user['name'];
        $_SESSION['email'] = $user['email'];
        $_SESSION['role'] = 'user';
        echo json_encode(["status" => "success", "role" => "user"]);
        exit;
    } else {
        echo json_encode(["status" => "error", "message" => "Invalid password"]);
        exit;
    }
} else {
    echo json_encode(["status" => "error", "message" => "User not found"]);
    exit;
}
