"""MintyModeration library - warnings, mod-log, welcome messages, automod."""

import re
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta

import discord
from sqlalchemy import select, func

from src import settings
from lib.sqlalchemy_lib.engine import AsyncSessionLocal
from lib.sqlalchemy_lib.model import GuildSettings, ModWarning

_DEFAULT_WELCOME = "{user}님, {server}에 오신 것을 환영합니다! 🎉"

# Small representative bad-word list. Not exhaustive - automod_profanity is a
# best-effort filter, not a full moderation solution.
_PROFANITY_WORDS = [
    "시발", "씨발", "병신", "개새끼", "지랄", "좆", "fuck", "bitch", "asshole",
]

# In-memory spam tracking: {(guild_id, user_id): deque[timestamp]}
_recent_messages: dict = defaultdict(lambda: deque(maxlen=20))


def _default_guild_settings(guild_id: int) -> GuildSettings:
    """A transient GuildSettings with real default values filled in.

    SQLAlchemy's Column(default=...) is only applied at flush/INSERT time, not
    on a bare Python object - `GuildSettings(guild_id=guild_id)` alone would
    leave every other field as None until the row is actually written and
    re-read from the DB.
    """
    return GuildSettings(
        guild_id=guild_id,
        welcome_enabled=False,
        welcome_channel_id=None,
        welcome_message=_DEFAULT_WELCOME,
        mod_log_channel_id=None,
        levelup_message_enabled=True,
        automod_profanity=False,
        automod_spam=False,
        automod_image_filter=False,
        automod_spam_limit=5,
        automod_spam_seconds=5,
        warn_auto_action_enabled=False,
        warn_auto_action_threshold=3,
        warn_auto_action="timeout",
        warn_auto_timeout_minutes=10,
    )


async def get_settings(guild_id: int) -> GuildSettings:
    """Fetch a guild's settings row, or an unsaved default if none exists yet."""
    async with AsyncSessionLocal() as db:
        stmt = select(GuildSettings).where(GuildSettings.guild_id == guild_id)
        result = await db.execute(stmt)
        row = result.scalars().first()
        if row is None:
            return _default_guild_settings(guild_id)
        return row


async def upsert_settings(guild_id: int, **fields) -> None:
    async with AsyncSessionLocal() as db:
        stmt = select(GuildSettings).where(GuildSettings.guild_id == guild_id)
        result = await db.execute(stmt)
        row = result.scalars().first()
        if row is None:
            row = _default_guild_settings(guild_id)
            db.add(row)
        for key, value in fields.items():
            setattr(row, key, value)
        await db.commit()


async def send_mod_log(guild: discord.Guild, description: str, color=discord.Color.orange()) -> None:
    gs = await get_settings(guild.id)
    if not gs.mod_log_channel_id:
        return
    channel = guild.get_channel(gs.mod_log_channel_id)
    if channel is None:
        return
    try:
        embed = discord.Embed(description=description, color=color, timestamp=datetime.now())
        await channel.send(embed=embed)
    except Exception as e:
        settings.logger.warning(f"[MintyModeration] mod-log send failed: {e}")


async def add_warning(guild_id: int, user_id: int, moderator_id: int, reason: str) -> int:
    """Record a warning, return the user's total warning count in this guild."""
    async with AsyncSessionLocal() as db:
        db.add(ModWarning(guild_id=guild_id, user_id=user_id, moderator_id=moderator_id, reason=reason))
        await db.commit()

        count_stmt = select(func.count()).select_from(ModWarning).where(
            ModWarning.guild_id == guild_id, ModWarning.user_id == user_id
        )
        result = await db.execute(count_stmt)
        return result.scalar() or 0


async def get_warnings(guild_id: int, user_id: int):
    async with AsyncSessionLocal() as db:
        stmt = (
            select(ModWarning)
            .where(ModWarning.guild_id == guild_id, ModWarning.user_id == user_id)
            .order_by(ModWarning.created_at.desc())
        )
        result = await db.execute(stmt)
        return result.scalars().all()


async def maybe_apply_auto_action(guild: discord.Guild, member: discord.Member, warning_count: int) -> str:
    """If the guild has warn-escalation enabled and the threshold is met, apply it. Returns a description or ''."""
    gs = await get_settings(guild.id)
    if not gs.warn_auto_action_enabled or warning_count < gs.warn_auto_action_threshold:
        return ""

    action = gs.warn_auto_action
    try:
        if action == "kick":
            await member.kick(reason=f"경고 {warning_count}회 누적 자동 제재")
            return f"경고 {warning_count}회 누적으로 자동 추방되었습니다."
        elif action == "ban":
            await member.ban(reason=f"경고 {warning_count}회 누적 자동 제재")
            return f"경고 {warning_count}회 누적으로 자동 차단되었습니다."
        else:  # timeout
            until = datetime.now() + timedelta(minutes=gs.warn_auto_timeout_minutes)
            await member.timeout(until, reason=f"경고 {warning_count}회 누적 자동 제재")
            return f"경고 {warning_count}회 누적으로 {gs.warn_auto_timeout_minutes}분간 타임아웃되었습니다."
    except discord.Forbidden:
        return "경고 임계치에 도달했지만 봇 권한 부족으로 자동 제재를 적용하지 못했습니다."
    except Exception as e:
        settings.logger.warning(f"[MintyModeration] auto action failed: {e}")
        return ""


async def send_welcome(member: discord.Member) -> None:
    gs = await get_settings(member.guild.id)
    if not gs.welcome_enabled or not gs.welcome_channel_id:
        return
    channel = member.guild.get_channel(gs.welcome_channel_id)
    if channel is None:
        return
    template = gs.welcome_message or _DEFAULT_WELCOME
    text = template.replace("{user}", member.mention).replace("{server}", member.guild.name)
    try:
        await channel.send(text)
    except Exception as e:
        settings.logger.warning(f"[MintyModeration] welcome send failed: {e}")


def _contains_profanity(content: str) -> bool:
    lowered = content.lower()
    return any(word in content or word in lowered for word in _PROFANITY_WORDS)


def _is_spamming(guild_id: int, user_id: int, limit: int, window_seconds: int) -> bool:
    key = (guild_id, user_id)
    now = time.monotonic()
    bucket = _recent_messages[key]
    bucket.append(now)
    while bucket and now - bucket[0] > window_seconds:
        bucket.popleft()
    return len(bucket) > limit


async def check_automod(message: discord.Message) -> str:
    """Return a violation reason string if the message should be removed, else ''."""
    if message.guild is None or message.author.bot:
        return ""

    gs = await get_settings(message.guild.id)

    if gs.automod_profanity and _contains_profanity(message.content):
        return "부적절한 언어 사용"

    if gs.automod_image_filter and message.attachments:
        if any((a.content_type or "").startswith("image/") for a in message.attachments):
            return "이미지 첨부 제한"

    if gs.automod_spam and _is_spamming(
        message.guild.id, message.author.id, gs.automod_spam_limit, gs.automod_spam_seconds
    ):
        return "도배(스팸) 감지"

    return ""
