"""MintyGPT2 - GPT-2 based text generation and Q&A module"""

import MGPT2.MGPT2_generation as gen
import MGPT2.MGPT2_question as quest
from src import MintyBot


class MGPT2:
    """MintyGPT2 main class for text generation and Q&A"""
    
    @staticmethod
    async def load_full_model():
        """Load all MGPT2 models"""
        try:
            gen.DiscordGPT2Bot.load_gen_model("distilgpt2")
            quest.load_quest_model()
        except Exception as e:
            print(f"[MGPT2] 모델 로드 중 에러: {e}")
            raise

    @staticmethod
    async def MGPT_generation(message, text):
        """Generate text using GPT-2 model"""
        try:
            await gen.DiscordGPT2Bot.gen_handle_message(message, text)
        except Exception as e:
            await message.channel.send(f'문장생성 에러 발생: {str(e)}')
            print(f"[MGPT2] Generation error: {e}")
            
    @staticmethod
    async def MGPT_question(message, text):
        """Answer questions using GPT-2 model"""
        try:
            await quest.quest_handle_message(message, text)
        except Exception as e:
            await message.channel.send(f'질의응답 에러 발생: {str(e)}')
            print(f"[MGPT2] Question error: {e}")


@MintyBot.client.command()
async def generation(ctx, *, text: str):
    """Generate text using MGPT2"""
    await MGPT2.MGPT_generation(ctx, text)


@MintyBot.client.command()
async def question(ctx, *, text: str):
    """Answer questions using MGPT2"""
    await MGPT2.MGPT_question(ctx, text)