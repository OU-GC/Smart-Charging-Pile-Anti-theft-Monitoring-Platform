-- ---------------------------------------------------------------------------
-- 智慧充電樁防盜監控平台 - 資料庫結構
--
-- 適用：MySQL / MariaDB
-- 用法：mysql -u <user> -p < schema.sql
--
-- 說明：密碼以 PHP password_hash() 雜湊後儲存（bcrypt），
--       不提供預設帳號，請透過網頁註冊頁建立帳號。
-- ---------------------------------------------------------------------------

CREATE DATABASE IF NOT EXISTS `ganai_database`
    DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE `ganai_database`;

-- 使用者資料表（User_Password 存 bcrypt 雜湊，長度 255 足夠）
CREATE TABLE IF NOT EXISTS `ganai_user` (
  `User_ID`       VARCHAR(64)  NOT NULL,
  `User_Password` VARCHAR(255) NOT NULL,
  `User_Photo`    VARCHAR(255) DEFAULT NULL,
  PRIMARY KEY (`User_ID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
