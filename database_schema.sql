
-- ============================================================
-- EDUSWAP - COMPLETE DATABASE SCHEMA
-- Database: eduswap
--
-- Includes:
-- 1. Flask application tables
-- 2. Member 2 AI recommendation tables
-- 3. Member 1 skill exchange tables
-- 4. Sessions and reviews
-- 5. Credit transactions
-- 6. Learning progress
-- 7. Notifications
--
-- ============================================================

CREATE DATABASE IF NOT EXISTS eduswap;

USE eduswap;


-- ============================================================
-- TABLE 1: USERS
-- Stores Flask application user account information
-- ============================================================

CREATE TABLE IF NOT EXISTS users (

    user_id INT AUTO_INCREMENT PRIMARY KEY,

    full_name VARCHAR(100) NOT NULL,

    email VARCHAR(150) NOT NULL UNIQUE,

    mobile VARCHAR(20) NOT NULL UNIQUE,

    password_hash VARCHAR(255) NOT NULL,

    account_type ENUM(
        'Student',
        'Professional'
    ) NOT NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

) ENGINE=InnoDB;


-- ============================================================
-- TABLE 2: PROFILES
-- Stores additional user profile information
-- Includes Member 1 and Member 2 profile fields
-- ============================================================

CREATE TABLE IF NOT EXISTS profiles (

    profile_id INT AUTO_INCREMENT PRIMARY KEY,

    user_id INT NOT NULL UNIQUE,

    -- General profile information
    profile_photo VARCHAR(500),

    student_id VARCHAR(100),

    college_name VARCHAR(150),

    department VARCHAR(100),

    study_year VARCHAR(10),

    -- Professional information
    job_title VARCHAR(150),

    company VARCHAR(150),

    industry VARCHAR(100),

    experience_years INT,

    -- Member 1 profile information
    about_me TEXT,

    availability VARCHAR(255),

    available_days VARCHAR(255),

    preferred_time VARCHAR(100),

    learning_mode VARCHAR(50),

    -- Member 2 AI profile information
    about TEXT,

    teach_skills TEXT,

    learn_skills TEXT,

    FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE

) ENGINE=InnoDB;


-- ============================================================
-- TABLE 3: STUDENTS
-- Member 2 AI student account information
-- ============================================================

CREATE TABLE IF NOT EXISTS students (

    student_id INT AUTO_INCREMENT PRIMARY KEY,

    name VARCHAR(100) NOT NULL,

    email VARCHAR(150) NOT NULL UNIQUE,

    password_hash VARCHAR(255) NOT NULL,

    phone VARCHAR(20),

    account_status ENUM(
        'active',
        'inactive',
        'blocked'
    ) DEFAULT 'active',

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP

) ENGINE=InnoDB;


-- ============================================================
-- TABLE 4: STUDENT PROFILES
-- Stores additional AI student information
-- ============================================================

CREATE TABLE IF NOT EXISTS student_profiles (

    profile_id INT AUTO_INCREMENT PRIMARY KEY,

    student_id INT NOT NULL UNIQUE,

    college VARCHAR(150),

    department VARCHAR(100),

    semester VARCHAR(30),

    bio TEXT,

    profile_image VARCHAR(500),

    preferred_mode ENUM(
        'online',
        'offline',
        'both'
    ) DEFAULT 'online',

    availability VARCHAR(255),

    location VARCHAR(150),

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_profile_student
        FOREIGN KEY (student_id)
        REFERENCES students(student_id)
        ON DELETE CASCADE

) ENGINE=InnoDB;


-- ============================================================
-- TABLE 5: SKILLS
-- Member 2 AI skill catalogue
-- Stores all available skills
-- ============================================================

CREATE TABLE IF NOT EXISTS skills (

    skill_id INT AUTO_INCREMENT PRIMARY KEY,

    skill_name VARCHAR(100) NOT NULL UNIQUE,

    category VARCHAR(100),

    description TEXT,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

) ENGINE=InnoDB;


-- ============================================================
-- TABLE 6: STUDENT SKILLS
-- Connects AI students with teaching and learning skills
-- ============================================================

CREATE TABLE IF NOT EXISTS student_skills (

    student_skill_id INT AUTO_INCREMENT PRIMARY KEY,

    student_id INT NOT NULL,

    skill_id INT NOT NULL,

    skill_type ENUM(
        'teach',
        'learn'
    ) NOT NULL,

    proficiency_level ENUM(
        'beginner',
        'intermediate',
        'advanced'
    ) DEFAULT 'beginner',

    interest_level ENUM(
        'low',
        'medium',
        'high'
    ) DEFAULT 'medium',

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_student_skill_student
        FOREIGN KEY (student_id)
        REFERENCES students(student_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_student_skill_skill
        FOREIGN KEY (skill_id)
        REFERENCES skills(skill_id)
        ON DELETE CASCADE,

    UNIQUE KEY unique_student_skill (
        student_id,
        skill_id,
        skill_type
    ),

    INDEX idx_skill_type (skill_type),

    INDEX idx_skill_id (skill_id)

) ENGINE=InnoDB;


-- ============================================================
-- TABLE 7: EXCHANGE REQUESTS
-- Member 2 AI exchange requests
-- ============================================================

CREATE TABLE IF NOT EXISTS exchange_requests (

    request_id INT AUTO_INCREMENT PRIMARY KEY,

    requester_id INT NOT NULL,

    receiver_id INT NOT NULL,

    skill_id INT NOT NULL,

    request_message TEXT,

    status ENUM(
        'pending',
        'accepted',
        'rejected',
        'cancelled',
        'completed'
    ) DEFAULT 'pending',

    requested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_request_requester
        FOREIGN KEY (requester_id)
        REFERENCES students(student_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_request_receiver
        FOREIGN KEY (receiver_id)
        REFERENCES students(student_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_request_skill
        FOREIGN KEY (skill_id)
        REFERENCES skills(skill_id)
        ON DELETE RESTRICT,

    INDEX idx_request_status (status),

    INDEX idx_request_requester (requester_id),

    INDEX idx_request_receiver (receiver_id)

) ENGINE=InnoDB;


-- ============================================================
-- TABLE 8: LEARNING SESSIONS
-- Member 2 AI learning sessions
-- ============================================================

CREATE TABLE IF NOT EXISTS learning_sessions (

    session_id INT AUTO_INCREMENT PRIMARY KEY,

    request_id INT NOT NULL,

    learner_id INT NOT NULL,

    mentor_id INT NOT NULL,

    session_topic VARCHAR(200),

    scheduled_at DATETIME NOT NULL,

    duration_minutes INT DEFAULT 60,

    session_mode ENUM(
        'online',
        'offline'
    ) DEFAULT 'online',

    meeting_link VARCHAR(500),

    session_location VARCHAR(255),

    status ENUM(
        'scheduled',
        'ongoing',
        'completed',
        'cancelled'
    ) DEFAULT 'scheduled',

    session_notes TEXT,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_session_request
        FOREIGN KEY (request_id)
        REFERENCES exchange_requests(request_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_session_learner
        FOREIGN KEY (learner_id)
        REFERENCES students(student_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_session_mentor
        FOREIGN KEY (mentor_id)
        REFERENCES students(student_id)
        ON DELETE CASCADE,

    INDEX idx_session_status (status),

    INDEX idx_session_date (scheduled_at)

) ENGINE=InnoDB;


-- ============================================================
-- TABLE 9: FEEDBACK
-- Member 2 AI feedback and ratings
-- ============================================================

CREATE TABLE IF NOT EXISTS feedback (

    feedback_id INT AUTO_INCREMENT PRIMARY KEY,

    session_id INT NOT NULL,

    reviewer_id INT NOT NULL,

    reviewee_id INT NOT NULL,

    rating TINYINT NOT NULL,

    comments TEXT,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_feedback_session
        FOREIGN KEY (session_id)
        REFERENCES learning_sessions(session_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_feedback_reviewer
        FOREIGN KEY (reviewer_id)
        REFERENCES students(student_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_feedback_reviewee
        FOREIGN KEY (reviewee_id)
        REFERENCES students(student_id)
        ON DELETE CASCADE,

    CONSTRAINT chk_feedback_rating
        CHECK (rating BETWEEN 1 AND 5),

    UNIQUE KEY unique_session_reviewer (
        session_id,
        reviewer_id
    ),

    INDEX idx_feedback_reviewee (reviewee_id)

) ENGINE=InnoDB;


-- ============================================================
-- TABLE 10: RECOMMENDATIONS
-- Stores AI-generated student recommendations
-- ============================================================

CREATE TABLE IF NOT EXISTS recommendations (

    recommendation_id INT AUTO_INCREMENT PRIMARY KEY,

    student_id INT NOT NULL,

    recommended_student_id INT NOT NULL,

    compatibility_score DECIMAL(5,2) NOT NULL,

    generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_recommendation_student
        FOREIGN KEY (student_id)
        REFERENCES students(student_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_recommended_student
        FOREIGN KEY (recommended_student_id)
        REFERENCES students(student_id)
        ON DELETE CASCADE,

    INDEX idx_student (student_id),

    INDEX idx_recommended_student (recommended_student_id)

) ENGINE=InnoDB;


-- ============================================================
-- TABLE 11: USER SKILLS
-- Member 1 skill information
-- Kept separate from Member 2 AI skills catalogue
-- ============================================================

CREATE TABLE IF NOT EXISTS user_skills (

    skill_id INT AUTO_INCREMENT PRIMARY KEY,

    user_id INT NOT NULL,

    skill_name VARCHAR(150) NOT NULL,

    skill_type ENUM(
        'Teach',
        'Learn'
    ) NOT NULL,

    skill_level VARCHAR(50),

    description TEXT,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_user_skill_user
        FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,

    INDEX idx_user_skill_user (user_id),

    INDEX idx_user_skill_type (skill_type)

) ENGINE=InnoDB;


-- ============================================================
-- TABLE 12: USER EXCHANGE REQUESTS
-- Member 1 application exchange requests
-- Kept separate from Member 2 AI exchange requests
-- ============================================================

CREATE TABLE IF NOT EXISTS user_exchange_requests (

    request_id INT AUTO_INCREMENT PRIMARY KEY,

    sender_id INT NOT NULL,

    receiver_id INT NOT NULL,

    skill_offered VARCHAR(150),

    skill_requested VARCHAR(150),

    message TEXT,

    status ENUM(
        'Pending',
        'Accepted',
        'Rejected',
        'Cancelled'
    ) DEFAULT 'Pending',

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_user_request_sender
        FOREIGN KEY (sender_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_user_request_receiver
        FOREIGN KEY (receiver_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,

    INDEX idx_user_request_sender (sender_id),

    INDEX idx_user_request_receiver (receiver_id),

    INDEX idx_user_request_status (status)

) ENGINE=InnoDB;


-- ============================================================
-- TABLE 13: SESSIONS
-- Member 1 application learning sessions
-- ============================================================

CREATE TABLE IF NOT EXISTS sessions (

    session_id INT AUTO_INCREMENT PRIMARY KEY,

    request_id INT NOT NULL,

    teacher_id INT NOT NULL,

    learner_id INT NOT NULL,

    session_date DATE,

    start_time TIME,

    duration_minutes INT DEFAULT 60,

    session_mode ENUM(
        'Online',
        'Offline'
    ) DEFAULT 'Online',

    session_status ENUM(
        'Scheduled',
        'Completed',
        'Cancelled'
    ) DEFAULT 'Scheduled',

    teacher_confirmed BOOLEAN DEFAULT FALSE,

    learner_confirmed BOOLEAN DEFAULT FALSE,

    credits_transferred BOOLEAN DEFAULT FALSE,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_app_session_request
        FOREIGN KEY (request_id)
        REFERENCES user_exchange_requests(request_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_app_session_teacher
        FOREIGN KEY (teacher_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_app_session_learner
        FOREIGN KEY (learner_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,

    INDEX idx_app_session_teacher (teacher_id),

    INDEX idx_app_session_learner (learner_id),

    INDEX idx_app_session_status (session_status)

) ENGINE=InnoDB;


-- ============================================================
-- TABLE 14: REVIEWS
-- Member 1 application session reviews
-- ============================================================

CREATE TABLE IF NOT EXISTS reviews (

    review_id INT AUTO_INCREMENT PRIMARY KEY,

    session_id INT NOT NULL,

    reviewer_id INT NOT NULL,

    reviewee_id INT NOT NULL,

    rating TINYINT NOT NULL,

    feedback TEXT,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_review_session
        FOREIGN KEY (session_id)
        REFERENCES sessions(session_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_review_reviewer
        FOREIGN KEY (reviewer_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_review_reviewee
        FOREIGN KEY (reviewee_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,

    CONSTRAINT chk_review_rating
        CHECK (rating BETWEEN 1 AND 5),

    UNIQUE KEY unique_session_reviewer (
        session_id,
        reviewer_id
    ),

    INDEX idx_review_reviewee (reviewee_id)

) ENGINE=InnoDB;


-- ============================================================
-- TABLE 15: CREDIT TRANSACTIONS
-- Stores user credit transactions
-- ============================================================

CREATE TABLE IF NOT EXISTS credit_transactions (

    transaction_id INT AUTO_INCREMENT PRIMARY KEY,

    user_id INT NOT NULL,

    session_id INT DEFAULT NULL,

    transaction_type ENUM(
        'Earned',
        'Spent',
        'Refund',
        'Bonus'
    ) NOT NULL,

    credits DECIMAL(10,2) NOT NULL,

    description VARCHAR(255),

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_credit_user
        FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_credit_session
        FOREIGN KEY (session_id)
        REFERENCES sessions(session_id)
        ON DELETE SET NULL,

    INDEX idx_credit_user (user_id),

    INDEX idx_credit_session (session_id)

) ENGINE=InnoDB;


-- ============================================================
-- TABLE 16: LEARNING PROGRESS
-- Stores user learning progress
-- ============================================================

CREATE TABLE IF NOT EXISTS learning_progress (

    progress_id INT AUTO_INCREMENT PRIMARY KEY,

    user_id INT NOT NULL,

    skill_name VARCHAR(150),

    sessions_completed INT DEFAULT 0,

    learning_hours DECIMAL(8,2) DEFAULT 0,

    xp_points INT DEFAULT 0,

    goals_achieved INT DEFAULT 0,

    current_streak INT DEFAULT 0,

    last_activity_date DATE,

    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_progress_user
        FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,

    INDEX idx_progress_user (user_id)

) ENGINE=InnoDB;


-- ============================================================
-- TABLE 17: NOTIFICATIONS
-- Stores user notifications
-- ============================================================

CREATE TABLE IF NOT EXISTS notifications (

    notification_id INT AUTO_INCREMENT PRIMARY KEY,

    user_id INT NOT NULL,

    title VARCHAR(150) NOT NULL,

    message TEXT NOT NULL,

    notification_type VARCHAR(50),

    is_read BOOLEAN DEFAULT FALSE,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_notification_user
        FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,

    INDEX idx_notification_user (user_id)

) ENGINE=InnoDB;


-- ============================================================
-- DATABASE VERIFICATION
-- ============================================================

SHOW TABLES;


-- ============================================================
-- VERIFY FLASK TABLES
-- ============================================================

DESCRIBE users;

DESCRIBE profiles;

DESCRIBE credit_transactions;


-- ============================================================
-- VERIFY MEMBER 2 AI TABLES
-- ============================================================

DESCRIBE students;

DESCRIBE student_profiles;

DESCRIBE skills;

DESCRIBE student_skills;

DESCRIBE exchange_requests;

DESCRIBE learning_sessions;

DESCRIBE feedback;

DESCRIBE recommendations;


-- ============================================================
-- VERIFY MEMBER 1 TABLES
-- ============================================================

DESCRIBE user_skills;

DESCRIBE user_exchange_requests;

DESCRIBE sessions;

DESCRIBE reviews;

DESCRIBE learning_progress;

DESCRIBE notifications;


-- ============================================================
-- CHECK FLASK USERS AND AI STUDENT MATCHING
-- ============================================================

SELECT
    u.user_id,
    u.full_name,
    u.email,
    s.student_id AS ai_student_id,
    s.name AS ai_student_name

FROM users u

LEFT JOIN students s
    ON LOWER(u.email) = LOWER(s.email);


-- ============================================================
-- CHECK FLASK USERS
-- ============================================================

SELECT * FROM users;


-- ============================================================
-- CHECK AI STUDENTS
-- ============================================================

SELECT * FROM students;


-- ============================================================
-- CHECK USER PROFILES
-- ============================================================

SELECT * FROM profiles;


-- ============================================================
-- CHECK AI STUDENT PROFILES
-- ============================================================

SELECT * FROM student_profiles;


-- ============================================================
-- CHECK AI SKILLS
-- ============================================================

SELECT * FROM skills;

SELECT * FROM student_skills;


-- ============================================================
-- CHECK AI EXCHANGE REQUESTS
-- ============================================================

SELECT * FROM exchange_requests;


-- ============================================================
-- CHECK AI LEARNING SESSIONS
-- ============================================================

SELECT * FROM learning_sessions;


-- ============================================================
-- CHECK AI FEEDBACK
-- ============================================================

SELECT
    feedback_id,
    session_id,
    reviewer_id,
    reviewee_id,
    rating,
    comments

FROM feedback;


-- ============================================================
-- CHECK AI RECOMMENDATIONS
-- ============================================================

SELECT * FROM recommendations;


-- ============================================================
-- CHECK MEMBER 1 SKILLS
-- ============================================================

SELECT * FROM user_skills;


-- ============================================================
-- CHECK MEMBER 1 EXCHANGE REQUESTS
-- ============================================================

SELECT * FROM user_exchange_requests;


-- ============================================================
-- CHECK MEMBER 1 SESSIONS
-- ============================================================

SELECT
    session_id,
    request_id,
    teacher_id,
    learner_id,
    session_status

FROM sessions;


-- ============================================================
-- CHECK MEMBER 1 REVIEWS
-- ============================================================

SELECT * FROM reviews;


-- ============================================================
-- CHECK CREDIT TRANSACTIONS
-- ============================================================

SELECT * FROM credit_transactions;


-- ============================================================
-- CHECK LEARNING PROGRESS
-- ============================================================

SELECT * FROM learning_progress;


-- ============================================================
-- CHECK NOTIFICATIONS
-- ============================================================

SELECT * FROM notifications;


-- ============================================================
-- EDUSWAP COMPLETE DATABASE SCHEMA
-- ============================================================
