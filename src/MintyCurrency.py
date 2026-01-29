"""MintyCurrency - Currency system for MintyBot"""

import os

from dotenv import load_dotenv
from sqlalchemy import select

from . import MintyBot
from .lib import MintyCurrency_lib
from lib.sqlalchemy_lib import init_db
from lib.sqlalchemy_lib.engine import AsyncSessionLocal
from lib.sqlalchemy_lib.model import ServerInfo

load_dotenv()

client = MintyBot.client

async def MCORM_Init():
    """Initialize MintyCurrency ORM Service"""
    print("[MintyCurrency] DB Connection Started")
    try:
        await init_db.init_db()
        print("[MintyCurrency] DB Connection Completed")
    except Exception as e:
        print(f"[MintyCurrency] DB Connection Failed: {e}")
        raise


async def Currency_process(message):
    """Process MintyCurrency Commands"""
    if message.author.bot:
        return
    
    try:
        async with AsyncSessionLocal() as db:
            stmt = select(ServerInfo).where(ServerInfo.user_id == message.author.id)
            result = await db.execute(stmt)
            user = result.scalars().first()
            
            if user:
                try:
                    # Award currency based on message length
                    message_length = len(message.content)
                    current_balance = int(user.user_balance) if user.user_balance else 0
                    user.user_balance = current_balance + message_length
                    await db.commit()
                except Exception as e:
                    await db.rollback()
                    print(f"[MintyCurrency] Currency Update Failed: {e}")
    except Exception as e:
        print(f"[MintyCurrency] Currency Process Failed: {e}")




@client.command()
async def register(ctx):
    """Register to MintyCurrency system"""
    if MintyBot.is_channel_enabled(ctx.channel.id):
        await MintyCurrency_lib.UserCurrency.register(ctx)


@client.command()
async def daily(ctx):
    """Claim daily bonus of 1000 currency"""
    if MintyBot.is_channel_enabled(ctx.channel.id):
        await MintyCurrency_lib.UserCurrency.daily_check(ctx)

@client.command()
async def money(ctx):
    """Check your current balance"""
    if MintyBot.is_channel_enabled(ctx.channel.id):
        await MintyCurrency_lib.UserCurrency.user_balance_check(ctx)


@client.command()
async def transfer(ctx, name: str, amount: int):
    """Transfer currency to another user"""
    if MintyBot.is_channel_enabled(ctx.channel.id):
        await MintyCurrency_lib.UserCurrency.user_transfer(ctx)


@client.command()
async def work(ctx):
    """Work to earn random currency"""
    if MintyBot.is_channel_enabled(ctx.channel.id):
        await MintyCurrency_lib.UserCurrency.user_work(ctx)


@client.command()
async def crime(ctx):
    """Commit crime to earn high-risk currency"""
    if MintyBot.is_channel_enabled(ctx.channel.id):
        await MintyCurrency_lib.UserCurrency.user_crime(ctx)


@client.command()
async def gamble(ctx):
    """Gamble your currency"""
    if MintyBot.is_channel_enabled(ctx.channel.id):
        await MintyCurrency_lib.UserCurrency.user_gamble(ctx)


@client.command()
async def leaderboard(ctx):
    """Display currency leaderboard"""
    if MintyBot.is_channel_enabled(ctx.channel.id):
        await MintyCurrency_lib.UserCurrency.user_leaderboard(ctx)


@client.command()
async def profile(ctx):
    """Check user profile"""
    if MintyBot.is_channel_enabled(ctx.channel.id):
        try:
            await ctx.send(f"{MintyCurrency_lib.UserCurrency.__repr__()}")
            await ctx.send("[MintyCurrency] 사용자 정보 체크")
            print(f"{MintyCurrency_lib.UserCurrency.__repr__()}")
            print("[MintyCurrency] 사용자 정보 체크")
        except Exception as e:
            await ctx.send(f"프로필 조회 중 에러: {e}")

