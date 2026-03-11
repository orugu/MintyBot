"""MintyMusic - Music playback functionality for MintyBot"""

import os
import shutil
import traceback
from pytube import YouTube
import moviepy.editor as mp

import discord
import yt_dlp

from src import MintyBot
from src.lib import MintyMusic_lib
from src import settings

client = MintyBot.client
music_queue = MintyMusic_lib.music_queue

# constants
MUSIC_DIR = 'music'
# ffmpeg executable: prefer env, then system path, then fallback
ffmpeg_exe = os.getenv('FFMPEG_PATH') or shutil.which('ffmpeg') or '/usr/bin/ffmpeg'


@client.command()
async def join(ctx):
    """Join the voice channel"""
    if ctx.author.voice and ctx.author.voice.channel:
        channel = ctx.author.voice.channel
        try:
            await channel.connect()
            await ctx.send(f"{channel.name} 채널에 접속했습니다.")
        except Exception:
            settings.logger.exception("Voice connect failed in join()")
            await ctx.send("음성 채널 접속 중 에러가 발생했습니다. 로그를 확인하세요.")
    else:
        await ctx.send("먼저 음성 채널에 입장해주세요.")


@client.command()
async def leave(ctx):
    """Leave the voice channel"""
    try:
        if ctx.voice_client:
            await ctx.voice_client.disconnect()
            await ctx.send("음성 채널에서 나갔습니다.")
        else:
            await ctx.send("음성 채널에 연결되어 있지 않습니다.")
    except Exception:
        settings.logger.exception("Error in leave()")
        await ctx.send("음성 채널 퇴장 중 오류가 발생했습니다. 로그를 확인하세요.")


@client.command()
async def play(ctx, url):

    title = MintyMusic_lib.sanitize_file_name(await MintyMusic_lib.get_youtube_title(url))
    settings.logger.debug("sanitized name : %s", title)
    title = title.replace(" / ", ".")
    title = title.replace("#", ".")
    settings.logger.debug("replaced name : %s", title)

    if title == "No title":
        await ctx.send("URL is not Correct")
        return  # exit if function can't get title

    if MintyMusic_lib.search_files(MUSIC_DIR, title + ".mp3"):
        settings.logger.info("Music file already exists: %s.mp3", title)
        music_queue.append(f"{title}.mp3")

    else:
        # music_count: number of mp3 files in music/ + 1
        music_count = len([f for f in os.listdir('music') if f.endswith('.mp3')]) + 1
        music_filename = f"music/{music_count}.{title}.mp3"
        print(f"[ Minty Music ] New download : {title}")

        # pytube와 moviepy로 유튜브 오디오 다운로드 및 mp3 변환

        try:
            yt = YouTube(url)
            audio_stream = yt.streams.filter(only_audio=True).first()
            downloaded_file = audio_stream.download(output_path=MUSIC_DIR, filename=f"{music_count}.{title}.mp4")
            base, ext = os.path.splitext(downloaded_file)
            new_file = base + '.mp3'
            clip = mp.AudioFileClip(downloaded_file)
            clip.write_audiofile(new_file)
            clip.close()
            os.remove(downloaded_file)
            settings.logger.info("Conversion complete: %s", new_file)
            music_queue.append(os.path.basename(new_file))
        except Exception as e:
            settings.logger.exception("YouTube download/convert failed for %s", url)
            # Fallback to yt_dlp when pytube fails (e.g., 400 Bad Request from YouTube internals)
            try:
                settings.logger.info("Falling back to yt_dlp for %s", url)
                ffmpeg_dir = os.path.dirname(ffmpeg_exe) if ffmpeg_exe else None
                ydl_opts = {
                    'format': 'bestaudio/best',
                    'outtmpl': f'{MUSIC_DIR}/{music_count}.{title}.%(ext)s',
                    'quiet': True,
                    'no_warnings': True,
                    'postprocessors': [{
                        'key': 'FFmpegExtractAudio',
                        'preferredcodec': 'mp3',
                        'preferredquality': '192',
                    }],
                }
                if ffmpeg_dir:
                    ydl_opts['ffmpeg_location'] = ffmpeg_dir

                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([url])

                produced_mp3 = f"{MUSIC_DIR}/{music_count}.{title}.mp3"
                if os.path.exists(produced_mp3):
                    settings.logger.info("yt_dlp produced mp3: %s", produced_mp3)
                    music_queue.append(os.path.basename(produced_mp3))
                else:
                    settings.logger.error("yt_dlp did not produce expected mp3: %s", produced_mp3)
                    await ctx.send("다운로드에 실패했습니다(yt-dlp도 실패). 로그를 확인하세요.")
                    return
            except Exception:
                settings.logger.exception("yt_dlp fallback also failed for %s", url)
                await ctx.send("유튜브 다운로드/변환 중 오류가 발생했습니다. 로그를 확인하세요.")
                return

    settings.logger.debug("music_queue: %s", music_queue)

    # Connect to voice channel and play
    if ctx.author.voice and ctx.author.voice.channel:
        channel = ctx.author.voice.channel
        if not ctx.voice_client:  # If bot disconnected to voice channel
            try:
                voice = await channel.connect()
            except Exception:
                settings.logger.exception("Voice connect failed")
                await ctx.send("음성 채널 접속에 실패했습니다. 권한과 오류 로그를 확인하세요.")
                return
        else:
            voice = ctx.voice_client

        if not voice.is_playing():  #If there's no Music Playing
                try:
                    source_1 = fr"{MUSIC_DIR}/{music_queue[0]}"
                    if music_queue[0]:
                        try:
                            voice.play(discord.FFmpegPCMAudio(source=source_1, executable=ffmpeg_exe), after=lambda e: MintyMusic_lib.nstart(voice))
                        except Exception:
                            settings.logger.exception("Failed to start playback for %s", source_1)
                            await ctx.send("재생 시작 중 오류가 발생했습니다. 로그를 확인하세요.")
                    settings.logger.debug("playing source: %s (%s)", source_1, music_queue[0])
                    music_count += 1
                    await ctx.send(f"Now Playing : {music_queue[0]}")

                except Exception as e:
                    await ctx.send(f"Error occured while Playing: {e}")
        else:
            await ctx.send(f"Music added to Queue : {url}")
    else:
        await ctx.send("Join to Voice Channel first!")

@client.command()
async def skip(ctx):
    """Skip the current song"""
    try:
        voice = discord.utils.get(client.voice_clients, guild=ctx.guild)
        if voice and voice.is_playing():
            voice.stop()
            
            if music_queue:
                skipped_song = music_queue.pop(0)
                if music_queue:
                    source_path = os.path.join(MUSIC_DIR, music_queue[0])
                    if os.path.exists(source_path):
                        voice.play(discord.FFmpegPCMAudio(executable=ffmpeg_exe, source=source_path))
                        await ctx.send(f"재생 중: {music_queue[0]}")
                    else:
                        await ctx.send(f"파일을 찾을 수 없습니다: {source_path}")
                else:
                    await ctx.send("대기열이 비었습니다.")
            else:
                await ctx.send("대기열이 비었습니다.")
        else:
            await ctx.send("재생 중인 음악이 없습니다.")
    except Exception:
        settings.logger.exception("Error during skip")
        await ctx.send("스킵 중 오류가 발생했습니다. 로그를 확인하세요.")

@client.command()
async def pause(ctx):
    """Pause the current song"""
    try:
        voice = discord.utils.get(client.voice_clients, guild=ctx.guild)
        if voice and voice.is_playing():
            voice.pause()
            await ctx.send("재생을 일시정지했습니다.")
        else:
            await ctx.send("재생 중인 음악이 없습니다.")
    except Exception:
        settings.logger.exception("Error during pause")
        await ctx.send("일시정지 중 오류가 발생했습니다. 로그를 확인하세요.")


@client.command()
async def resume(ctx):
    """Resume the paused song"""
    try:
        voice = discord.utils.get(client.voice_clients, guild=ctx.guild)
        if voice and voice.is_paused():
            voice.resume()
            await ctx.send("재생을 다시 시작했습니다.")
        else:
            await ctx.send("일시정지된 음악이 없습니다.")
    except Exception:
        settings.logger.exception("Error during resume")
        await ctx.send("재생 재개 중 오류가 발생했습니다. 로그를 확인하세요.")

@client.command()
async def stop(ctx):
    """Stop playing and clear the queue"""
    try:
        voice = discord.utils.get(client.voice_clients, guild=ctx.guild)
        if voice:
            global music_queue
            music_queue = []
            voice.stop()
            await voice.disconnect()
            await ctx.send("재생을 중지하고 대기열을 초기화했습니다.")
        else:
            await ctx.send("음성 채널에 연결되어 있지 않습니다.")
    except Exception:
        settings.logger.exception("Error during stop")
        await ctx.send("중지 중 오류가 발생했습니다. 로그를 확인하세요.")

@client.command()
async def remove(ctx, num: int):
    """Remove a song from the queue"""
    try:
        if not music_queue:
            await ctx.send("대기열에 음악이 없습니다.")
            return
        
        if 0 < num <= len(music_queue):
            removed_song = music_queue.pop(num - 1)
            await ctx.send(f"제거됨: {removed_song}")
        else:
            await ctx.send(f"유효하지 않은 번호입니다. (1-{len(music_queue)})")
    except ValueError:
        await ctx.send("숫자를 입력해주세요.")
    except Exception:
        settings.logger.exception("Error during remove")
        await ctx.send("제거 중 오류가 발생했습니다. 로그를 확인하세요.")

@client.command()
async def fstart(ctx):
    """Force start playing from queue"""
    try:
        voice = discord.utils.get(client.voice_clients, guild=ctx.guild)
        if not voice:
            await ctx.send("음성 채널에 연결되어 있지 않습니다.")
            return
        
        if voice.is_playing():
            await ctx.send("이미 음악이 재생 중입니다.")
            return
        
        if not music_queue:
            await ctx.send("대기열이 비어 있습니다.")
            return
        
        source_path = os.path.join(MUSIC_DIR, music_queue[0])
        if os.path.exists(source_path):
            ffmpeg_exe = os.getenv('FFMPEG_PATH', '/usr/bin/ffmpeg')
            voice.play(discord.FFmpegPCMAudio(executable=ffmpeg_exe, source=source_path))
            await ctx.send(f"재생 시작: {music_queue[0]}")
        else:
            await ctx.send(f"파일을 찾을 수 없습니다: {source_path}")
    except Exception:
        settings.logger.exception("Error during fstart")
        await ctx.send("재생 시작 중 오류가 발생했습니다. 로그를 확인하세요.")


@client.command()
async def queue(ctx):
    """Display the current music queue"""
    try:
        if not music_queue:
            await ctx.send("현재 재생 대기열이 비어 있습니다.")
        else:
            queue_list = "\n".join([f"{idx + 1}. {song}" for idx, song in enumerate(music_queue)])
            await ctx.send(f"```현재 재생 대기열:\n{queue_list}```")
    except Exception:
        settings.logger.exception("Error showing queue")
        await ctx.send("대기열 표시 중 오류가 발생했습니다. 로그를 확인하세요.")


@client.command()
async def image_load(ctx):
    """Load and send an image"""
    try:
        image_path = 'image/image.png'
        if os.path.exists(image_path):
            await ctx.send(file=discord.File(image_path))
        else:
            await ctx.send(f"이미지 파일을 찾을 수 없습니다: {image_path}")
    except Exception:
        settings.logger.exception("Error during image_load")
        await ctx.send("이미지 로드 중 오류가 발생했습니다.")
