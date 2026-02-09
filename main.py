"""MintyBot v0.1.0_rc3 - Main Entry Point"""

import os
import sys
import asyncio
import atexit

import discord
from dotenv import load_dotenv


from config import minty_env
from src import MintyBot, channel_init, etcfunction, MintyCurrency, MintyMusic, MintyCurrency_shop, MintyGame
from mintyrank import rank, rankprocess

# Initialize environment
minty_env.minty_config()
os.system('clear' if os.name != 'nt' else 'cls')

client = MintyBot.client


@client.event
async def on_ready():
    """Bot startup event handler"""
    try:
        print(f"봇이 로그인되었습니다: {client.user.name}")
        
        # Sync slash commands with Discord
        try:
            synced = await client.tree.sync()
            print(f"[MintyBot] {len(synced)}개의 슬래시 커맨드 동기화됨")
        except Exception as e:
            print(f"[MintyBot] 슬래시 커맨드 동기화 실패: {e}")
        
        # Database connections
        MintyBot.get_db()
        rank.get_db()
        await MintyCurrency.MCORM_Init()
        
        # Load MGPT2 models (optional)
        try:
            if os.getenv("MGPT2_Enable", "false").lower() == "true":
                from MGPT2 import MGPT2_function
                await MGPT2_function.initialize()
        except Exception as e:
            print(f"[MintyBot] MGPT2 로드 실패 (선택적): {e}")
        
        print("[MintyBot] 모든 초기화 완료")
    except Exception as e:
        print(f"[MintyBot] 초기화 중 에러 발생: {e}")
        raise


@client.event
async def on_message(message):
    """Message event handler"""
    if message.author == client.user:
        return
    
    try:
        # Channel validation
        if MintyBot.is_channel_enabled(message.channel.id):
            # Process rank and currency
            await rankprocess.rank_process(message)
            await MintyCurrency.Currency_process(message)
        
        # Process commands
        await client.process_commands(message)
    except Exception as e:
        print(f"[MintyBot] on_message 에러: {e}")




def on_exit():
    """Cleanup on program exit"""
    print("[MintyBot] 프로그램 종료")


async def main():
    """Main entry point"""
    try:
        atexit.register(on_exit)
        load_dotenv()
        
        discord_token = os.getenv('DISCORD_TOKEN')
        if not discord_token:
            raise ValueError("DISCORD_TOKEN이 설정되지 않았습니다.")
        
        await client.start(discord_token)
    except Exception as e:
        print(f"[MintyBot] 실행 중 에러: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())







