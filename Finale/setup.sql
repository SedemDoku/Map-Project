-- Create the Database
CREATE DATABASE IF NOT EXISTS corte_db;
USE corte_db;

-- 1. Users Table
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    role ENUM('user', 'admin') NOT NULL DEFAULT 'user',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Saved Routes Table (For future "Save" feature)
CREATE TABLE IF NOT EXISTS saved_routes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    route_name VARCHAR(100) NOT NULL,
    start_lat DOUBLE,
    start_lon DOUBLE,
    end_lat DOUBLE,
    end_lon DOUBLE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
        ON DELETE CASCADE                                 
        ON UPDATE CASCADE
);

ALTER TABLE users 
ADD COLUMN reset_token_hash VARCHAR(64) NULL DEFAULT NULL,
ADD COLUMN reset_token_expires_at DATETIME NULL DEFAULT NULL;
ALTER TABLE users
ADD COLUMN remember_token VARCHAR(255) NULL;
