"""Shared TTS playback helper for Gemini command responses (`-voice` flag)."""

import asyncio
import os

import discord
from gtts import gTTS

from src import settings

_TTS_FILE = os.path.join(os.getenv("TMPDIR", "/app/tmp"), "gemini_tts.mp3")


def _detect_lang(text: str) -> str:
    return "en" if text[:1].encode("utf-8").isalpha() else "ko"


async def speak(message, text: str) -> None:
    """Synthesize text with gTTS and play it in the author's current voice channel."""
    if not message.author.voice or not message.author.voice.channel:
        await message.channel.send("먼저 음성 채널에 들어가 주세요!")
        return

    voice_channel = message.author.voice.channel
    vc = message.guild.voice_client

    try:
        os.makedirs(os.path.dirname(_TTS_FILE), exist_ok=True)
        gTTS(text, lang=_detect_lang(text)).save(_TTS_FILE)

        if not vc or not vc.is_connected():
            vc = await voice_channel.connect()

        ffmpeg_exe = os.getenv("FFMPEG_PATH", "/usr/bin/ffmpeg")
        vc.play(discord.FFmpegPCMAudio(executable=ffmpeg_exe, source=_TTS_FILE))
        while vc.is_playing():
            await asyncio.sleep(1)
    except Exception as e:
        settings.logger.exception("[Gemini] TTS 재생 오류")
        await message.channel.send(f"오디오 재생 중 오류가 발생했습니다: {e}")
    finally:
        if os.path.exists(_TTS_FILE):
            os.remove(_TTS_FILE)
        if vc and vc.is_connected() and len(voice_channel.members) == 1:
            await vc.disconnect()
