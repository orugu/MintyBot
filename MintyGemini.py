"""MintyGemini - Gemini-based text generation and Q&A module (replaces archived MGPT2)"""

from Gemini import gemini_client, gemini_tts
from src import MintyBot, settings

_GENERATION_SYSTEM_PROMPT = (
    "주어진 글을 자연스럽게 이어서 창작해줘. 부가 설명 없이 이어지는 텍스트만 간결하게 답해."
)
_QUESTION_SYSTEM_PROMPT = "다음 질문에 대해 명확하고 간결하게 한국어로 답변해줘."


class MGemini:
    """MintyGemini main class for text generation and Q&A"""

    @staticmethod
    async def _run(message, text, system_prompt, error_label):
        if not settings.GEMINI_ENABLE:
            await message.channel.send("Gemini 기능이 비활성화되어 있습니다. 관리자에게 문의하세요.")
            return

        tts_flag = "-voice" in text
        if tts_flag:
            text = text.replace("-voice", "").strip()

        try:
            answer = await gemini_client.generate(text, system_prompt)
        except Exception as e:
            settings.logger.exception(f"[Gemini] {error_label} error")
            await message.channel.send(f"{error_label} 에러 발생: {e}")
            return

        await message.channel.send(answer)

        if tts_flag:
            await gemini_tts.speak(message, answer)

    @staticmethod
    async def MGemini_generation(message, text):
        """Generate text using Gemini"""
        await MGemini._run(message, text, _GENERATION_SYSTEM_PROMPT, "문장생성")

    @staticmethod
    async def MGemini_question(message, text):
        """Answer questions using Gemini"""
        await MGemini._run(message, text, _QUESTION_SYSTEM_PROMPT, "질의응답")


@MintyBot.client.command()
async def generation(ctx, *, text: str):
    """Generate text using Gemini"""
    await MGemini.MGemini_generation(ctx, text)


@MintyBot.client.command()
async def question(ctx, *, text: str):
    """Answer questions using Gemini"""
    await MGemini.MGemini_question(ctx, text)
