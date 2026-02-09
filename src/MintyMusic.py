"""MintyMusic - Music playback functionality for MintyBot"""

import os

import discord
import yt_dlp

from src import MintyBot
from src.lib import MintyMusic_lib

client = MintyBot.client
voiceclient = MintyBot.voiceclient

MUSIC_DIR = "./music/"
music_count = MintyMusic_lib.music_count
music_queue = MintyMusic_lib.music_queue


@client.command()
async def join(ctx):
    """Join the voice channel"""
    if ctx.author.voice and ctx.author.voice.channel:
        channel = ctx.author.voice.channel
        try:
            await channel.connect()
            await ctx.send(f"{channel.name} 채널에 접속했습니다.")
        except Exception as e:
            await ctx.send(f"음성 채널 접속 중 에러: {e}")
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
    except Exception as e:
        await ctx.send(f"음성 채널 퇴장 중 에러: {e}")


@client.command()
async def play(ctx, url):

    title = MintyMusic_lib.sanitize_file_name(await MintyMusic_lib.get_youtube_title(url))
    print(f"sanitized name : {title}")
    title.replace(" / ",".")
    title.replace("#",".")
    print(f"replaced name : {title}")

    if title == "No title":
        await ctx.send("URL is not Correct")
        return  #exit if function can't get title

    if MintyMusic_lib.search_files('music/',title+".mp3") ==True:
        print("[ Minty Music ] Music File Already Exists")
        music_queue.append("{title}.mp3")

    else:
        music_filename = f"music/{music_count}.{title}"
        print(f"[ Minty Music ] New download : {title}")

        ydl_opts = { # YouTube video download option
            'format': 'bestaudio/best',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
            'outtmpl': f"music/{title}",
            'ffmpeg_location': '/usr/bin/ffmpeg',
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])  #Download Music from URL
            music_queue.append(f"{title}.mp3")  #Add Stack
            await ctx.send(f"Music added to Queue�: {url}")

    print(music_queue)

    #Connect to voice channel and play
    if ctx.author.voice and ctx.author.voice.channel:
        channel = ctx.author.voice.channel
        if not ctx.voice_client:  #If bot disconnected to voice channel
            voice = await channel.connect()
        else:
            voice = ctx.voice_client

        if not voice.is_playing():  #If there's no Music Playing
            try:
                source_1=fr"music/{music_queue[0]}"
                if(music_queue[0]!=""):
                    try:
                        voice.play(discord.FFmpegPCMAudio(executable='/usr/bin/ffmpeg', source=source_1),after=lambda e:MintyMusic_lib.nstart(voice) )
                    except Exception as e:
                        await ctx.send(f"error code: {e}")
                print(f"{source_1} \n {music_queue[0]}")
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
                        voice.play(discord.FFmpegPCMAudio(executable='/usr/bin/ffmpeg', source=source_path))
                        await ctx.send(f"재생 중: {music_queue[0]}")
                    else:
                        await ctx.send(f"파일을 찾을 수 없습니다: {source_path}")
                else:
                    await ctx.send("대기열이 비었습니다.")
            else:
                await ctx.send("대기열이 비었습니다.")
        else:
            await ctx.send("재생 중인 음악이 없습니다.")
    except Exception as e:
        await ctx.send(f"스킵 중 에러: {e}")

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
    except Exception as e:
        await ctx.send(f"일시정지 중 에러: {e}")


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
    except Exception as e:
        await ctx.send(f"재생 재개 중 에러: {e}")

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
    except Exception as e:
        await ctx.send(f"중지 중 에러: {e}")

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
    except Exception as e:
        await ctx.send(f"제거 중 에러: {e}")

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
            voice.play(discord.FFmpegPCMAudio(executable='/usr/bin/ffmpeg', source=source_path))
            await ctx.send(f"재생 시작: {music_queue[0]}")
        else:
            await ctx.send(f"파일을 찾을 수 없습니다: {source_path}")
    except Exception as e:
        await ctx.send(f"재생 시작 중 에러: {e}")


@client.command()
async def queue(ctx):
    """Display the current music queue"""
    try:
        if not music_queue:
            await ctx.send("현재 재생 대기열이 비어 있습니다.")
        else:
            queue_list = "\n".join([f"{idx + 1}. {song}" for idx, song in enumerate(music_queue)])
            await ctx.send(f"```현재 재생 대기열:\n{queue_list}```")
    except Exception as e:
        await ctx.send(f"대기열 표시 중 에러: {e}")


@client.command()
async def image_load(ctx):
    """Load and send an image"""
    try:
        image_path = 'image/image.png'
        if os.path.exists(image_path):
            await ctx.send(file=discord.File(image_path))
        else:
            await ctx.send(f"이미지 파일을 찾을 수 없습니다: {image_path}")
    except Exception as e:
        await ctx.send(f"이미지 로드 중 에러: {e}")
