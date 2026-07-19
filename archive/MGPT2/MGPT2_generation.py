from transformers import GPT2LMHeadModel
from transformers import GPT2Tokenizer
import discord, asyncio
from src import settings
from transformers import pipeline
import os
from gtts import gTTS
import torch
import transformers

#for unload torchvision_available
transformers.utils.import_utils._torchvision_available = False

# Discord GPT2 status
class DiscordGPT2Bot:
    tokenizer_textgen = None
    model_textgen = None
    tts_file = "GPTtts/tts.mp3"  # TTS 파일 저장 경로

        
    def load_gen_model(type):
        """load distilGPT2 and Device
        This model was tested with GTX1060 3GB Graphic card"""
        global tokenizer, model, device
        tokenizer = GPT2Tokenizer.from_pretrained(type, cache_dir="/tmp/hf_cache")
        model = GPT2LMHeadModel.from_pretrained(type, cache_dir="/tmp/hf_cache")
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        model.to(device)
        print("GPT-2 문장생성 모델이 성공적으로 로드되었습니다.")

    async def gen_handle_message(message, text):
        """Process distilGPT2 and TTS"""
        global tokenizer,model,device
        if not tokenizer or not model:
            await message.channel.send("GPT-2가 초기화되지 않았습니다. 관리자에게 문의하세요.")
            return

        # TTS 플래그 설정
        tts_flag = "-voice" in text
        if tts_flag:
            text = text.replace("-voice", "").strip()

        # 텍스트 생성 (무거운 연산은 스레드로 오프로드)
        def _run_generation(prompt):
            pipe = pipeline("text-generation", model=model, tokenizer=tokenizer, device=0)
            return pipe(prompt, max_length=60, truncation=True)[0]["generated_text"]

        try:
            generated_text = await asyncio.to_thread(_run_generation, text)
        except Exception as e:
            settings.logger.exception("문장 생성 중 오류")
            await message.channel.send(f"문장 생성 중 오류가 발생했습니다: {e}")
            return

        await message.channel.send(generated_text)

        # TTS 처리
        if tts_flag:
            await DiscordGPT2Bot.handle_tts(message, generated_text)

    #tts code
    async def handle_tts(message, text):
        """TTS handler + discord player"""
        tts_text = message.content[6:].strip()
        print(f"Received TTS request: {tts_text}")
        if tts_text[0].encode("utf-8").isalpha():
            langstatus = "en"
        else:
            langstatus = "ko"
        print(langstatus)
        tts = gTTS(text, lang= langstatus)
        tts.save(DiscordGPT2Bot.tts_file)

        if not message.author.voice or not message.author.voice.channel:
            await message.channel.send("먼저 음성 채널에 들어가 주세요!")
            return

        voice_channel = message.author.voice.channel
        vc = message.guild.voice_client

        if not vc or not vc.is_connected():
            vc = await voice_channel.connect()

        try:
            ffmpeg_exe = os.getenv('FFMPEG_PATH', '/usr/bin/ffmpeg')
            vc.play(discord.FFmpegPCMAudio(executable=ffmpeg_exe, source=DiscordGPT2Bot.tts_file))
            while vc.is_playing():
                await asyncio.sleep(1)
        except Exception as e:
            await message.channel.send(f"오디오 재생 중 오류가 발생했습니다: {e}")
        finally:
            if os.path.exists(DiscordGPT2Bot.tts_file):
                os.remove(DiscordGPT2Bot.tts_file)

            if len(voice_channel.members) == 1:  # 봇만 남아있다면
                await vc.disconnect()
