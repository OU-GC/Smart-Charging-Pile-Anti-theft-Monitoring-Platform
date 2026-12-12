-- ---------------------------------------------------------------------------
-- Smart Charging Pile Anti-theft Monitoring Platform - database schema
--
-- For:   MySQL / MariaDB
-- Usage: mysql -u <user> -p < schema.sql
--
-- Passwords are stored as PHP password_hash() (bcrypt) hashes.
-- No default account is created; register one on the web page.
-- ---------------------------------------------------------------------------

CREATE DATABASE IF NOT EXISTS `ganai_database`
    DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE `ganai_database`;

-- Users (User_Password holds a bcrypt hash; 255 characters is enough)
CREATE TABLE IF NOT EXISTS `ganai_user` (
  `User_ID`       VARCHAR(64)  NOT NULL,
  `User_Password` VARCHAR(255) NOT NULL,
  `User_Photo`    VARCHAR(255) DEFAULT NULL,
  PRIMARY KEY (`User_ID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
