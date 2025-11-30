<?php
header('Content-Type: application/json');
require 'db_connect.php';

// Read input
$input = json_decode(file_get_contents("php://input"), true);

$email = trim($input['email'] ?? '');
$pass   = trim($input['password'] ?? '');
$remember = $input['remember'] ?? false;

// Basic validation
if (!$email || !$pass) {
    echo json_encode(["status" => "error", "message" => "Email and password are required"]);
    exit;
}

if (!filter_var($email, FILTER_VALIDATE_EMAIL)) {
    echo json_encode(["status" => "error", "message" => "Invalid email format"]);
    exit;
}

/* ---------------------------------------------------
   1. GET USER BY EMAIL ONLY (FIXED)
-----------------------------------------------------*/
$stmt = $conn->prepare("
    SELECT id, username, email, password 
    FROM users 
    WHERE email = ?
");
$stmt->bind_param("s", $email);
$stmt->execute();
$result = $stmt->get_result();

if (!$row = $result->fetch_assoc()) {
    echo json_encode(["status" => "error", "message" => "Account not found"]);
    exit;
}

/* ---------------------------------------------------
   2. VERIFY PASSWORD
-----------------------------------------------------*/
if (!password_verify($pass, $row['password'])) {
    echo json_encode(["status" => "error", "message" => "Invalid password"]);
    exit;
}

/* ---------------------------------------------------
   3. START SESSION AND LOGIN SUCCESS
-----------------------------------------------------*/
if (session_status() === PHP_SESSION_NONE) {
    session_start();
}

$_SESSION['user_id'] = $row['id'];
$_SESSION['username'] = $row['username'];
$_SESSION['email'] = $row['email'];

$response = [
    "status" => "success",
    "user_id" => $row['id'],
    "username" => $row['username'],
    "email" => $row['email']
];

/* ---------------------------------------------------
   4. REMEMBER ME (OPTIONAL)
-----------------------------------------------------*/
if ($remember) {
    $token = bin2hex(random_bytes(32)); 
    
    // Store hashed token in database
    $token_hash = hash("sha256", $token);
    $expiry = date("Y-m-d H:i:s", time() + (30 * 24 * 60 * 60)); // 30 days

    $stmt2 = $conn->prepare("UPDATE users SET remember_token = ?, remember_token_expires = ? WHERE id = ?");
    $stmt2->bind_param("ssi", $token_hash, $expiry, $row['id']);
    $stmt2->execute();
    $stmt2->close();

    setcookie(
        "remember_token",
        $token,
        time() + (30 * 24 * 60 * 60), // 30 days
        "/",
        "",
        true,  // secure - should be true in production
        true   // HttpOnly
    );

    $response["remember"] = true;
}

/* ---------------------------------------------------
   CLEANUP + OUTPUT
-----------------------------------------------------*/
$stmt->close();
$conn->close();

echo json_encode($response);
?>