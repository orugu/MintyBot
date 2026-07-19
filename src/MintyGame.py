"""MintyGame - 1v1 Poker Game for MintyBot"""

import discord
from discord.ext import commands
from discord import app_commands

from . import MintyBot
from .lib import MintyGame_lib

client = MintyBot.client


@client.tree.command(name="poker", description="1v1 포커 게임")
@app_commands.guild_only()
@app_commands.describe(
    action="게임 액션 (create/join/hand/check/call/bet/fold/status/cancel/help)",
    amount="베팅 금액 (bet/create 시 필수)"
)
async def poker(interaction: discord.Interaction, action: str, amount: int = None):
    """1v1 포커 게임
    Actions:
    - create <금액> : 게임 생성
    - join : 게임 참가
    - hand : 내 카드 확인
    - check : 체크
    - call : 콜
    - bet <금액> : 베팅
    - fold : 포기
    - status : 게임 상태
    - cancel : 게임 취소
    - help : 도움말
    """
    if not MintyBot.is_channel_enabled(interaction.channel.id):
        await interaction.response.send_message("[MintyGame] 이 채널에서는 게임을 할 수 없습니다.", ephemeral=True)
        return
    
    action = action.lower()
    
    if action == 'help':
        await MintyGame_lib.PokerGameSlash.show_help_slash(interaction)
        return
    
    if action == 'create':
        if amount is None:
            await interaction.response.send_message("[MintyGame] 사용법: /poker create <금액>", ephemeral=True)
            return
        try:
            await MintyGame_lib.PokerGameSlash.create_game_slash(interaction, amount)
        except ValueError:
            await interaction.response.send_message("[MintyGame] 올바른 금액을 입력하세요.", ephemeral=True)
    
    elif action == 'join':
        await MintyGame_lib.PokerGameSlash.join_game_slash(interaction)
    
    elif action == 'hand':
        await MintyGame_lib.PokerGameSlash.show_hand_slash(interaction)
    
    elif action == 'check':
        await MintyGame_lib.PokerGameSlash.player_check_slash(interaction)
    
    elif action == 'call':
        await MintyGame_lib.PokerGameSlash.player_call_slash(interaction)
    
    elif action == 'bet':
        if amount is None:
            await interaction.response.send_message("[MintyGame] 사용법: /poker bet <금액>", ephemeral=True)
            return
        try:
            await MintyGame_lib.PokerGameSlash.player_bet_slash(interaction, amount)
        except ValueError:
            await interaction.response.send_message("[MintyGame] 올바른 금액을 입력하세요.", ephemeral=True)
    
    elif action == 'fold':
        await MintyGame_lib.PokerGameSlash.player_fold_slash(interaction)
    
    elif action == 'status':
        await MintyGame_lib.PokerGameSlash.show_status_slash(interaction)
    
    elif action == 'cancel':
        await MintyGame_lib.PokerGameSlash.cancel_game_slash(interaction)
    
    else:
        await interaction.response.send_message("[MintyGame] 올바른 명령어가 아닙니다. /poker help로 도움말을 확인하세요.", ephemeral=True)


@client.tree.command(name="rps", description="가위바위보 게임 - 다른 사용자와 베팅")
@app_commands.guild_only()
@app_commands.describe(
    action="게임 액션 (challenge/rock/paper/scissors/help)",
    opponent="상대방 (@mention)",
    amount="베팅 금액"
)
async def rps(interaction: discord.Interaction, action: str, opponent: discord.User = None, amount: int = None):
    """가위바위보 게임
    Actions:
    - challenge @user <금액> : @user에게 도전
    - rock/paper/scissors : 선택
    - help : 도움말
    """
    if not MintyBot.is_channel_enabled(interaction.channel.id):
        await interaction.response.send_message("[MintyGame] 이 채널에서는 게임을 할 수 없습니다.", ephemeral=True)
        return
    
    action = action.lower()
    
    if action == 'help':
        await interaction.response.send_message("""[MintyGame] 🎮 가위바위보 도움말

**게임 시작:**
/rps challenge @user 1000 - @user를 1000Minty로 도전

**선택:**
/rps rock - 바위
/rps paper - 보
/rps scissors - 가위

**규칙:**
• 바위 < 보 < 가위 ... 
• 일반적인 가위바위보 규칙 적용
• 승자가 양쪽 베팅금을 모두 획득

예시:
/rps challenge @Player1 500
Player1: /rps rock
You: /rps paper
→ You 승리! 1000Minty 획득""", ephemeral=True)
        return
    
    if action == 'challenge':
        if opponent is None or amount is None:
            await interaction.response.send_message("[MintyGame] 사용법: /rps challenge @user <금액>", ephemeral=True)
            return
        
        try:
            await MintyGame_lib.RockPaperScissorsSlash.challenge_slash(interaction, opponent, amount)
        except ValueError:
            await interaction.response.send_message("[MintyGame] 올바른 금액을 입력하세요.", ephemeral=True)
    
    elif action in ['rock', 'paper', 'scissors']:
        await MintyGame_lib.RockPaperScissorsSlash.make_choice_slash(interaction, action)
    
    else:
        await interaction.response.send_message("[MintyGame] 올바른 명령어가 아닙니다. /rps help로 도움말을 확인하세요.", ephemeral=True)