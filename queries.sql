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

-- Thursday, March 13,2025
CREATE TABLE fitness_planners (
    planner_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    target_muscle_gain_kg FLOAT DEFAULT 2,
    body_part ENUM('full body', 'chest', 'shoulder', 'legs', 'abs') NOT NULL,
    total_days INT NOT NULL CHECK (total_days BETWEEN 12 AND 30),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    status ENUM('active', 'deactive') DEFAULT 'active',
    FOREIGN KEY (user_id) REFERENCES user_profiles(id) ON DELETE CASCADE
);

CREATE TABLE exercise_plans (
    exercise_id INT AUTO_INCREMENT PRIMARY KEY,
    planner_id INT NOT NULL,
    day_number INT NOT NULL CHECK (day_number BETWEEN 1 AND 30),
    exercise_name VARCHAR(100) NOT NULL,
    reps_or_duration INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (planner_id) REFERENCES fitness_planners(planner_id) ON DELETE CASCADE
);


CREATE TABLE diet_plans (
    diet_id INT AUTO_INCREMENT PRIMARY KEY,
    planner_id INT NOT NULL,
    day_number INT NOT NULL CHECK (day_number BETWEEN 1 AND 30),
    meal_type ENUM('breakfast', 'lunch', 'dinner') NOT NULL,
    meal_description TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (planner_id) REFERENCES fitness_planners(planner_id) ON DELETE CASCADE
);

ALTER TABLE diet_plans
ADD COLUMN is_breakfast_done TINYINT(1) DEFAULT 0,
ADD COLUMN is_lunch_done TINYINT(1) DEFAULT 0,
ADD COLUMN is_dinner_done TINYINT(1) DEFAULT 0;


SELECT * FROM fitness_planners
SELECT * FROM exercise_plans
Select * FROM diet_plans where planner_id = 3

Select distinct exercise_name FROM exercise_plans where planner_id = 4


SELECT * FROM user_profiles

ALTER TABLE diet_plans
DROP COLUMN is_breakfast_done,
DROP COLUMN is_lunch_done,
DROP COLUMN is_dinner_done;

ALTER TABLE diet_plans
ADD COLUMN status BOOLEAN DEFAULT FALSE;


Update diet_plans set status = 0 where planner_id =3


-- UPDATE fitness_planners SET start_date = '2025-04-30' where planner_id = 9



