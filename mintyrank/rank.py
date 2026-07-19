"""MintyRank - Leveling / XP system (SQLAlchemy, per-guild)"""

import discord
from discord.ext import commands
from sqlalchemy import select, func, or_, and_

from src import MintyBot, settings
from lib.sqlalchemy_lib.engine import AsyncSessionLocal
from lib.sqlalchemy_lib.model import UserRank, GuildSettings, ServerShopInfo, UserInventory
from mintyrank import rank_card

client = MintyBot.client


async def get_user_row(guild_id: int, user_id: int) -> UserRank:
    """Fetch a user's rank row, or an unsaved default if they have none yet."""
    async with AsyncSessionLocal() as db:
        stmt = select(UserRank).where(UserRank.guild_id == guild_id, UserRank.user_id == user_id)
        result = await db.execute(stmt)
        user = result.scalars().first()
        if user is None:
            return UserRank(guild_id=guild_id, user_id=user_id, level=1, experience=0, max_experience=100)
        return user


async def get_rank_position(guild_id: int, level: int, experience: int) -> int:
    """1-indexed position on the guild leaderboard for the given level/experience."""
    async with AsyncSessionLocal() as db:
        stmt = select(func.count()).select_from(UserRank).where(
            UserRank.guild_id == guild_id,
            or_(
                UserRank.level > level,
                and_(UserRank.level == level, UserRank.experience > experience),
            ),
        )
        result = await db.execute(stmt)
        higher_count = result.scalar() or 0
        return higher_count + 1


async def get_leaderboard(guild_id: int, limit: int = 10):
    async with AsyncSessionLocal() as db:
        stmt = (
            select(UserRank)
            .where(UserRank.guild_id == guild_id)
            .order_by(UserRank.level.desc(), UserRank.experience.desc())
            .limit(limit)
        )
        result = await db.execute(stmt)
        return result.scalars().all()


async def is_levelup_message_enabled(guild_id: int) -> bool:
    async with AsyncSessionLocal() as db:
        stmt = select(GuildSettings.levelup_message_enabled).where(GuildSettings.guild_id == guild_id)
        result = await db.execute(stmt)
        value = result.scalars().first()
        return True if value is None else bool(value)


async def add_experience_and_save(member, guild_id: int, text: str):
    """Add XP for one message. Returns (level, experience, max_experience, leveled_up)."""
    async with AsyncSessionLocal() as db:
        stmt = select(UserRank).where(
            UserRank.guild_id == guild_id, UserRank.user_id == member.id
        ).with_for_update()
        result = await db.execute(stmt)
        user = result.scalars().first()

        if user is None:
            # NOTE: SQLAlchemy Column(default=...) is only applied at flush time, not on
            # the transient Python object - level/experience/max_experience would still
            # be None here (and blow up the arithmetic below) if left unset.
            user = UserRank(guild_id=guild_id, user_id=member.id, nickname=member.name,
                             level=1, experience=0, max_experience=100)
            db.add(user)

        user.nickname = member.name
        user.experience = (user.experience or 0) + len(text)

        leveled_up = False
        while user.experience >= user.max_experience:
            user.experience -= user.max_experience
            user.level += 1
            user.max_experience = int(user.max_experience * (1.2) ** user.level)
            leveled_up = True

        await db.commit()
        return user.level, user.experience, user.max_experience, leveled_up


async def set_card_color(guild_id: int, user_id: int, hex_color: str) -> None:
    async with AsyncSessionLocal() as db:
        stmt = select(UserRank).where(UserRank.guild_id == guild_id, UserRank.user_id == user_id)
        result = await db.execute(stmt)
        user = result.scalars().first()
        if user is None:
            user = UserRank(guild_id=guild_id, user_id=user_id, card_color=hex_color,
                             level=1, experience=0, max_experience=100)
            db.add(user)
        else:
            user.card_color = hex_color
        await db.commit()


@client.command()
@commands.guild_only()
async def rank(ctx):
    if not MintyBot.is_channel_enabled(ctx.channel.id):
        return

    user = await get_user_row(ctx.guild.id, ctx.author.id)
    position = await get_rank_position(ctx.guild.id, user.level, user.experience)

    try:
        buf = await rank_card.render_level_card(
            ctx.author, user.level, user.experience, user.max_experience, position, user.card_color
        )
        await ctx.send(file=discord.File(buf, filename="rank.png"))
    except Exception as e:
        settings.logger.exception("[MintyRank] Level card render failed")
        await ctx.send(
            f"```level : {user.level}\n"
            f"exp : {user.experience} / {user.max_experience}\n"
            f"nickname : {ctx.author.display_name}\n```"
        )


@client.command(name="ranktop", aliases=["ranklb"])
@commands.guild_only()
async def rank_leaderboard(ctx):
    if not MintyBot.is_channel_enabled(ctx.channel.id):
        return

    top_users = await get_leaderboard(ctx.guild.id, limit=10)
    if not top_users:
        await ctx.send("[MintyRank] 아직 랭킹 데이터가 없습니다.")
        return

    message = "```\n[📈 레벨 기준 상위 10명 랭킹]\n\n"
    for i, u in enumerate(top_users, start=1):
        medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else "  "
        name = (u.nickname or str(u.user_id))[:15]
        message += f"{medal} {i:2d}위 | {name:15s} | Lv.{u.level:<3d} | {u.experience}/{u.max_experience} XP\n"
    message += "```"
    await ctx.send(message)


@client.group(name="card", invoke_without_command=True)
@commands.guild_only()
async def card(ctx):
    await ctx.send("사용법: `!card color <아이템 이름>` (상점에서 구매한 색상 프리셋 중 하나)")


@card.command(name="color")
@commands.guild_only()
async def card_color(ctx, *, item_name: str = None):
    """구매한 card_color 아이템으로 레벨 카드 색상을 변경."""
    if not item_name:
        await ctx.send("사용법: `!card color <아이템 이름>`")
        return

    async with AsyncSessionLocal() as db:
        item_result = await db.execute(
            select(ServerShopInfo).where(
                ServerShopInfo.guild_id == ctx.guild.id,
                ServerShopInfo.item_name == item_name,
                ServerShopInfo.item_type == "card_color",
            )
        )
        item = item_result.scalars().first()
        if item is None:
            await ctx.send(f"[MintyRank] '{item_name}' 색상 아이템을 상점에서 찾을 수 없습니다.")
            return

        owned_result = await db.execute(
            select(UserInventory).where(
                UserInventory.guild_id == ctx.guild.id,
                UserInventory.user_id == ctx.author.id,
                UserInventory.item_id == item.item_id,
            )
        )
        if owned_result.scalars().first() is None:
            await ctx.send(f"[MintyRank] '{item.item_name}'을(를) 보유하고 있지 않습니다. `!shop buy {item.item_name}`으로 먼저 구매하세요.")
            return

    await set_card_color(ctx.guild.id, ctx.author.id, item.item_value or "#5865F2")
    await ctx.send(f"[MintyRank] 레벨 카드 색상을 '{item.item_name}'(으)로 변경했습니다. `!rank`로 확인해보세요.")
