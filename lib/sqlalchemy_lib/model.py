from sqlalchemy import Column, Integer, BigInteger, String, DateTime, Boolean, func, Date, ForeignKey
from sqlalchemy.orm import declarative_base
from datetime import date, datetime

Base = declarative_base()

class ServerInfo(Base):
    """
    guild_id = BigInteger
    user_id = BigInteger
    user_balance= BigInteger
    last_login = DateTime
    user_daily_streak = Integer
    last_work = DateTime
    last_crime = DateTime
    """
    __tablename__ = "serverinfo"

    guild_id = Column(BigInteger, primary_key=True)
    user_id = Column(BigInteger, primary_key=True, index=True)
    user_balance = Column(BigInteger, unique=False, nullable=False)
    last_login = Column(Date, default=date.today)
    user_daily_streak = Column(Integer, default=0)
    last_work = Column(DateTime, default=datetime.now)
    last_crime = Column(DateTime, default=datetime.now)
    user_name = Column(String, unique=False, nullable=False)

class ServerShopInfo(Base):
    """
    item_id = Integer
    guild_id = BigInteger
    item_name = String
    item_price = BigInteger
    item_description = String
    item_type = String  # "misc" | "card_color"
    item_value = String  # e.g. hex color for card_color items
    """
    __tablename__ = "servershopinfo"

    item_id = Column(Integer, unique=True, primary_key=True, index=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False, index=True)
    item_name = Column(String, unique=False, nullable=False)
    item_price = Column(BigInteger, unique=False, nullable=False)
    item_description = Column(String, unique=False, nullable=False)
    item_type = Column(String(30), nullable=False, default="misc")
    item_value = Column(String(255), nullable=True)


class UserRank(Base):
    """Per-guild leveling data. Replaces the old raw-mariadb mintyrank.user_rank table."""
    __tablename__ = "user_rank"

    guild_id = Column(BigInteger, primary_key=True)
    user_id = Column(BigInteger, primary_key=True, index=True)
    nickname = Column(String(255))
    level = Column(Integer, default=1)
    experience = Column(Integer, default=0)
    max_experience = Column(Integer, default=100)
    card_color = Column(String(7), default="#5865F2")


class UserInventory(Base):
    """Items a user owns per guild (e.g. purchased level-card color presets)."""
    __tablename__ = "user_inventory"

    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False, index=True)
    user_id = Column(BigInteger, nullable=False, index=True)
    item_id = Column(Integer, ForeignKey("servershopinfo.item_id"), nullable=False)
    acquired_at = Column(DateTime, default=datetime.now)


class GuildSettings(Base):
    """Per-guild configuration, editable from the web dashboard or by the guild owner."""
    __tablename__ = "guild_settings"

    guild_id = Column(BigInteger, primary_key=True)

    welcome_enabled = Column(Boolean, default=False)
    welcome_channel_id = Column(BigInteger, nullable=True)
    welcome_message = Column(String(500), default="{user}님, {server}에 오신 것을 환영합니다! 🎉")

    mod_log_channel_id = Column(BigInteger, nullable=True)

    levelup_message_enabled = Column(Boolean, default=True)

    automod_profanity = Column(Boolean, default=False)
    automod_spam = Column(Boolean, default=False)
    automod_image_filter = Column(Boolean, default=False)
    automod_spam_limit = Column(Integer, default=5)      # messages
    automod_spam_seconds = Column(Integer, default=5)     # within N seconds

    warn_auto_action_enabled = Column(Boolean, default=False)
    warn_auto_action_threshold = Column(Integer, default=3)
    warn_auto_action = Column(String(20), default="timeout")  # timeout | kick | ban
    warn_auto_timeout_minutes = Column(Integer, default=10)


class ModWarning(Base):
    """A single moderation warning issued to a user in a guild."""
    __tablename__ = "mod_warnings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False, index=True)
    user_id = Column(BigInteger, nullable=False, index=True)
    moderator_id = Column(BigInteger, nullable=False)
    reason = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.now)
