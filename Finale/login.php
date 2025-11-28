<?php
// login.php - Verifies credentials via Email
header('Content-Type: application/json');
require 'db_connect.php';

// Get JSON input
$input = json_decode(file_get_contents("php://input"), true);
$email = trim($input['email'] ?? ''); // Changed from username to email
$pass = trim($input['password'] ?? '');

// Basic validation
if (!$email || !$pass) {
    echo json_encode(["status" => "error", "message" => "Missing credentials"]);
    exit;
}

if (!filter_var($email, FILTER_VALIDATE_EMAIL)) {
    echo json_encode(["status" => "error", "message" => "Invalid email format"]);
    exit;
}

// Update Query to search by EMAIL
// We select 'username' as well so we can pass it back to the frontend for display
$stmt = $conn->prepare("SELECT id, username, password FROM users WHERE email = ?");
$stmt->bind_param("s", $email);
$stmt->execute();
$result = $stmt->get_result();

if ($row = $result->fetch_assoc()) {
    // Verify hash
    if (password_verify($pass, $row['password'])) {
        echo json_encode([
            "status" => "success", 
            "user_id" => $row['id'],
            "username" => $row['username'] // Returning the username for the dashboard to use
        ]);
    } else {
        echo json_encode(["status" => "error", "message" => "Invalid password"]);
    }
} else {
    // Security Note: In production, vague messages like "Invalid credentials" are safer 
    // to prevent email enumeration, but "User not found" is fine for testing.
    echo json_encode(["status" => "error", "message" => "Account not found"]);
}
?>