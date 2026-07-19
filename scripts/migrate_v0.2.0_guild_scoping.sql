-- v0.2.0 migration: scope currency + rank data per-guild.
--
-- Context: MintyBot is in 5 guilds but user_balance/level were previously
-- global-per-user (one balance/level shared across every server the bot is
-- in). This migration adds guild_id to serverinfo/servershopinfo and creates
-- a new SQLAlchemy-managed user_rank table (replacing the old raw-mariadb
-- mintyrank.user_rank), seeding every existing row into all 5 known guilds
-- (one-time copy, decided with the bot owner since there's no way to know
-- which guild each pre-existing balance/level "belongs" to).
--
-- Guild IDs (from GET /users/@me/guilds via the bot token, 2026-07-19):
--   1172715799690088488  배고픈루아님의 서버
--   1269239229561442366  봇치
--   1309821733326295100  테스트
--   1370059422604464128  Mint World
--   1399898550774796338  준영♥예슬
--
-- Idempotent: safe to re-run. Each step is guarded so a partial/second run
-- is a no-op instead of double-seeding.
--
-- Backups taken before running this (see scratchpad/db_backup/*.sql):
--   minty_currency_DB, minty_server_DB, mintyrank (mariadb-dump --single-transaction)

-- =====================================================================
-- 1. minty_currency_DB.serverinfo: add guild_id, reshape PK, seed x5
-- =====================================================================
USE minty_currency_DB;

SET @has_guild_id := (
  SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'minty_currency_DB' AND TABLE_NAME = 'serverinfo' AND COLUMN_NAME = 'guild_id'
);

SET @sql := IF(@has_guild_id = 0,
  'ALTER TABLE serverinfo ADD COLUMN guild_id BIGINT NULL AFTER user_id',
  'SELECT 1');
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- Drop the old single-column PK/AUTO_INCREMENT only if it's still there
-- (i.e. guild_id was just added and nothing has been seeded/re-keyed yet).
SET @pk_is_user_id_only := (
  SELECT COUNT(*) FROM information_schema.STATISTICS
  WHERE TABLE_SCHEMA = 'minty_currency_DB' AND TABLE_NAME = 'serverinfo'
    AND INDEX_NAME = 'PRIMARY' AND COLUMN_NAME = 'user_id'
) AND NOT (
  SELECT COUNT(*) FROM information_schema.STATISTICS
  WHERE TABLE_SCHEMA = 'minty_currency_DB' AND TABLE_NAME = 'serverinfo'
    AND INDEX_NAME = 'PRIMARY' AND COLUMN_NAME = 'guild_id'
);

SET @sql := IF(@pk_is_user_id_only > 0,
  'ALTER TABLE serverinfo MODIFY COLUMN user_id BIGINT NOT NULL, DROP PRIMARY KEY',
  'SELECT 1');
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- Drop any leftover UNIQUE indexes on user_id alone (the old model declared
-- both primary_key=True and unique=True/index=True, which created a
-- separate unique index on top of the PK) - these would block seeding
-- multiple guild-scoped rows for the same user_id.
SET @idx := (
  SELECT INDEX_NAME FROM information_schema.STATISTICS
  WHERE TABLE_SCHEMA = 'minty_currency_DB' AND TABLE_NAME = 'serverinfo'
    AND INDEX_NAME <> 'PRIMARY' AND COLUMN_NAME = 'user_id'
  LIMIT 1
);
SET @sql := IF(@idx IS NOT NULL, CONCAT('ALTER TABLE serverinfo DROP INDEX `', @idx, '`'), 'SELECT 1');
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @idx := (
  SELECT INDEX_NAME FROM information_schema.STATISTICS
  WHERE TABLE_SCHEMA = 'minty_currency_DB' AND TABLE_NAME = 'serverinfo'
    AND INDEX_NAME <> 'PRIMARY' AND COLUMN_NAME = 'user_id'
  LIMIT 1
);
SET @sql := IF(@idx IS NOT NULL, CONCAT('ALTER TABLE serverinfo DROP INDEX `', @idx, '`'), 'SELECT 1');
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- Seed: copy every still-unscoped row (guild_id IS NULL) into each guild.
-- Each INSERT only ever matches the original rows, since newly-inserted
-- copies always have guild_id set.
INSERT INTO serverinfo (guild_id, user_id, user_balance, last_login, user_daily_streak, last_work, last_crime, user_name)
SELECT 1172715799690088488, user_id, user_balance, last_login, user_daily_streak, last_work, last_crime, user_name FROM serverinfo WHERE guild_id IS NULL;
INSERT INTO serverinfo (guild_id, user_id, user_balance, last_login, user_daily_streak, last_work, last_crime, user_name)
SELECT 1269239229561442366, user_id, user_balance, last_login, user_daily_streak, last_work, last_crime, user_name FROM serverinfo WHERE guild_id IS NULL;
INSERT INTO serverinfo (guild_id, user_id, user_balance, last_login, user_daily_streak, last_work, last_crime, user_name)
SELECT 1309821733326295100, user_id, user_balance, last_login, user_daily_streak, last_work, last_crime, user_name FROM serverinfo WHERE guild_id IS NULL;
INSERT INTO serverinfo (guild_id, user_id, user_balance, last_login, user_daily_streak, last_work, last_crime, user_name)
SELECT 1370059422604464128, user_id, user_balance, last_login, user_daily_streak, last_work, last_crime, user_name FROM serverinfo WHERE guild_id IS NULL;
INSERT INTO serverinfo (guild_id, user_id, user_balance, last_login, user_daily_streak, last_work, last_crime, user_name)
SELECT 1399898550774796338, user_id, user_balance, last_login, user_daily_streak, last_work, last_crime, user_name FROM serverinfo WHERE guild_id IS NULL;

DELETE FROM serverinfo WHERE guild_id IS NULL;

SET @sql := IF((SELECT COUNT(*) FROM serverinfo WHERE guild_id IS NULL) = 0,
  'ALTER TABLE serverinfo MODIFY COLUMN guild_id BIGINT NOT NULL',
  'SELECT 1');
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @has_composite_pk := (
  SELECT COUNT(*) FROM information_schema.STATISTICS
  WHERE TABLE_SCHEMA = 'minty_currency_DB' AND TABLE_NAME = 'serverinfo'
    AND INDEX_NAME = 'PRIMARY' AND COLUMN_NAME = 'guild_id'
);
SET @sql := IF(@has_composite_pk = 0,
  'ALTER TABLE serverinfo ADD PRIMARY KEY (guild_id, user_id)',
  'SELECT 1');
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- =====================================================================
-- 2. minty_currency_DB.servershopinfo: add guild_id/item_type/item_value, seed x5
-- =====================================================================
SET @has_guild_id := (
  SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'minty_currency_DB' AND TABLE_NAME = 'servershopinfo' AND COLUMN_NAME = 'guild_id'
);
SET @sql := IF(@has_guild_id = 0,
  'ALTER TABLE servershopinfo ADD COLUMN guild_id BIGINT NULL AFTER item_id, ADD COLUMN item_type VARCHAR(30) NOT NULL DEFAULT ''misc'', ADD COLUMN item_value VARCHAR(255) NULL',
  'SELECT 1');
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

INSERT INTO servershopinfo (guild_id, item_name, item_price, item_description, item_type, item_value)
SELECT 1172715799690088488, item_name, item_price, item_description, item_type, item_value FROM servershopinfo WHERE guild_id IS NULL;
INSERT INTO servershopinfo (guild_id, item_name, item_price, item_description, item_type, item_value)
SELECT 1269239229561442366, item_name, item_price, item_description, item_type, item_value FROM servershopinfo WHERE guild_id IS NULL;
INSERT INTO servershopinfo (guild_id, item_name, item_price, item_description, item_type, item_value)
SELECT 1309821733326295100, item_name, item_price, item_description, item_type, item_value FROM servershopinfo WHERE guild_id IS NULL;
INSERT INTO servershopinfo (guild_id, item_name, item_price, item_description, item_type, item_value)
SELECT 1370059422604464128, item_name, item_price, item_description, item_type, item_value FROM servershopinfo WHERE guild_id IS NULL;
INSERT INTO servershopinfo (guild_id, item_name, item_price, item_description, item_type, item_value)
SELECT 1399898550774796338, item_name, item_price, item_description, item_type, item_value FROM servershopinfo WHERE guild_id IS NULL;

DELETE FROM servershopinfo WHERE guild_id IS NULL;

SET @sql := IF((SELECT COUNT(*) FROM servershopinfo WHERE guild_id IS NULL) = 0,
  'ALTER TABLE servershopinfo MODIFY COLUMN guild_id BIGINT NOT NULL',
  'SELECT 1');
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @has_idx := (
  SELECT COUNT(*) FROM information_schema.STATISTICS
  WHERE TABLE_SCHEMA = 'minty_currency_DB' AND TABLE_NAME = 'servershopinfo' AND INDEX_NAME = 'idx_guild_item_name'
);
SET @sql := IF(@has_idx = 0,
  'ALTER TABLE servershopinfo ADD INDEX idx_guild_item_name (guild_id, item_name)',
  'SELECT 1');
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- =====================================================================
-- 3. New minty_currency_DB.user_rank table, seeded x5 from mintyrank.user_rank
--    (old mintyrank DB is left untouched as a rollback reference)
-- =====================================================================
CREATE TABLE IF NOT EXISTS user_rank (
  guild_id BIGINT NOT NULL,
  user_id BIGINT NOT NULL,
  nickname VARCHAR(255),
  level INT DEFAULT 1,
  experience INT DEFAULT 0,
  max_experience INT DEFAULT 100,
  card_color VARCHAR(7) DEFAULT '#5865F2',
  PRIMARY KEY (guild_id, user_id)
);

SET @already_seeded := (SELECT COUNT(*) FROM user_rank);
SET @sql := IF(@already_seeded = 0,
  'INSERT INTO user_rank (guild_id, user_id, nickname, level, experience, max_experience)
     SELECT 1172715799690088488, user_id, nickname, level, experience, max_experience FROM mintyrank.user_rank
   UNION ALL
   SELECT 1269239229561442366, user_id, nickname, level, experience, max_experience FROM mintyrank.user_rank
   UNION ALL
   SELECT 1309821733326295100, user_id, nickname, level, experience, max_experience FROM mintyrank.user_rank
   UNION ALL
   SELECT 1370059422604464128, user_id, nickname, level, experience, max_experience FROM mintyrank.user_rank
   UNION ALL
   SELECT 1399898550774796338, user_id, nickname, level, experience, max_experience FROM mintyrank.user_rank',
  'SELECT 1');
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- =====================================================================
-- Verification (informational output)
-- =====================================================================
SELECT 'serverinfo' AS tbl, COUNT(*) AS row_count, COUNT(DISTINCT guild_id) AS guilds FROM serverinfo
UNION ALL
SELECT 'servershopinfo', COUNT(*), COUNT(DISTINCT guild_id) FROM servershopinfo
UNION ALL
SELECT 'user_rank', COUNT(*), COUNT(DISTINCT guild_id) FROM user_rank;
