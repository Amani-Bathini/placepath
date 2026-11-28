
-- ============================================================================
-- PlacePath - Smart Placement & Internship Portal
-- Complete MySQL Schema (Production DDL)
-- Compatible with MySQL 8.0+ / MariaDB 10.5+
-- ============================================================================

SET FOREIGN_KEY_CHECKS = 0;

-- 1. users table
DROP TABLE IF EXISTS `users`;
CREATE TABLE `users` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `email` VARCHAR(120) NOT NULL,
    `password_hash` VARCHAR(255) NOT NULL,
    `role` VARCHAR(20) NOT NULL DEFAULT 'student',
    `is_active` TINYINT(1) NOT NULL DEFAULT 1,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY `uq_users_email` (`email`),
    INDEX `idx_users_role` (`role`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. student_profiles table
DROP TABLE IF EXISTS `student_profiles`;
CREATE TABLE `student_profiles` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT NOT NULL,
    `full_name` VARCHAR(120) NOT NULL,
    `roll_number` VARCHAR(50) NOT NULL,
    `department` VARCHAR(50) NOT NULL,
    `graduation_year` INT NOT NULL,
    `cgpa` FLOAT NOT NULL DEFAULT 0.0,
    `phone` VARCHAR(20) DEFAULT NULL,
    `bio` TEXT DEFAULT NULL,
    `headline` VARCHAR(255) DEFAULT NULL,
    `projects` LONGTEXT DEFAULT NULL,
    `certifications` LONGTEXT DEFAULT NULL,
    `resume_filename` VARCHAR(255) DEFAULT NULL,
    `profile_completed_pct` FLOAT NOT NULL DEFAULT 0.0,
    `xp_points` INT NOT NULL DEFAULT 0,
    `current_streak` INT NOT NULL DEFAULT 0,
    `level` INT NOT NULL DEFAULT 1,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY `uq_student_profiles_user_id` (`user_id`),
    UNIQUE KEY `uq_student_profiles_roll_number` (`roll_number`),
    INDEX `idx_student_department` (`department`),
    INDEX `idx_student_grad_year` (`graduation_year`),
    CONSTRAINT `fk_student_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. skills table
DROP TABLE IF EXISTS `skills`;
CREATE TABLE `skills` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `name` VARCHAR(100) NOT NULL,
    `category` VARCHAR(50) NOT NULL,
    `description` TEXT DEFAULT NULL,
    `icon` VARCHAR(100) DEFAULT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY `uq_skills_name` (`name`),
    INDEX `idx_skills_category` (`category`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. skill_prerequisites table
DROP TABLE IF EXISTS `skill_prerequisites`;
CREATE TABLE `skill_prerequisites` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `skill_id` INT NOT NULL,
    `prerequisite_skill_id` INT NOT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY `uq_skill_prerequisite` (`skill_id`, `prerequisite_skill_id`),
    INDEX `idx_prereq_skill` (`skill_id`),
    INDEX `idx_prereq_required` (`prerequisite_skill_id`),
    CONSTRAINT `fk_prereq_skill` FOREIGN KEY (`skill_id`) REFERENCES `skills` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_prereq_required` FOREIGN KEY (`prerequisite_skill_id`) REFERENCES `skills` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. job_roles table
DROP TABLE IF EXISTS `job_roles`;
CREATE TABLE `job_roles` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `title` VARCHAR(100) NOT NULL,
    `slug` VARCHAR(120) NOT NULL,
    `category` VARCHAR(50) NOT NULL,
    `description` TEXT DEFAULT NULL,
    `min_experience_years` FLOAT NOT NULL DEFAULT 0.0,
    `avg_base_salary` VARCHAR(50) DEFAULT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY `uq_job_roles_title` (`title`),
    UNIQUE KEY `uq_job_roles_slug` (`slug`),
    INDEX `idx_job_roles_category` (`category`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 6. role_required_skills table
DROP TABLE IF EXISTS `role_required_skills`;
CREATE TABLE `role_required_skills` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `job_role_id` INT NOT NULL,
    `skill_id` INT NOT NULL,
    `required_level` INT NOT NULL DEFAULT 3,
    `weight` FLOAT NOT NULL DEFAULT 1.0,
    `importance` VARCHAR(20) NOT NULL DEFAULT 'Important',
    `importance_multiplier` FLOAT NOT NULL DEFAULT 2.0,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY `uq_role_skill` (`job_role_id`, `skill_id`),
    INDEX `idx_role_skills_role` (`job_role_id`),
    INDEX `idx_role_skills_skill` (`skill_id`),
    CONSTRAINT `fk_rrs_job_role` FOREIGN KEY (`job_role_id`) REFERENCES `job_roles` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_rrs_skill` FOREIGN KEY (`skill_id`) REFERENCES `skills` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 7. student_skills table
DROP TABLE IF EXISTS `student_skills`;
CREATE TABLE `student_skills` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `student_id` INT NOT NULL,
    `skill_id` INT NOT NULL,
    `proficiency_level` INT NOT NULL DEFAULT 1,
    `is_verified` TINYINT(1) NOT NULL DEFAULT 0,
    `source` VARCHAR(30) NOT NULL DEFAULT 'self_reported',
    `verified_at` DATETIME DEFAULT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY `uq_student_skill` (`student_id`, `skill_id`),
    INDEX `idx_ss_student` (`student_id`),
    INDEX `idx_ss_skill` (`skill_id`),
    CONSTRAINT `fk_ss_student` FOREIGN KEY (`student_id`) REFERENCES `student_profiles` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_ss_skill` FOREIGN KEY (`skill_id`) REFERENCES `skills` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 8. opportunities table
DROP TABLE IF EXISTS `opportunities`;
CREATE TABLE `opportunities` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `title` VARCHAR(150) NOT NULL,
    `company_name` VARCHAR(120) NOT NULL,
    `type` VARCHAR(20) NOT NULL,
    `job_role_id` INT DEFAULT NULL,
    `description` TEXT NOT NULL,
    `location` VARCHAR(100) NOT NULL,
    `stipend_or_salary` VARCHAR(80) NOT NULL,
    `min_cgpa` FLOAT NOT NULL DEFAULT 0.0,
    `allowed_branches` VARCHAR(255) NOT NULL DEFAULT 'CSE,IT,ECE',
    `graduation_years` VARCHAR(100) NOT NULL DEFAULT '2025,2026',
    `application_deadline` DATETIME NOT NULL,
    `status` VARCHAR(20) NOT NULL DEFAULT 'open',
    `created_by_user_id` INT DEFAULT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX `idx_opp_company` (`company_name`),
    INDEX `idx_opp_type` (`type`),
    INDEX `idx_opp_status` (`status`),
    INDEX `idx_opp_deadline` (`application_deadline`),
    CONSTRAINT `fk_opp_job_role` FOREIGN KEY (`job_role_id`) REFERENCES `job_roles` (`id`) ON DELETE SET NULL,
    CONSTRAINT `fk_opp_creator` FOREIGN KEY (`created_by_user_id`) REFERENCES `users` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 9. opportunity_skills table
DROP TABLE IF EXISTS `opportunity_skills`;
CREATE TABLE `opportunity_skills` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `opportunity_id` INT NOT NULL,
    `skill_id` INT NOT NULL,
    `required_level` INT NOT NULL DEFAULT 3,
    `weight` FLOAT NOT NULL DEFAULT 1.0,
    `importance` VARCHAR(20) NOT NULL DEFAULT 'Important',
    `importance_multiplier` FLOAT NOT NULL DEFAULT 2.0,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY `uq_opportunity_skill` (`opportunity_id`, `skill_id`),
    INDEX `idx_opp_skills_opp` (`opportunity_id`),
    INDEX `idx_opp_skills_skill` (`skill_id`),
    CONSTRAINT `fk_os_opportunity` FOREIGN KEY (`opportunity_id`) REFERENCES `opportunities` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_os_skill` FOREIGN KEY (`skill_id`) REFERENCES `skills` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 10. applications table
DROP TABLE IF EXISTS `applications`;
CREATE TABLE `applications` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `opportunity_id` INT NOT NULL,
    `student_id` INT NOT NULL,
    `current_status` VARCHAR(30) NOT NULL DEFAULT 'Applied',
    `match_score_at_apply` FLOAT NOT NULL DEFAULT 0.0,
    `snapshot_data` LONGTEXT DEFAULT NULL,
    `applied_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY `uq_opportunity_student_application` (`opportunity_id`, `student_id`),
    INDEX `idx_apps_opp` (`opportunity_id`),
    INDEX `idx_apps_student` (`student_id`),
    INDEX `idx_apps_status` (`current_status`),
    CONSTRAINT `fk_app_opportunity` FOREIGN KEY (`opportunity_id`) REFERENCES `opportunities` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_app_student` FOREIGN KEY (`student_id`) REFERENCES `student_profiles` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 11. application_status_history table
DROP TABLE IF EXISTS `application_status_history`;
CREATE TABLE `application_status_history` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `application_id` INT NOT NULL,
    `status` VARCHAR(30) NOT NULL,
    `remarks` TEXT DEFAULT NULL,
    `changed_by_user_id` INT DEFAULT NULL,
    `changed_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX `idx_ash_app` (`application_id`),
    CONSTRAINT `fk_ash_application` FOREIGN KEY (`application_id`) REFERENCES `applications` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_ash_changed_by` FOREIGN KEY (`changed_by_user_id`) REFERENCES `users` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 12. learning_resources table
DROP TABLE IF EXISTS `learning_resources`;
CREATE TABLE `learning_resources` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `skill_id` INT NOT NULL,
    `title` VARCHAR(200) NOT NULL,
    `url` VARCHAR(500) NOT NULL,
    `resource_type` VARCHAR(30) NOT NULL DEFAULT 'Documentation',
    `estimated_hours` FLOAT NOT NULL DEFAULT 5.0,
    `difficulty_level` VARCHAR(20) NOT NULL DEFAULT 'Beginner',
    `is_free` TINYINT(1) NOT NULL DEFAULT 1,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX `idx_lr_skill` (`skill_id`),
    CONSTRAINT `fk_lr_skill` FOREIGN KEY (`skill_id`) REFERENCES `skills` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 13. skill_progress table
DROP TABLE IF EXISTS `skill_progress`;
CREATE TABLE `skill_progress` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `student_id` INT NOT NULL,
    `skill_id` INT NOT NULL,
    `status` VARCHAR(30) NOT NULL DEFAULT 'not_started',
    `hours_spent` FLOAT NOT NULL DEFAULT 0.0,
    `completed_at` DATETIME DEFAULT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY `uq_student_skill_progress` (`student_id`, `skill_id`),
    INDEX `idx_sp_student` (`student_id`),
    INDEX `idx_sp_skill` (`skill_id`),
    CONSTRAINT `fk_sp_student` FOREIGN KEY (`student_id`) REFERENCES `student_profiles` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_sp_skill` FOREIGN KEY (`skill_id`) REFERENCES `skills` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 14. quiz_questions table
DROP TABLE IF EXISTS `quiz_questions`;
CREATE TABLE `quiz_questions` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `skill_id` INT NOT NULL,
    `question_text` TEXT NOT NULL,
    `option_a` VARCHAR(255) NOT NULL,
    `option_b` VARCHAR(255) NOT NULL,
    `option_c` VARCHAR(255) NOT NULL,
    `option_d` VARCHAR(255) NOT NULL,
    `correct_option` CHAR(1) NOT NULL,
    `explanation` TEXT DEFAULT NULL,
    `difficulty` VARCHAR(20) NOT NULL DEFAULT 'medium',
    `target_level` INT NOT NULL DEFAULT 3,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX `idx_qq_skill` (`skill_id`),
    CONSTRAINT `fk_qq_skill` FOREIGN KEY (`skill_id`) REFERENCES `skills` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 15. quiz_attempts table
DROP TABLE IF EXISTS `quiz_attempts`;
CREATE TABLE `quiz_attempts` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `student_id` INT NOT NULL,
    `skill_id` INT NOT NULL,
    `total_questions` INT NOT NULL,
    `correct_answers` INT NOT NULL,
    `score_percentage` FLOAT NOT NULL,
    `passed` TINYINT(1) NOT NULL,
    `attempted_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX `idx_qa_student` (`student_id`),
    INDEX `idx_qa_skill` (`skill_id`),
    CONSTRAINT `fk_qa_student` FOREIGN KEY (`student_id`) REFERENCES `student_profiles` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_qa_skill` FOREIGN KEY (`skill_id`) REFERENCES `skills` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 16. notifications table
DROP TABLE IF EXISTS `notifications`;
CREATE TABLE `notifications` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT NOT NULL,
    `title` VARCHAR(150) NOT NULL,
    `message` TEXT NOT NULL,
    `notification_type` VARCHAR(30) NOT NULL DEFAULT 'status_update',
    `is_read` TINYINT(1) NOT NULL DEFAULT 0,
    `action_url` VARCHAR(255) DEFAULT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX `idx_notif_user` (`user_id`),
    INDEX `idx_notif_unread` (`user_id`, `is_read`),
    CONSTRAINT `fk_notif_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 17. xp_log table
DROP TABLE IF EXISTS `xp_log`;
CREATE TABLE `xp_log` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `student_id` INT NOT NULL,
    `activity_type` VARCHAR(50) NOT NULL,
    `points_earned` INT NOT NULL,
    `description` VARCHAR(255) NOT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX `idx_xp_student` (`student_id`),
    CONSTRAINT `fk_xp_student` FOREIGN KEY (`student_id`) REFERENCES `student_profiles` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

SET FOREIGN_KEY_CHECKS = 1;
