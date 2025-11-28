<?php
// login.php - Verifies credentials
header('Content-Type: application/json');
require 'db_connect.php';

$input = json_decode(file_get_contents("php://input"), true);
$user = trim($input['username'] ?? '');
$pass = trim($input['password'] ?? '');

if (!$user || !$pass) {
    echo json_encode(["status" => "error", "message" => "Missing credentials"]);
    exit;
}

$stmt = $conn->prepare("SELECT id, password FROM users WHERE username = ?");
$stmt->bind_param("s", $user);
$stmt->execute();
$result = $stmt->get_result();

if ($row = $result->fetch_assoc()) {
    // Verify hash
    if (password_verify($pass, $row['password'])) {
        $response = [
            "status" => "success",
            "user_id" => $row['id'],
            "username" => $user
        ];

        // Handle Remember Me
        if ($remember) {
            $token = bin2hex(random_bytes(16)); // secure random token
            $stmt2 = $conn->prepare("UPDATE users SET remember_token=? WHERE id=?");
            $stmt2->bind_param("si", $token, $row['id']);
            $stmt2->execute();

            // Set cookie for 30 days, secure & HttpOnly
            setcookie("remember_token", $token, time() + (30*24*60*60), "/", "", true, true);
        }

        echo json_encode($response);
    } else {
        echo json_encode(["status" => "error", "message" => "Invalid password"]);
    }
} else {
    echo json_encode(["status" => "error", "message" => "User not found"]);
}
?>