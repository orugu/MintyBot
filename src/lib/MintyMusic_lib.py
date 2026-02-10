import yt_dlp
import os
import discord
from src import MintyBot
from src import settings

# music mp3 defines
client = MintyBot.client

music_queue = []  # 재생 대기열을 관리할 리스트
title_list = []  # 제목 리스트

music_count = 1
repeat_Flag = 0


def sanitize_file_name(file_name: str) -> str:
    # Replace path separators and strip problematic characters
    sanitized = file_name.replace('/', '_').replace('\n', ' ').replace('\r', '')
    # collapse repeated spaces and limit length
    sanitized = ' '.join(sanitized.split())
    if len(sanitized) > 128:
        sanitized = sanitized[:128]
    return sanitized


def search_files(directory: str, filename: str) -> bool:
    # Return True if filename exists anywhere under directory
    for root, dirs, files in os.walk(directory):
        if filename in files:
            settings.logger.debug("파일 발견: %s", os.path.join(root, filename))
            return True
    return False


async def get_youtube_title(url: str) -> str:
    ydl_opts = {
        'quiet': True,
        'extract_flat': True,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        try:
            info_dict = ydl.extract_info(url, download=False)
            video_title = info_dict.get('title', 'No title')
            return video_title
        except Exception:
            settings.logger.exception('Failed to extract title for %s', url)
            return 'No title'


def nstart(voice_client: discord.VoiceClient):
    try:
        if not voice_client:
            return

        if voice_client.is_playing():
            return

        if music_queue:
            ffmpeg_exe = os.getenv('FFMPEG_PATH') or '/usr/bin/ffmpeg'
            source = os.path.join('music', music_queue[0])
            try:
                voice_client.play(discord.FFmpegPCMAudio(source=source, executable=ffmpeg_exe), after=lambda e: nstart(voice_client))
            except Exception:
                settings.logger.exception('Failed to play next track %s', source)
            finally:
                # remove the track we attempted to play
                try:
                    music_queue.pop(0)
                except Exception:
                    pass
        else:
            try:
                voice_client.stop()
            except Exception:
                pass
    except Exception:
        settings.logger.exception('Error in nstart')


async def on_voice_state_update(member, before, after):
    # Called when a member's voice state changes
    settings.logger.debug('voice state updated: %s', member)
    try:
        await member.send("노래가 끝났습니다!")
    except Exception:
        settings.logger.exception('Failed to send voice state DM')