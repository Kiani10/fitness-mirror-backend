-- USE sys;
-- SELECT * FROM sys_config;
USE healthdb;

CREATE TABLE user_profiles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    firebase_uid VARCHAR(50) UNIQUE NOT NULL,  -- Firebase UID (Unique)
    gender VARCHAR(10),
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    age INT CHECK (age >= 0),  -- Age must be non-negative
    weight DECIMAL(5,2),  -- Weight (e.g., 70.5 kg)
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

SHOW TABLES;

DESC user_profiles;

INSERT INTO user_profiles (firebase_uid, gender, first_name, last_name, age, weight) 
VALUES 
    ('UID12345ABC', 'Male', 'John', 'Doe', 25, 72.5),
    ('UID67890XYZ', 'Female', 'Emma', 'Smith', 30, 65.2),
    ('UID11223LMN', 'Other', 'Alex', 'Johnson', 27, 68.0);
    
SELECT * FROM user_profiles;

SELECT user, host FROM mysql.user;
SHOW GRANTS FOR 'root'@'localhost';

SELECT user, host, authentication_string FROM mysql.user WHERE user='root';

ALTER USER 'root'@'localhost' IDENTIFIED BY 'fitness123';
FLUSH PRIVILEGES;





