from sqlalchemy import func, select
import random
from datetime import date, datetime, timedelta

#MintyBot library
from src import MintyBot
from lib.sqlalchemy_lib.model import ServerInfo, Base
from lib.sqlalchemy_lib import crud, engine,model
from lib.sqlalchemy_lib.engine import AsyncSessionLocal



client = MintyBot.client



class UserCurrency:

    @staticmethod
    def _normalize_to_date(value):
        """Normalize DB date/datetime/string values into date for stable comparisons."""
        if value is None:
            return None
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, date):
            return value
        if isinstance(value, str):
            # Accept values like YYYY-MM-DD or YYYY-MM-DD HH:MM:SS
            try:
                return datetime.fromisoformat(value.replace(" ", "T")).date()
            except Exception:
                return None
        return None

    def __init__(self, user_id, balance=0, daily_streak=0, last_daily=None):
        self.id = user_id
        self.balance = balance
        self.daily_streak = daily_streak
        self.last_daily = last_daily
    
    def __repr__(self) -> str:
        """유저 화폐 정보 출력
        args: None
        returns: str
        """
        return f"<UserCurrency {self.id} | Balance:{self.balance} DailyStreak:{self.daily_streak}>"
    
    @staticmethod
    async def register(ctx):
        """회원가입 요청"""
        print(f"[MintyCurrency] Registration Started : {ctx.author.id}")

        async with AsyncSessionLocal() as db:
            print(f"[MintyCurrency] Registration DB Session Opened : {ctx.author.id}")
            try:
                stmt = select(ServerInfo).where(
                    ServerInfo.guild_id == ctx.guild.id, ServerInfo.user_id == ctx.author.id
                )
                result = await db.execute(stmt)
                user = result.scalars().first()
                print(f"[MintyCurrency] Registration User Query Executed : {ctx.author.id}")
            except Exception as e:
                print(f"[MintyCurrency] Registration User Query Failed : {ctx.author.id}, Error: {e}")
                await ctx.send("[MintyCurrency] 회원가입 중 오류가 발생했습니다. 관리자에게 문의해주세요.")
                return
            try:
                if user is None:
                    new_user = ServerInfo(
                        guild_id=ctx.guild.id,
                        user_id=ctx.author.id,
                        user_name=ctx.author.name,
                        user_balance=1000
                    )

                    print(f"[MintyCurrency] New user creating : {ctx.author.id}, {ctx.author.name}")
                    db.add(new_user)
                    await db.commit()
                    print(f"[MintyCurrency] New user registered: {ctx.author.id}, {ctx.author.name}")
                    await ctx.send("[MintyCurrency] 회원가입 완료")
                    return True
                else:
                    print(f"[MintyCurrency] User already registered: {ctx.author.id}, {ctx.author.name}")
                    await ctx.send("[MintyCurrency] 이미 등록된 사용자입니다")
                    return False
            except Exception as e:
                print(f"[MintyCurrency] Registration Failed : {ctx.author.id}, Error: {e}")
                await ctx.send("[MintyCurrency] 회원가입 중 오류가 발생했습니다. 관리자에게 문의해주세요.")
                return False    
        print(f"[MintyCurrency] Registration DB Session Closed : {ctx.author.id}")

    
    @staticmethod
    async def daily_check(ctx):
        """출석체크: 1. 출석여부 확인 후 출석체크 & 보너스 지급
        args: ctx(discord.Context)
        returns: None
        """
        print(f"[MintyCurrency] Daily Check : {ctx.author.id}")
        async with AsyncSessionLocal() as db:
            print(f"[MintyCurrency] Daily Check DB Session Opened : {ctx.author.id}")
            try:
                # with_for_update(): row-lock this user's record so a second
                # concurrent !daily (double click, duplicate message event) blocks
                # until this transaction commits, instead of both reading the
                # same last_login and double-awarding the bonus.
                stmt = select(ServerInfo).where(
                    ServerInfo.guild_id == ctx.guild.id, ServerInfo.user_id == ctx.author.id
                ).with_for_update()
                result = await db.execute(stmt)
                user = result.scalars().first()
                
            except Exception as e:
                print(f"[MintyCurrency] Daily Check User Query Failed : {ctx.author.id}, Error: {e}")
                await ctx.send("[MintyCurrency] 출석체크 중 오류가 발생했습니다. 관리자에게 문의해주세요.")
                return
            
            if user is None:
                print(f"[MintyCurrency] User not registered: {ctx.author.id}, {ctx.author.name}")
                await ctx.send("[MintyCurrency] 회원가입이 필요합니다. !register 명령어를 사용해주세요.")
                return

            # 출석체크 로직 구현 (예: 마지막 출석일과 비교 등)
            else:
                print(f"[MintyCurrency] User found for Daily Check: {ctx.author.id}, {ctx.author.name}")
                today = date.today()
                last_login_date = UserCurrency._normalize_to_date(user.last_login)
                print(f"[MintyCurrency] Last login date: {last_login_date}, Today: {today}")

                # Prevent duplicate daily reward in the same calendar day.
                if last_login_date == today:
                    await ctx.send("이미 오늘 출석체크를 하셨습니다.")
                    return

                if last_login_date != today:
                    try:
                        # 타입 안전성 보장
                        current_balance = int(user.user_balance) if user.user_balance else 0
                        current_streak = int(user.user_daily_streak) if user.user_daily_streak else 0

                        # Reset streak when day gap is more than 1 day.
                        if last_login_date is not None and (today - last_login_date).days > 1:
                            current_streak = 0
                        
                        user.last_login = today
                        user.user_daily_streak = current_streak + 1
                        bonus = 1000 * user.user_daily_streak
                        user.user_balance = current_balance + bonus
                        
                        print(f"""[MintyCurrency] User has been daily checked :
                            user id: {user.user_id}
                            last login: {user.last_login}
                            daily streak: {user.user_daily_streak}
                            bonus: {bonus}""")
                        await db.commit()
                        await ctx.send(f"출석체크 완료! 현재 출석일수: {user.user_daily_streak}일, 보너스: {bonus}Minty")
                    except Exception as e:
                        await db.rollback()
                        print(f"[MintyCurrency] Daily Check Update Failed : {ctx.author.id}, Error: {e}")
                        await ctx.send("[MintyCurrency] 출석체크 중 오류가 발생했습니다. 관리자에게 문의해주세요.")
                        return

            

    @staticmethod
    async def user_balance_check(ctx):
        """유저 잔액 확인
        args: ctx(discord.Context)
        returns: balance(int)
        """
        print(f"[MintyCurrency] Money Check : {ctx.author.id}")
        async with AsyncSessionLocal() as db:
            print(f"[MintyCurrency] Money Check DB Session Opened : {ctx.author.id}")
            try:
                stmt = select(ServerInfo).where(
                    ServerInfo.guild_id == ctx.guild.id, ServerInfo.user_id == ctx.author.id
                )
                result = await db.execute(stmt)
                user = result.scalars().first()

            except Exception as e:
                print(f"[MintyCurrency] Daily Check User Query Failed : {ctx.author.id}, Error: {e}")
                await ctx.send("[MintyCurrency] 오류가 발생했습니다. 관리자에게 문의해주세요.")
                return

            if user is None:
                print(f"[MintyCurrency] User not registered: {ctx.author.id}, {ctx.author.name}")
                await ctx.send("[MintyCurrency] 회원가입이 필요합니다. !register 명령어를 사용해주세요.")
                return

            # 돈 체크 로직 구현 (예: 마지막 출석일과 비교 등)
            else:
                print(f"[MintyCurrency] User found for Money Check: {ctx.author.id}, {ctx.author.name}")

                money = select(ServerInfo.user_balance).where(
                    ServerInfo.guild_id == ctx.guild.id, ServerInfo.user_id == ctx.author.id
                )
                result = await db.execute(money)
                user_balance = result.scalars().first()
                print(f"[MintyCurrency] User balance: {user_balance}")

                if user_balance is not None:
                    await ctx.send(f"현재 잔액: {user_balance}")
                    print(f"""[MintyCurrency] User has been money checked :
                    user id: {user.user_id}
                    balance: {user.user_balance}""")
                else:
                    await ctx.send("잔액을 불러오는 중 오류가 발생했습니다.")
                    return


    @staticmethod
    async def user_work(ctx):
        """유저 일하기: 1. 일하기 명령어 실행 시 일정 금액 지급
        2. 일정 시간 간격으로만 실행 가능 #todo
        args: ctx(discord.Context)
        returns: earned_amount(int)
        """
        async with AsyncSessionLocal() as db:
            print(f"[MintyCurrency] Money Check DB Session Opened : {ctx.author.id}")
            try:
                stmt = select(ServerInfo).where(
                    ServerInfo.guild_id == ctx.guild.id, ServerInfo.user_id == ctx.author.id
                )
                result = await db.execute(stmt)
                user = result.scalars().first()

            except Exception as e:
                print(f"[MintyCurrency] Daily Check User Query Failed : {ctx.author.id}, Error: {e}")
                await ctx.send("[MintyCurrency] 오류가 발생했습니다. 관리자에게 문의해주세요.")
                return

            if user is None:
                print(f"[MintyCurrency] User not registered: {ctx.author.id}, {ctx.author.name}")
                await ctx.send("[MintyCurrency] 회원가입이 필요합니다. !register 명령어를 사용해주세요.")
                return
            # 일하기 로직 구현
            else:
                print(f"[MintyCurrency] User found for Work: {ctx.author.id}, {ctx.author.name}")
                try:
                    stmt = select(ServerInfo).where(
                        ServerInfo.guild_id == ctx.guild.id, ServerInfo.user_id == ctx.author.id
                    )
                    result = await db.execute(stmt)
                    user = result.scalars().first()
                    
                    current_balance = int(user.user_balance) if user.user_balance else 0
                    
                    if user.last_work is not None:
                        elapsed = datetime.now() - user.last_work
                        if elapsed < timedelta(minutes=5):  # 5분이 지나지 않았으면
                            await ctx.send("[MintyCurrency] 이미 돈을 받은 적이 있습니다. 5분 후에 다시 시도해주세요.")
                            return
                        else:
                            earned_amount = random.randint(100, 500)
                            user.user_balance = current_balance + earned_amount
                            user.last_work = datetime.now()
                            await db.commit()
                            await ctx.send(f"[MintyCurrency] {ctx.author.name}님이 {earned_amount}Minty를 받았습니다.")
                    else:
                        earned_amount = random.randint(1000, 5000)
                        user.user_balance = current_balance + earned_amount
                        user.last_work = datetime.now()
                        await db.commit()
                        await ctx.send(f"[MintyCurrency] {ctx.author.name}님이 처음으로 {earned_amount}Minty를 받았습니다!")

                except Exception as e:
                    await db.rollback()
                    print(f"[MintyCurrency] User Work Failed : {ctx.author.id}, Error: {e}")
                    await ctx.send("[MintyCurrency] 돈 받기 중 오류가 발생했습니다. 관리자에게 문의해주세요.")
                    return

    @staticmethod
    async def user_crime(ctx):
        """유저 범죄하기: 1. 범죄 명령어 실행 시 성공 시 일정 금액 지급, 실패 시 벌금 차감
        args: ctx(discord.Context)
        returns: result(str), amount(int)
        """
        async with AsyncSessionLocal() as db:
            print(f"[MintyCurrency] Crime check DB Session Opened : {ctx.author.id}")
            try:
                stmt = select(ServerInfo).where(
                    ServerInfo.guild_id == ctx.guild.id, ServerInfo.user_id == ctx.author.id
                )
                result = await db.execute(stmt)
                user = result.scalars().first()

            except Exception as e:
                print(f"[MintyCurrency] Crime Check User Query Failed : {ctx.author.id}, Error: {e}")
                await ctx.send("[MintyCurrency] 오류가 발생했습니다. 관리자에게 문의해주세요.")
                return

            if user is None:
                print(f"[MintyCurrency] User not registered: {ctx.author.id}, {ctx.author.name}")
                await ctx.send("[MintyCurrency] 회원가입이 필요합니다. !register 명령어를 사용해주세요.")
                return
            # 범죄하기 로직 구현
            else:
                print(f"[MintyCurrency] User found for Crime: {ctx.author.id}, {ctx.author.name}")
                try:
                    stmt = select(ServerInfo).where(
                        ServerInfo.guild_id == ctx.guild.id, ServerInfo.user_id == ctx.author.id
                    )
                    result = await db.execute(stmt)
                    user = result.scalars().first()
                    
                    current_balance = int(user.user_balance) if user.user_balance else 0
                    
                    if user.last_crime is not None:
                        elapsed = datetime.now() - user.last_crime
                        if elapsed < timedelta(minutes=5):  # 5분이 지나지 않았으면
                            await ctx.send("[MintyCurrency] 이미 강탈한 적이 있습니다. 5분 후에 다시 시도해주세요.")
                            return
                        else:
                            win_chance = random.random()
                            if win_chance < 0.3:  # 30% 확률로 실패
                                fine_amount = random.randint(100, 300)
                                user.user_balance = max(0, current_balance - fine_amount)
                                user.last_crime = datetime.now()
                                await db.commit()
                                await ctx.send(f"[MintyCurrency] {ctx.author.name}님이 강탈에 실패하여 {fine_amount}Minty의 벌금을 냈습니다.")
                                return
                            else:
                                earned_amount = random.randint(100, 500)
                                user.user_balance = current_balance + earned_amount
                                user.last_crime = datetime.now()
                                await db.commit()
                                await ctx.send(f"[MintyCurrency] {ctx.author.name}님이 강탈해 {earned_amount}Minty를 벌었습니다.")
                    else:
                        earned_amount = random.randint(1000, 5000)
                        user.user_balance = current_balance + earned_amount
                        user.last_crime = datetime.now()
                        await db.commit()
                        await ctx.send(f"[MintyCurrency] {ctx.author.name}님이 처음으로 강탈해 {earned_amount}Minty를 벌었습니다!")

                except Exception as e:
                    await db.rollback()
                    print(f"[MintyCurrency] User Crime Failed : {ctx.author.id}, Error: {e}")
                    await ctx.send("[MintyCurrency] 강탈을 저지르던 중 오류가 발생했습니다. 관리자에게 문의해주세요.")
                    return
                
    @staticmethod
    def user_gamble():
        """유저 도박하기: 1. 도박 명령어 실행 시 일정 금액 베팅 후 결과에 따라 잔액 증감
        args: bet_amount(int)
        returns: result(str), amount(int)
        """


    @staticmethod
    async def user_transfer(ctx):
        """유저 송금하기: 1. 다른 유저에게 일정 금액 송금
        args: recipient_id(int), transfer_amount(int)
        returns: success(bool)
        """
        async with AsyncSessionLocal() as db:
            print(f"[MintyCurrency] Crime check DB Session Opened : {ctx.author.id}")
            try:
                stmt = select(ServerInfo).where(
                    ServerInfo.guild_id == ctx.guild.id, ServerInfo.user_id == ctx.author.id
                )
                result = await db.execute(stmt)
                user = result.scalars().first()

            except Exception as e:
                print(f"[MintyCurrency] Crime Check User Query Failed : {ctx.author.id}, Error: {e}")
                await ctx.send("[MintyCurrency] 오류가 발생했습니다. 관리자에게 문의해주세요.")
                return

            if user is None:
                print(f"[MintyCurrency] User not registered: {ctx.author.id}, {ctx.author.name}")
                await ctx.send("[MintyCurrency] 회원가입이 필요합니다. !register 명령어를 사용해주세요.")
                return

            else:
                print(f"[MintyCurrency] User found for Transfer: {ctx.author.id}, {ctx.author.name}")
                # 송금 로직 구현
                if len(ctx.message.mentions) == 0:
                    await ctx.send("[MintyCurrency] 송금할 유저를 멘션해주세요.")
                    return
                else:
                    recipient = ctx.message.mentions[0]
                    try:
                        transfer_amount = int(ctx.message.content.split()[2])
                    except (IndexError, ValueError):
                        await ctx.send("[MintyCurrency] 올바른 금액을 입력해주세요.")
                        return

                    if transfer_amount <= 0:
                        await ctx.send("[MintyCurrency] 송금 금액은 0보다 커야 합니다.")
                        return

                    current_balance = int(user.user_balance) if user.user_balance else 0
                    
                    if current_balance < transfer_amount:
                        await ctx.send("[MintyCurrency] 잔액이 부족합니다.")
                        return

                    try:
                        stmt = select(ServerInfo).where(
                            ServerInfo.guild_id == ctx.guild.id, ServerInfo.user_id == recipient.id
                        )
                        result = await db.execute(stmt)
                        recipient_user = result.scalars().first()

                        if recipient_user is None:
                            await ctx.send("[MintyCurrency] 수신자가 회원가입되어 있지 않습니다.")
                            return

                        recipient_balance = int(recipient_user.user_balance) if recipient_user.user_balance else 0
                        
                        user.user_balance = current_balance - transfer_amount
                        recipient_user.user_balance = recipient_balance + transfer_amount
                        await db.commit()
                        await ctx.send(f"[MintyCurrency] {ctx.author.name}님이 {recipient.name}님에게 {transfer_amount}Minty를 송금했습니다.")

                    except Exception as e:
                        await db.rollback()
                        print(f"[MintyCurrency] User Transfer Failed : {ctx.author.id}, Error: {e}")
                        await ctx.send("[MintyCurrency] 송금 중 오류가 발생했습니다. 관리자에게 문의해주세요.")
                        return
        

    @staticmethod
    async def user_leaderboard(ctx):
        """유저 랭킹 확인: 잔액 기준 상위 유저들 랭킹 조회
        args: ctx(discord.Context)
        returns: leaderboard_message(str)
        """
        try:
            async with AsyncSessionLocal() as db:
                print(f"[MintyCurrency] Leaderboard check DB Session Opened : {ctx.author.id}")
                try:
                    stmt = (
                        select(ServerInfo)
                        .where(ServerInfo.guild_id == ctx.guild.id)
                        .order_by(ServerInfo.user_balance.desc())
                        .limit(10)
                    )
                    result = await db.execute(stmt)
                    top_users = result.scalars().all()

                    if not top_users:
                        await ctx.send("[MintyCurrency] 아직 랭킹 데이터가 없습니다.")
                        return

                    leaderboard_message = "```\n[💰 잔액 기준 상위 10명 랭킹]\n\n"
                    for rank, usr in enumerate(top_users, start=1):
                        balance = int(usr.user_balance) if usr.user_balance else 0
                        medal = "🥇" if rank == 1 else "🥈" if rank == 2 else "🥉" if rank == 3 else "  "
                        leaderboard_message += f"{medal} {rank:2d}위 | {usr.user_name:15s} | {balance:>10,}Minty\n"
                    
                    leaderboard_message += "```"
                    await ctx.send(leaderboard_message)
                    print(f"[MintyCurrency] Leaderboard retrieved: {ctx.author.id}, {ctx.author.name}")

                except Exception as e:
                    print(f"[MintyCurrency] Leaderboard Query Failed : {ctx.author.id}, Error: {e}")
                    await ctx.send("[MintyCurrency] 랭킹 조회 중 오류가 발생했습니다. 관리자에게 문의해주세요.")
                    return

        except Exception as e:
            print(f"[MintyCurrency] Leaderboard Failed : {ctx.author.id}, Error: {e}")
            await ctx.send("[MintyCurrency] 랭킹 조회 중 오류가 발생했습니다. 관리자에게 문의해주세요.")

    @staticmethod
    async def guild_owner_add_money(ctx, target_member, amount: int):
        """서버장 전용 - 특정 유저에게 돈 지급
        args: ctx(discord.Context), target_member(discord.Member), amount(int)
        returns: None
        """
        # 서버장 권한 확인
        if not MintyBot.is_guild_owner(ctx):
            await ctx.send("[MintyCurrency] 이 명령어는 서버장만 사용할 수 있습니다.")
            print(f"[MintyCurrency] Guild owner permission denied for {ctx.author.id}")
            return
        
        if amount <= 0:
            await ctx.send("[MintyCurrency] 지급 금액은 0보다 커야 합니다.")
            return
        
        print(f"[MintyCurrency] Guild Owner Add Money Started: {ctx.author.id} → {target_member.id}, Amount: {amount}")
        
        async with AsyncSessionLocal() as db:
            try:
                # 대상 사용자 찾기
                stmt = select(ServerInfo).where(
                    ServerInfo.guild_id == ctx.guild.id, ServerInfo.user_id == target_member.id
                )
                result = await db.execute(stmt)
                target_user = result.scalars().first()

                if target_user is None:
                    await ctx.send(f"[MintyCurrency] {target_member.name}님이 회원가입되어 있지 않습니다.")
                    return

                # 돈 지급
                try:
                    current_balance = int(target_user.user_balance) if target_user.user_balance else 0
                    target_user.user_balance = current_balance + amount
                    await db.commit()
                    
                    await ctx.send(f"[MintyCurrency] {target_member.name}님에게 {amount:,}Minty를 지급했습니다.\n(현재 잔액: {current_balance + amount:,}Minty)")
                    print(f"[MintyCurrency] Guild Owner Add Money Success: {target_member.id}, Amount: {amount}, New Balance: {current_balance + amount}")
                    
                except Exception as e:
                    await db.rollback()
                    print(f"[MintyCurrency] Guild Owner Add Money Update Failed: {e}")
                    await ctx.send("[MintyCurrency] 돈 지급 중 오류가 발생했습니다. 관리자에게 문의해주세요.")
                    return
                    
            except Exception as e:
                print(f"[MintyCurrency] Guild Owner Add Money Failed: {ctx.author.id}, Error: {e}")
                await ctx.send("[MintyCurrency] 돈 지급 중 오류가 발생했습니다. 관리자에게 문의해주세요.")
                return

    @staticmethod
    async def guild_owner_remove_money(ctx, target_member, amount: int):
        """서버장 전용 - 특정 유저에게서 돈 차감
        args: ctx(discord.Context), target_member(discord.Member), amount(int)
        returns: None
        """
        # 서버장 권한 확인
        if not MintyBot.is_guild_owner(ctx):
            await ctx.send("[MintyCurrency] 이 명령어는 서버장만 사용할 수 있습니다.")
            print(f"[MintyCurrency] Guild owner permission denied for {ctx.author.id}")
            return
        
        if amount <= 0:
            await ctx.send("[MintyCurrency] 차감 금액은 0보다 커야 합니다.")
            return
        
        print(f"[MintyCurrency] Guild Owner Remove Money Started: {ctx.author.id} → {target_member.id}, Amount: {amount}")
        
        async with AsyncSessionLocal() as db:
            try:
                # 대상 사용자 찾기
                stmt = select(ServerInfo).where(
                    ServerInfo.guild_id == ctx.guild.id, ServerInfo.user_id == target_member.id
                )
                result = await db.execute(stmt)
                target_user = result.scalars().first()

                if target_user is None:
                    await ctx.send(f"[MintyCurrency] {target_member.name}님이 회원가입되어 있지 않습니다.")
                    return

                # 돈 차감
                try:
                    current_balance = int(target_user.user_balance) if target_user.user_balance else 0
                    
                    if current_balance < amount:
                        await ctx.send(f"[MintyCurrency] {target_member.name}님의 잔액({current_balance:,}Minty)이 차감 금액({amount:,}Minty)보다 부족합니다.")
                        return
                    
                    target_user.user_balance = current_balance - amount
                    await db.commit()
                    
                    await ctx.send(f"[MintyCurrency] {target_member.name}님에게서 {amount:,}Minty를 차감했습니다.\n(현재 잔액: {current_balance - amount:,}Minty)")
                    print(f"[MintyCurrency] Guild Owner Remove Money Success: {target_member.id}, Amount: {amount}, New Balance: {current_balance - amount}")
                    
                except Exception as e:
                    await db.rollback()
                    print(f"[MintyCurrency] Guild Owner Remove Money Update Failed: {e}")
                    await ctx.send("[MintyCurrency] 돈 차감 중 오류가 발생했습니다. 관리자에게 문의해주세요.")
                    return
                    
            except Exception as e:
                print(f"[MintyCurrency] Guild Owner Remove Money Failed: {ctx.author.id}, Error: {e}")
                await ctx.send("[MintyCurrency] 돈 차감 중 오류가 발생했습니다. 관리자에게 문의해주세요.")
                return

    async def Currency_process(message):
        """화폐 관련 명령어 처리
        args: message(discord.Message)
        returns: None
        """

        pass



        
