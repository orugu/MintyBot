"""MintyBot v0.1.2 - Main Entry Point"""

import os
import sys
import asyncio
import atexit
import signal

import discord
from dotenv import load_dotenv


from config import minty_env
from src import MintyBot, channel_init, etcfunction, MintyCurrency, MintyMusic, MintyCurrency_shop, MintyGame
from mintyrank import rank, rankprocess

# Initialize environment
minty_env.minty_config()
os.system('clear' if os.name != 'nt' else 'cls')

client = MintyBot.client


def resolve_discord_token() -> str:
    """Resolve Discord token by environment mode.

    Priority:
    - test/dev/staging mode: DISCORD_TOKEN_TEST, then DISCORD_TOKEN
    - prod mode: DISCORD_TOKEN
    """
    bot_env = os.getenv("BOT_ENV", "prod").strip().lower()

    if bot_env in {"test", "dev", "staging"}:
        token = os.getenv("DISCORD_TOKEN_TEST") or os.getenv("DISCORD_TOKEN")
        source = "DISCORD_TOKEN_TEST" if os.getenv("DISCORD_TOKEN_TEST") else "DISCORD_TOKEN"
    else:
        token = os.getenv("DISCORD_TOKEN")
        source = "DISCORD_TOKEN"

    if token:
        token = token.strip().strip('"').strip("'")

    if not token:
        raise ValueError(
            "Discord 토큰이 설정되지 않았습니다. "
            "prod는 DISCORD_TOKEN, test/dev는 DISCORD_TOKEN_TEST 또는 DISCORD_TOKEN을 설정하세요."
        )

    print(f"[MintyBot] BOT_ENV={bot_env}, using {source}")
    return token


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
        
        # Load Gemini AI module (optional)
        try:
            if os.getenv("GEMINI_ENABLE", "false").lower() == "true":
                import MintyGemini  # noqa: F401  (registers !generation/!question commands)
                print("[MintyBot] Gemini 모듈 로드 완료")
            else:
                print("[MintyBot] GEMINI_ENABLE=false, Gemini 모듈 로드 건너뜀")
        except Exception as e:
            print(f"[MintyBot] Gemini 로드 실패 (선택적): {e}")
        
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
    try:
        MintyBot.close_db()
    except Exception as e:
        print(f"[MintyBot] 종료 중 Main DB 정리 실패: {e}")
    print("[MintyBot] 프로그램 종료")


def _register_shutdown_signals():
    """Trigger a graceful client.close() on SIGTERM/SIGINT (e.g. `docker stop`).

    Without this, Python's default SIGTERM handling skips atexit hooks, so
    on_exit()/engine.dispose() below would never run on container shutdown.
    """
    loop = asyncio.get_running_loop()
    for sig_name in ("SIGTERM", "SIGINT"):
        sig = getattr(signal, sig_name, None)
        if sig is None:
            continue
        try:
            loop.add_signal_handler(sig, lambda: asyncio.ensure_future(client.close()))
        except NotImplementedError:
            # add_signal_handler isn't available on some platforms (e.g. Windows).
            pass


async def main():
    """Main entry point"""
    try:
        atexit.register(on_exit)
        load_dotenv()

        discord_token = resolve_discord_token()

        _register_shutdown_signals()
        await client.start(discord_token)
    except Exception as e:
        print(f"[MintyBot] 실행 중 에러: {e}")
        raise
    finally:
        # Ensure SQLAlchemy async engine pool connections are released.
        try:
            from lib.sqlalchemy_lib.engine import engine
            await engine.dispose()
        except Exception as e:
            print(f"[MintyBot] 종료 중 Async DB 엔진 정리 실패: {e}")


if __name__ == "__main__":
    asyncio.run(main())







