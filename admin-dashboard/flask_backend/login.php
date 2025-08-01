<?php
// CORS headers
header('Content-Type: application/json');
header("Access-Control-Allow-Origin: http://localhost:3000");
header("Access-Control-Allow-Credentials: true");
header("Access-Control-Allow-Headers: Content-Type");

$conn = new mysqli("localhost", "root", "", "roommate_ai", 3307);
if ($conn->connect_error) {
    die("Connection failed: " . $conn->connect_error);
}
if ($conn->connect_error) {
    header('Content-Type: application/json');
    echo json_encode(["success" => false, "error" => "Database connection failed"]);
    exit();
}

// Handle preflight request
if ($_SERVER['REQUEST_METHOD'] === 'OPTIONS') {
    http_response_code(200);
    exit();
}

session_start();

// Read JSON input
$input = json_decode(file_get_contents("php://input"), true);

$input = json_decode(file_get_contents("php://input"), true);
if (!isset($input['email']) || !isset($input['password'])) {
    echo json_encode(["success" => false, "error" => "Missing credentials"]);
    exit();
}
$email = trim($input['email']);
$password = trim($input['password']);

if ($conn->connect_error) {
    echo json_encode(["success" => false, "error" => "Database connection failed"]);
    exit();
}

$data = json_decode(file_get_contents("php://input"), true);
if (!isset($data['email']) || !isset($data['password'])) {
    echo json_encode(["success" => false, "error" => "Missing credentials"]);
    exit();
}

$email = $data['email'];
$passwordInput = $data['password'];

// 🔐 Admin login
if ($email === "admin" && $passwordInput === "admin123") {
    echo json_encode(["success" => true, "role" => "admin"]);
    exit();
}

// 🔐 User login
$stmt = $conn->prepare("SELECT id, name, password_hash FROM user_accounts WHERE email = ?");
$stmt->bind_param("s", $email);
$stmt->execute();
$result = $stmt->get_result();

if ($result->num_rows === 1) {
    $row = $result->fetch_assoc();
    if (password_verify($passwordInput, $row['password_hash'])) {
        echo json_encode(["success" => true, "role" => "user", "username" => $row['name']]);
    } else {
        echo json_encode(["success" => false, "error" => "Incorrect password"]);
    }
} else {
    echo json_encode(["success" => false, "error" => "User not found"]);
}
$conn->close();