"""MintyBot - Main bot module with core functionality"""

import os
import sys
import asyncio

import mariadb
import discord
from discord.ext import commands, tasks
from dotenv import load_dotenv
from gtts import gTTS

from src.MintyHelp import HelpCommands
from src import settings

load_dotenv()

client = commands.Bot(
    command_prefix=os.getenv("COMMAND_PREFIX", "!"),
    intents=discord.Intents.all(),
    help_command=HelpCommands()
)
voiceclient = discord.utils.get(client.voice_clients, guild=client.guilds)

_MintyBot_conn = None


def _connect_main_db():
    """Create a fresh main DB connection."""
    return mariadb.connect(
        host=os.getenv("MINTYBOT_DB_HOST", "localhost"),
        user=os.getenv("MINTYBOT_DB_USER", "username"),
        password=os.getenv("MINTYBOT_DB_PASSWORD", "password"),
        database=os.getenv("MINTYBOT_DB_DATABASE", "mintybot"),
        port=int(os.getenv("MINTYBOT_DB_PORT", 53305)),
        autocommit=False
    )


def get_db():
    """Get or create MariaDB connection
    
    Returns:
        mariadb.Connection: Database connection
    """
    global _MintyBot_conn

    if _MintyBot_conn is None:
        settings.logger.info("[MintyBot] Main DB Connection started")
        try:
            _MintyBot_conn = _connect_main_db()
            settings.logger.info("[MintyBot] Main DB Connection Completed")
        except mariadb.Error:
            settings.logger.exception("[MintyBot] DB Connection Error")
            raise
    else:
        # Reconnect transparently when DB closed idle/stale connections.
        try:
            _MintyBot_conn.ping()
        except mariadb.Error:
            settings.logger.warning("[MintyBot] Main DB ping failed, reconnecting")
            try:
                _MintyBot_conn = _connect_main_db()
            except mariadb.Error:
                settings.logger.exception("[MintyBot] Main DB Reconnection Error")
                raise

    return _MintyBot_conn


def close_db() -> None:
    """Close the main DB connection if open."""
    global _MintyBot_conn
    if _MintyBot_conn is None:
        return
    try:
        _MintyBot_conn.close()
    except mariadb.Error:
        settings.logger.exception("[MintyBot] DB Close Error")
    finally:
        _MintyBot_conn = None


def get_cursor():
    """Return a cursor object connected to the main database
    
    Returns:
        mariadb.Cursor: Cursor for database operations
    """
    return get_db().cursor()


def is_channel_enabled(channel_id: int) -> bool:
    """Check if channel is enabled for bot commands
    
    Args:
        channel_id: Discord channel ID
    
    Returns:
        bool: True if channel is enabled
    """
    cur = get_cursor()
    try:
        cur.execute(
            "SELECT EXISTS(SELECT 1 FROM serverinfo WHERE channel_id = ?)",
            (channel_id,)
        )
        return cur.fetchone()[0] == 1
    except Exception as e:
        print(f"[MintyBot] is_channel_enabled error: {e}")
        return False
    finally:
        cur.close()


def is_admin_permisson(ctx) -> bool:
    """Check if user has administrator permission
    
    Args:
        ctx: Discord context
    
    Returns:
        bool: True if user is admin
    """
    if not ctx.guild:
        return False
    return ctx.channel.permissions_for(ctx.author).administrator


def is_guild_owner(ctx) -> bool:
    """Check if user is the server owner
    
    Args:
        ctx: Discord context
    
    Returns:
        bool: True if user is guild owner
    """
    if not ctx.guild:
        return False
    return ctx.author.id == ctx.guild.owner_id



@client.command()
async def tts(ctx, *, text: str):
    """Text-to-speech in voice channel"""
    try:
        # Check if user is in voice channel
        if not ctx.author.voice or not ctx.author.voice.channel:
            await ctx.send("먼저 음성 채널에 들어가 주세요!")
            return
        
        voice_channel = ctx.author.voice.channel
        
        # Check for leave command
        if text.endswith("leave"):
            if ctx.voice_client:
                await ctx.voice_client.disconnect()
                await ctx.send("음성 채널에서 나갔습니다.")
            else:
                await ctx.send("음성 채널에 연결되어 있지 않습니다.")
            return
        
        # Determine language
        lang = "en" if text[0].encode("utf-8").isalpha() else "ko"
        
        # Generate TTS file
        tts = gTTS(text, lang=lang)
        tts_file = "tts/tts.mp3"
        os.makedirs("tts", exist_ok=True)
        tts.save(tts_file)
        
        # Connect to voice channel
        if not ctx.voice_client:
            vc = await voice_channel.connect()
        else:
            vc = ctx.voice_client
        
        # Play TTS
        if vc.is_playing():
            vc.stop()
        
        ffmpeg_exe = os.getenv('FFMPEG_PATH', '/usr/bin/ffmpeg')
        vc.play(
            discord.FFmpegPCMAudio(executable=ffmpeg_exe, source=tts_file),
            after=lambda e: print(f"[TTS] Done playing. Error: {e}" if e else "[TTS] Done playing")
        )
        
        # Wait for playback to finish
        while vc.is_playing():
            await asyncio.sleep(0.5)
        
        # Cleanup
        if os.path.exists(tts_file):
            os.remove(tts_file)
            
    except Exception as e:
        await ctx.send(f"TTS 실행 중 에러: {e}")
        print(f"[TTS] Error: {e}")
