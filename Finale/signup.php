<?php
// signup.php - Registers a new user using email and enforces minimum password length
header('Content-Type: application/json');
require 'db_connect.php'; // Database connection file

$input = json_decode(file_get_contents("php://input"), true);
// Change: Expect 'email' instead of 'username'
$email = trim($input['email'] ?? '');
$pass = trim($input['password'] ?? '');

// --- Server-Side Validation ---

// 1. Check for required fields
if (!$email || !$pass) {
    echo json_encode(["status" => "error", "message" => "Email and password are required."]);
    exit;
}

// 2. Enforce minimum password length (8 characters)
if (strlen($pass) < 8) {
    echo json_encode(["status" => "error", "message" => "Password must be at least 8 characters long."]);
    exit;
}

// 3. Simple email format validation (more robust validation should be done, but this is basic check)
if (!filter_var($email, FILTER_VALIDATE_EMAIL)) {
    echo json_encode(["status" => "error", "message" => "Invalid email format."]);
    exit;
}

// Check if user (email) already exists
// Change: Check the 'email' column instead of 'username'
$check = $conn->prepare("SELECT id FROM users WHERE email = ?");
$check->bind_param("s", $email);
$check->execute();
$result = $check->get_result();

if ($result->num_rows > 0) {
    echo json_encode(["status" => "error", "message" => "An account with this email already exists."]);
    $check->close();
    exit;
}
$check->close();

// Insert new user (Password MUST be Hashed)
$hashed_pass = password_hash($pass, PASSWORD_DEFAULT);

// Change: Insert into the 'email' column instead of 'username'
$stmt = $conn->prepare("INSERT INTO users (email, password) VALUES (?, ?)");
$stmt->bind_param("ss", $email, $hashed_pass);

if ($stmt->execute()) {
    echo json_encode(["status" => "success", "message" => "Account created successfully!"]);
} else {
    // Log the error for development/debugging, but send a generic message to the client
    error_log("Database Insertion Error: " . $stmt->error);
    echo json_encode(["status" => "error", "message" => "Database error: Could not create account."]);
}

$stmt->close();
$conn->close();
?>