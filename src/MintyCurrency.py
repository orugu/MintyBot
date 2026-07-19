"""MintyCurrency - Currency system for MintyBot"""

import os

from discord.ext import commands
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
    
    if message.guild is None:
        return

    try:
        async with AsyncSessionLocal() as db:
            stmt = select(ServerInfo).where(
                ServerInfo.guild_id == message.guild.id, ServerInfo.user_id == message.author.id
            )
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
@commands.guild_only()
async def register(ctx):
    """Register to MintyCurrency system"""
    if MintyBot.is_channel_enabled(ctx.channel.id):
        await MintyCurrency_lib.UserCurrency.register(ctx)


@client.command()
@commands.guild_only()
async def daily(ctx):
    """Claim daily bonus of 1000 currency"""
    if MintyBot.is_channel_enabled(ctx.channel.id):
        await MintyCurrency_lib.UserCurrency.daily_check(ctx)

@client.command()
@commands.guild_only()
async def money(ctx, action: str = None, target = None, amount: int = None):
    """Check your current balance or add/remove money (guild owner only)
    Usage: 
    - !money (check balance)
    - !money add @user amount (guild owner only)
    - !money remove @user amount (guild owner only)
    """
    if not MintyBot.is_channel_enabled(ctx.channel.id):
        return
    
    # !money 명령어 (잔액 확인)
    if action is None:
        await MintyCurrency_lib.UserCurrency.user_balance_check(ctx)
    
    # !money add @user amount 명령어 (서버장이 돈 지급)
    elif action.lower() == "add":
        if target is None or amount is None:
            await ctx.send("[MintyCurrency] 사용법: !money add @user 금액")
            return
        
        try:
            # target이 mentions에 있는지 확인
            if not ctx.message.mentions:
                await ctx.send("[MintyCurrency] 사용법: !money add @user 금액")
                return
            
            target_member = ctx.message.mentions[0]
            await MintyCurrency_lib.UserCurrency.guild_owner_add_money(ctx, target_member, amount)
        except Exception as e:
            print(f"[MintyCurrency] Money add command error: {e}")
            await ctx.send("[MintyCurrency] 명령어 실행 중 오류가 발생했습니다.")
    
    # !money remove @user amount 명령어 (서버장이 돈 차감)
    elif action.lower() == "remove":
        if target is None or amount is None:
            await ctx.send("[MintyCurrency] 사용법: !money remove @user 금액")
            return
        
        try:
            # target이 mentions에 있는지 확인
            if not ctx.message.mentions:
                await ctx.send("[MintyCurrency] 사용법: !money remove @user 금액")
                return
            
            target_member = ctx.message.mentions[0]
            await MintyCurrency_lib.UserCurrency.guild_owner_remove_money(ctx, target_member, amount)
        except Exception as e:
            print(f"[MintyCurrency] Money remove command error: {e}")
            await ctx.send("[MintyCurrency] 명령어 실행 중 오류가 발생했습니다.")
    
    else:
        await ctx.send("[MintyCurrency] 올바른 명령어가 아닙니다. !money, !money add @user 금액 또는 !money remove @user 금액을 사용해주세요.")


@client.command()
@commands.guild_only()
async def transfer(ctx, name: str, amount: int):
    """Transfer currency to another user"""
    if MintyBot.is_channel_enabled(ctx.channel.id):
        await MintyCurrency_lib.UserCurrency.user_transfer(ctx)


@client.command()
@commands.guild_only()
async def give(ctx):
    """Work to earn random currency"""
    if MintyBot.is_channel_enabled(ctx.channel.id):
        await MintyCurrency_lib.UserCurrency.user_work(ctx)


@client.command()
@commands.guild_only()
async def take(ctx):
    """Commit crime to earn high-risk currency"""
    if MintyBot.is_channel_enabled(ctx.channel.id):
        await MintyCurrency_lib.UserCurrency.user_crime(ctx)


@client.command()
@commands.guild_only()
async def gamble(ctx):
    """Gamble your currency"""
    if MintyBot.is_channel_enabled(ctx.channel.id):
        await MintyCurrency_lib.UserCurrency.user_gamble(ctx)


@client.command()
@commands.guild_only()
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

