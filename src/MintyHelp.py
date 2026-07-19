import discord
from discord.ext import commands


class HelpCommands(commands.HelpCommand):
    async def send_bot_help(self, mapping):
        help_message = """```**MintyBot Commands:**
        this help message is still fixing... so wait please!
[General Commands]
- `!help rank`: help about rank commands.
- `!help shop`: help about shop commands.
- `!help`: Display help for a specific command.
- `!help money`: help about balance commands.
- `!help mod`: help about moderation commands.
- `!help etc`: help about etc commands.

[slash commands]
- `/poker help`: help about poker commands.


For more information, visit our [documentation](https://example.com/docs).
```"""
        destination = self.get_destination()
        await destination.send(help_message)

    async def send_command_help(self, command):
        if command.name == "rank":
            help_message = """```**MintyBot Rank Commands:**
- `!rank`: 레벨 카드 이미지로 내 레벨/경험치 확인
- `!ranktop`: 서버 레벨 랭킹 TOP 10
- `!card color <아이템 이름>`: 상점에서 구매한 색상 프리셋으로 레벨 카드 색을 변경

For more information, visit our [documentation](https://example.com/docs/rank).
```"""

        elif command.name == "shop":
            help_message = """```**MintyBot Shop Commands:**
- `!register` : register for your account
- `!shop view`: View the shop items.
- `!shop buy <name>`: Buy an item (deducts balance, adds to your inventory).
- `!shop inventory`: View items you own in this server.

[For admin]
- `!shop initialize`: Initialize the shop.
- `!shop add [name] [price] [description]`: Add an item to the shop.
- `!shop remove [name]`: Remove an item from the shop.
- `!shop set [name or price or description] [value]`: Set the name, price, or description of an item.

For more information, visit our [documentation](https://example.com/docs).
```"""
        elif command.name == "money":
            help_message = """```**MintyBot Balance Command:**
- `!money`: Check your currency balance.
- `!transfer`: Transfer currency to other users.
- `!daily`: Claim your daily currency reward.
- `!give`: get money.
- `!take`: take money.
- `!leaderboard`: View the currency leaderboard.
- `!profile`: Check your user profile.

For more information, visit our [documentation](https://example.com/docs/balance).
```"""

        elif command.name == "mod":
            help_message = """```**MintyBot Moderation Commands:**
- `!kick @user [사유]`: 멤버 추방 (kick_members 권한 필요)
- `!ban @user [사유]`: 멤버 차단 (ban_members 권한 필요)
- `!timeout @user <분> [사유]`: 타임아웃 (moderate_members 권한 필요)
- `!warn @user [사유]`: 경고 부여 (누적 시 자동 제재 가능)
- `!warnings @user`: 경고 내역 조회
- `!clear <개수>`: 메시지 일괄 삭제 (manage_messages 권한 필요)

[서버 설정 - manage_guild 권한 필요]
- `!settings`: 현재 서버 설정 확인
- `!settings welcome on #채널 환영 메시지`: 웰컴 메시지 설정
- `!settings modlog #채널`: 모더레이션 로그 채널 설정
- `!settings automod profanity|spam|image on|off`: 자동모드 필터
- `!settings warnaction on 3 timeout 10`: 경고 N회 누적 시 자동 제재

For more information, visit our [documentation](https://example.com/docs/mod).
```"""

        elif command.name == "etc":
            help_message = """```**MintyBot Etc Commands:**
- `!ping`: Check the bot's responsiveness.
- `!info`: Get information about the bot.
- `!help`: Display this help message.
- `!hello`: Greet the bot.

For more information, visit our [documentation](https://example.com/docs/etc).  ```
```"""





        else:
            help_message = "```Command not found. Use `!help` to see the list of available commands.```"

        destination = self.get_destination()
        await destination.send(help_message)
        