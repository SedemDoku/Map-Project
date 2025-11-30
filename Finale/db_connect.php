<?php
// db_connect.php - Improved with basic error handling
$host = "localhost";
$username = "root"; 
$password = ""; // WARNING: Use environment variables in production
$database = "corte_db1";

// Create connection
$conn = new mysqli($host, $username, $password, $database);

// Check connection
if ($conn->connect_error) {
    // Don't expose detailed errors in production
    error_log("Database connection failed: " . $conn->connect_error);
    http_response_code(500);
    die(json_encode(["status" => "error", "message" => "Database connection failed"]));
}

// Set charset to prevent SQL injection
$conn->set_charset("utf8mb4");
?>