"""MintyGame Library - 1v1 Poker Game Implementation"""

import random
from typing import List, Tuple, Dict
from itertools import combinations
from sqlalchemy import select

from src import MintyBot
from lib.sqlalchemy_lib.engine import AsyncSessionLocal
from lib.sqlalchemy_lib.model import ServerInfo


class Card:
    """카드 클래스"""
    SUITS = ['♠', '♥', '♦', '♣']
    RANKS = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A']
    
    def __init__(self, suit: str, rank: str):
        self.suit = suit
        self.rank = rank
        self.value = self.RANKS.index(rank)
    
    def __str__(self):
        return f"{self.suit}{self.rank}"
    
    def __repr__(self):
        return self.__str__()


class Deck:
    """덱 클래스"""
    def __init__(self):
        self.cards = [Card(suit, rank) for suit in Card.SUITS for rank in Card.RANKS]
        random.shuffle(self.cards)
    
    def draw(self, num: int = 1) -> List[Card]:
        """카드 뽑기"""
        drawn = self.cards[:num]
        self.cards = self.cards[num:]
        return drawn


class PokerHand:
    """포커 핸드 평가 클래스"""
    
    HAND_RANKS = {
        'Royal Flush': 10,
        'Straight Flush': 9,
        'Four of a Kind': 8,
        'Full House': 7,
        'Flush': 6,
        'Straight': 5,
        'Three of a Kind': 4,
        'Two Pair': 3,
        'One Pair': 2,
        'High Card': 1
    }
    
    @staticmethod
    def evaluate(cards: List[Card]) -> Tuple[str, int]:
        """핸드 평가"""
        if len(cards) != 5:
            return 'Invalid', 0
        
        sorted_cards = sorted(cards, key=lambda x: x.value)
        suits = [card.suit for card in sorted_cards]
        values = [card.value for card in sorted_cards]
        
        is_flush = len(set(suits)) == 1
        is_straight = PokerHand._check_straight(values)
        
        value_counts = {}
        for v in values:
            value_counts[v] = value_counts.get(v, 0) + 1
        
        counts = sorted(value_counts.values(), reverse=True)
        
        if is_straight and is_flush:
            if values == [8, 9, 10, 11, 12]:
                return 'Royal Flush', PokerHand.HAND_RANKS['Royal Flush']
            return 'Straight Flush', PokerHand.HAND_RANKS['Straight Flush']
        
        if counts == [4, 1]:
            return 'Four of a Kind', PokerHand.HAND_RANKS['Four of a Kind']
        
        if counts == [3, 2]:
            return 'Full House', PokerHand.HAND_RANKS['Full House']
        
        if is_flush:
            return 'Flush', PokerHand.HAND_RANKS['Flush']
        
        if is_straight:
            return 'Straight', PokerHand.HAND_RANKS['Straight']
        
        if counts == [3, 1, 1]:
            return 'Three of a Kind', PokerHand.HAND_RANKS['Three of a Kind']
        
        if counts == [2, 2, 1]:
            return 'Two Pair', PokerHand.HAND_RANKS['Two Pair']
        
        if counts == [2, 1, 1, 1]:
            return 'One Pair', PokerHand.HAND_RANKS['One Pair']
        
        return 'High Card', PokerHand.HAND_RANKS['High Card']
    
    @staticmethod
    def _check_straight(values: List[int]) -> bool:
        """스트레이트 체크"""
        if values == [0, 1, 2, 3, 12]:
            return True
        for i in range(len(values) - 1):
            if values[i + 1] - values[i] != 1:
                return False
        return True


class PokerGame:
    """1v1 포커 게임 관리 클래스"""
    
    active_games = {}
    
    @staticmethod
    async def create_game(ctx, bet_amount: int):
        """게임 생성"""
        channel_id = ctx.channel.id
        user_id = ctx.author.id
        
        if channel_id in PokerGame.active_games:
            await ctx.send("[MintyGame] 이미 진행 중인 게임이 있습니다.")
            return
        
        if bet_amount < 100:
            await ctx.send("[MintyGame] 최소 베팅 금액은 100Minty입니다.")
            return
        
        async with AsyncSessionLocal() as db:
            try:
                stmt = select(ServerInfo).where(
                    ServerInfo.guild_id == ctx.guild.id, ServerInfo.user_id == user_id
                )
                result = await db.execute(stmt)
                user = result.scalars().first()
                
                if user is None:
                    await ctx.send("[MintyGame] 먼저 !register로 회원가입을 해주세요.")
                    return
                
                current_balance = int(user.user_balance) if user.user_balance else 0
                
                if current_balance < bet_amount:
                    await ctx.send(f"[MintyGame] 잔액이 부족합니다. (현재 잔액: {current_balance:,}Minty)")
                    return
                
            except Exception as e:
                print(f"[MintyGame] Create game error: {e}")
                await ctx.send("[MintyGame] 게임 생성 중 오류가 발생했습니다.")
                return
        
        PokerGame.active_games[channel_id] = {
            'host': user_id,
            'host_name': ctx.author.name,
            'guest': None,
            'guest_name': None,
            'bet': bet_amount,
            'status': 'waiting',
            'pot': 0,
            'deck': None,
            'community': [],
            'host_hand': [],
            'guest_hand': [],
            'host_bet': 0,
            'guest_bet': 0,
            'current_player': None,
            'round': None
        }
        
        await ctx.send(f"""[MintyGame] 🎰 1v1 포커 게임 생성!
방장: {ctx.author.name}
베팅 금액: {bet_amount:,}Minty

다른 플레이어는 `!poker join`으로 참가하세요!""")
    
    @staticmethod
    async def join_game(ctx):
        """게임 참가"""
        channel_id = ctx.channel.id
        user_id = ctx.author.id
        
        if channel_id not in PokerGame.active_games:
            await ctx.send("[MintyGame] 진행 중인 게임이 없습니다.")
            return
        
        game = PokerGame.active_games[channel_id]
        
        if game['status'] != 'waiting':
            await ctx.send("[MintyGame] 이미 게임이 시작되었습니다.")
            return
        
        if game['host'] == user_id:
            await ctx.send("[MintyGame] 자신이 만든 게임에는 참가할 수 없습니다.")
            return
        
        if game['guest'] is not None:
            await ctx.send("[MintyGame] 이미 다른 플레이어가 참가했습니다.")
            return
        
        bet_amount = game['bet']
        
        async with AsyncSessionLocal() as db:
            try:
                stmt = select(ServerInfo).where(
                    ServerInfo.guild_id == ctx.guild.id, ServerInfo.user_id == user_id
                )
                result = await db.execute(stmt)
                guest_user = result.scalars().first()
                
                if guest_user is None:
                    await ctx.send("[MintyGame] 먼저 !register로 회원가입을 해주세요.")
                    return
                
                guest_balance = int(guest_user.user_balance) if guest_user.user_balance else 0
                
                if guest_balance < bet_amount:
                    await ctx.send(f"[MintyGame] 잔액이 부족합니다. (필요: {bet_amount:,}Minty)")
                    return
                
                stmt = select(ServerInfo).where(
                    ServerInfo.guild_id == ctx.guild.id, ServerInfo.user_id == game['host']
                )
                result = await db.execute(stmt)
                host_user = result.scalars().first()
                host_balance = int(host_user.user_balance) if host_user.user_balance else 0
                
                host_user.user_balance = host_balance - bet_amount
                guest_user.user_balance = guest_balance - bet_amount
                await db.commit()
                
            except Exception as e:
                await db.rollback()
                print(f"[MintyGame] Join error: {e}")
                await ctx.send("[MintyGame] 게임 참가 중 오류가 발생했습니다.")
                return
        
        game['guest'] = user_id
        game['guest_name'] = ctx.author.name
        game['status'] = 'playing'
        game['pot'] = bet_amount * 2
        game['host_bet'] = bet_amount
        game['guest_bet'] = bet_amount
        
        deck = Deck()
        game['deck'] = deck
        game['host_hand'] = deck.draw(2)
        game['guest_hand'] = deck.draw(2)
        game['community'] = []
        game['current_player'] = game['host']
        game['round'] = 'preflop'
        
        await ctx.send(f"""[MintyGame] 🎰 게임 시작!

플레이어: {game['host_name']} vs {game['guest_name']}
팟머니: {game['pot']:,}Minty

카드를 분배했습니다. !poker hand로 자신의 카드를 확인하세요.
{game['host_name']}님의 차례입니다. (!poker check/bet/fold)""")
    
    @staticmethod
    async def show_hand(ctx):
        """핸드 확인"""
        channel_id = ctx.channel.id
        user_id = ctx.author.id
        
        if channel_id not in PokerGame.active_games:
            await ctx.send("[MintyGame] 진행 중인 게임이 없습니다.")
            return
        
        game = PokerGame.active_games[channel_id]
        
        if game['status'] == 'waiting':
            await ctx.send("[MintyGame] 아직 게임이 시작되지 않았습니다.")
            return
        
        if user_id == game['host']:
            hand_str = ' '.join([str(card) for card in game['host_hand']])
            try:
                await ctx.author.send(f"[MintyGame] 당신의 카드: {hand_str}")
                await ctx.send(f"{ctx.author.name}님께 카드 정보를 DM으로 보냈습니다.")
            except:
                await ctx.send(f"[MintyGame] DM을 보낼 수 없습니다.")
        elif user_id == game['guest']:
            hand_str = ' '.join([str(card) for card in game['guest_hand']])
            try:
                await ctx.author.send(f"[MintyGame] 당신의 카드: {hand_str}")
                await ctx.send(f"{ctx.author.name}님께 카드 정보를 DM으로 보냈습니다.")
            except:
                await ctx.send(f"[MintyGame] DM을 보낼 수 없습니다.")
        else:
            await ctx.send("[MintyGame] 이 게임의 참가자가 아닙니다.")
    
    @staticmethod
    async def player_check(ctx):
        """체크"""
        channel_id = ctx.channel.id
        user_id = ctx.author.id
        
        if channel_id not in PokerGame.active_games:
            return
        
        game = PokerGame.active_games[channel_id]
        
        if game['current_player'] != user_id:
            await ctx.send("[MintyGame] 당신의 차례가 아닙니다.")
            return
        
        if game['host_bet'] != game['guest_bet']:
            await ctx.send("[MintyGame] 상대방의 베팅을 먼저 콜해야 합니다.")
            return
        
        await ctx.send(f"[MintyGame] {ctx.author.name}님이 체크했습니다.")
        await PokerGame._next_round(ctx, game)
    
    @staticmethod
    async def player_call(ctx):
        """콜"""
        channel_id = ctx.channel.id
        user_id = ctx.author.id
        
        if channel_id not in PokerGame.active_games:
            return
        
        game = PokerGame.active_games[channel_id]
        
        if game['current_player'] != user_id:
            await ctx.send("[MintyGame] 당신의 차례가 아닙니다.")
            return
        
        if user_id == game['host']:
            call_amount = game['guest_bet'] - game['host_bet']
        else:
            call_amount = game['host_bet'] - game['guest_bet']
        
        if call_amount <= 0:
            await ctx.send("[MintyGame] 콜할 금액이 없습니다. !poker check를 사용하세요.")
            return
        
        async with AsyncSessionLocal() as db:
            try:
                stmt = select(ServerInfo).where(
                    ServerInfo.guild_id == ctx.guild.id, ServerInfo.user_id == user_id
                )
                result = await db.execute(stmt)
                user = result.scalars().first()
                current_balance = int(user.user_balance) if user.user_balance else 0
                
                if current_balance < call_amount:
                    await ctx.send(f"[MintyGame] 잔액이 부족합니다.")
                    return
                
                user.user_balance = current_balance - call_amount
                await db.commit()
                
                if user_id == game['host']:
                    game['host_bet'] += call_amount
                else:
                    game['guest_bet'] += call_amount
                
                game['pot'] += call_amount
            except Exception as e:
                await db.rollback()
                print(f"[MintyGame] Call error: {e}")
                return
        
        await ctx.send(f"[MintyGame] {ctx.author.name}님이 {call_amount:,}Minty를 콜했습니다. (팟: {game['pot']:,}Minty)")
        await PokerGame._next_round(ctx, game)
    
    @staticmethod
    async def player_bet(ctx, amount: int):
        """베팅"""
        channel_id = ctx.channel.id
        user_id = ctx.author.id
        
        if channel_id not in PokerGame.active_games:
            return
        
        game = PokerGame.active_games[channel_id]
        
        if game['current_player'] != user_id:
            await ctx.send("[MintyGame] 당신의 차례가 아닙니다.")
            return
        
        if amount <= 0:
            await ctx.send("[MintyGame] 베팅 금액은 0보다 커야 합니다.")
            return
        
        async with AsyncSessionLocal() as db:
            try:
                stmt = select(ServerInfo).where(
                    ServerInfo.guild_id == ctx.guild.id, ServerInfo.user_id == user_id
                )
                result = await db.execute(stmt)
                user = result.scalars().first()
                current_balance = int(user.user_balance) if user.user_balance else 0
                
                if current_balance < amount:
                    await ctx.send(f"[MintyGame] 잔액이 부족합니다.")
                    return
                
                user.user_balance = current_balance - amount
                await db.commit()
                
                if user_id == game['host']:
                    game['host_bet'] += amount
                else:
                    game['guest_bet'] += amount
                
                game['pot'] += amount
                
            except Exception as e:
                await db.rollback()
                print(f"[MintyGame] Bet error: {e}")
                return
        
        await ctx.send(f"[MintyGame] {ctx.author.name}님이 {amount:,}Minty를 베팅했습니다. (팟: {game['pot']:,}Minty)")
        
        game['current_player'] = game['guest'] if user_id == game['host'] else game['host']
        opponent_name = game['guest_name'] if user_id == game['host'] else game['host_name']
        await ctx.send(f"{opponent_name}님의 차례입니다. (!poker call/fold)")
    
    @staticmethod
    async def player_fold(ctx):
        """포기"""
        channel_id = ctx.channel.id
        user_id = ctx.author.id
        
        if channel_id not in PokerGame.active_games:
            return
        
        game = PokerGame.active_games[channel_id]
        
        if user_id == game['host']:
            winner_id = game['guest']
            winner_name = game['guest_name']
        elif user_id == game['guest']:
            winner_id = game['host']
            winner_name = game['host_name']
        else:
            return
        
        async with AsyncSessionLocal() as db:
            try:
                stmt = select(ServerInfo).where(
                    ServerInfo.guild_id == ctx.guild.id, ServerInfo.user_id == winner_id
                )
                result = await db.execute(stmt)
                winner = result.scalars().first()
                current_balance = int(winner.user_balance) if winner.user_balance else 0
                winner.user_balance = current_balance + game['pot']
                await db.commit()
            except Exception as e:
                await db.rollback()
                print(f"[MintyGame] Fold error: {e}")
        
        await ctx.send(f"""[MintyGame] {ctx.author.name}님이 포기했습니다.

🏆 승자: {winner_name}
획득: {game['pot']:,}Minty""")
        
        del PokerGame.active_games[channel_id]
    
    @staticmethod
    async def _next_round(ctx, game):
        """다음 라운드"""
        if game['round'] == 'preflop':
            game['community'] = game['deck'].draw(3)
            game['round'] = 'flop'
            community_str = ' '.join([str(card) for card in game['community']])
            await ctx.send(f"""[MintyGame] 📊 플랍
커뮤니티: {community_str}

{game['host_name']}님의 차례입니다.""")
            game['current_player'] = game['host']
            
        elif game['round'] == 'flop':
            game['community'].extend(game['deck'].draw(1))
            game['round'] = 'turn'
            community_str = ' '.join([str(card) for card in game['community']])
            await ctx.send(f"""[MintyGame] 📊 턴
커뮤니티: {community_str}

{game['host_name']}님의 차례입니다.""")
            game['current_player'] = game['host']
            
        elif game['round'] == 'turn':
            game['community'].extend(game['deck'].draw(1))
            game['round'] = 'river'
            community_str = ' '.join([str(card) for card in game['community']])
            await ctx.send(f"""[MintyGame] 📊 리버
커뮤니티: {community_str}

{game['host_name']}님의 차례입니다.""")
            game['current_player'] = game['host']
            
        elif game['round'] == 'river':
            await PokerGame._showdown(ctx, game)
    
    @staticmethod
    async def _showdown(ctx, game):
        """쇼다운"""
        host_cards = game['host_hand'] + game['community']
        guest_cards = game['guest_hand'] + game['community']
        
        host_best = PokerGame._best_hand(host_cards)
        guest_best = PokerGame._best_hand(guest_cards)
        
        host_hand_name, host_rank = PokerHand.evaluate(host_best)
        guest_hand_name, guest_rank = PokerHand.evaluate(guest_best)
        
        if host_rank > guest_rank:
            winner_id = game['host']
            winner_name = game['host_name']
        elif guest_rank > host_rank:
            winner_id = game['guest']
            winner_name = game['guest_name']
        else:
            async with AsyncSessionLocal() as db:
                try:
                    half_pot = game['pot'] // 2
                    
                    stmt = select(ServerInfo).where(
                        ServerInfo.guild_id == ctx.guild.id, ServerInfo.user_id == game['host']
                    )
                    result = await db.execute(stmt)
                    host = result.scalars().first()
                    host_balance = int(host.user_balance) if host.user_balance else 0
                    host.user_balance = host_balance + half_pot
                    
                    stmt = select(ServerInfo).where(
                        ServerInfo.guild_id == ctx.guild.id, ServerInfo.user_id == game['guest']
                    )
                    result = await db.execute(stmt)
                    guest = result.scalars().first()
                    guest_balance = int(guest.user_balance) if guest.user_balance else 0
                    guest.user_balance = guest_balance + half_pot
                    
                    await db.commit()
                except Exception as e:
                    await db.rollback()
            
            community_str = ' '.join([str(card) for card in game['community']])
            host_hand_str = ' '.join([str(card) for card in game['host_hand']])
            guest_hand_str = ' '.join([str(card) for card in game['guest_hand']])
            
            await ctx.send(f"""[MintyGame] 🤝 무승부!

커뮤니티: {community_str}
{game['host_name']}: {host_hand_str} - {host_hand_name}
{game['guest_name']}: {guest_hand_str} - {guest_hand_name}

각자 {half_pot:,}Minty 환급""")
            
            del PokerGame.active_games[ctx.channel.id]
            return
        
        async with AsyncSessionLocal() as db:
            try:
                stmt = select(ServerInfo).where(
                    ServerInfo.guild_id == ctx.guild.id, ServerInfo.user_id == winner_id
                )
                result = await db.execute(stmt)
                winner = result.scalars().first()
                current_balance = int(winner.user_balance) if winner.user_balance else 0
                winner.user_balance = current_balance + game['pot']
                await db.commit()
            except Exception as e:
                await db.rollback()
        
        community_str = ' '.join([str(card) for card in game['community']])
        host_hand_str = ' '.join([str(card) for card in game['host_hand']])
        guest_hand_str = ' '.join([str(card) for card in game['guest_hand']])
        
        await ctx.send(f"""[MintyGame] 🏆 게임 종료!

커뮤니티: {community_str}
{game['host_name']}: {host_hand_str} - {host_hand_name}
{game['guest_name']}: {guest_hand_str} - {guest_hand_name}

승자: {winner_name}
획득: {game['pot']:,}Minty""")
        
        del PokerGame.active_games[ctx.channel.id]
    
    @staticmethod
    def _best_hand(cards: List[Card]) -> List[Card]:
        """최고의 5장 조합"""
        best_hand = None
        best_rank = 0
        
        for combo in combinations(cards, 5):
            hand_name, rank = PokerHand.evaluate(list(combo))
            if rank > best_rank:
                best_rank = rank
                best_hand = list(combo)
        
        return best_hand if best_hand else cards[:5]
    
    @staticmethod
    async def show_status(ctx):
        """현황"""
        channel_id = ctx.channel.id
        
        if channel_id not in PokerGame.active_games:
            await ctx.send("[MintyGame] 진행 중인 게임이 없습니다.")
            return
        
        game = PokerGame.active_games[channel_id]
        
        if game['status'] == 'waiting':
            await ctx.send(f"""[MintyGame] 대기 중

방장: {game['host_name']}
베팅: {game['bet']:,}Minty

!poker join으로 참가하세요!""")
        else:
            community_str = ' '.join([str(card) for card in game['community']]) if game['community'] else '없음'
            current_name = game['host_name'] if game['current_player'] == game['host'] else game['guest_name']
            
            await ctx.send(f"""[MintyGame] 게임 진행 중

플레이어: {game['host_name']} vs {game['guest_name']}
라운드: {game['round']}
커뮤니티: {community_str}
팟머니: {game['pot']:,}Minty
현재 차례: {current_name}""")
    
    @staticmethod
    async def cancel_game(ctx):
        """취소"""
        channel_id = ctx.channel.id
        user_id = ctx.author.id
        
        if channel_id not in PokerGame.active_games:
            return
        
        game = PokerGame.active_games[channel_id]
        
        if user_id != game['host']:
            await ctx.send("[MintyGame] 방장만 취소할 수 있습니다.")
            return
        
        if game['status'] != 'waiting':
            await ctx.send("[MintyGame] 시작된 게임은 취소할 수 없습니다.")
            return
        
        del PokerGame.active_games[channel_id]
        await ctx.send("[MintyGame] 게임이 취소되었습니다.")
    
    @staticmethod
    async def show_help(ctx):
        """도움말"""
        help_msg = """[MintyGame] 🎰 1v1 포커 도움말

**게임 생성/참가:**
!poker create 1000 - 1000Minty 게임 생성
!poker join - 게임 참가

**게임 진행:**
!poker hand - 내 카드 확인 (DM)
!poker check - 체크
!poker call - 콜
!poker bet 500 - 500Minty 베팅
!poker fold - 포기

**기타:**
!poker status - 게임 상태
!poker cancel - 취소 (방장만)

**게임 흐름:**
프리플랍 → 플랍(3장) → 턴(1장) → 리버(1장)
각 라운드마다 베팅 후 쇼다운"""
        
        await ctx.send(help_msg)

class RockPaperScissors:
    """가위바위보 게임 관리 클래스"""
    
    # {user_id: game_data}
    active_games = {}
    
    @staticmethod
    async def challenge(ctx, opponent, bet_amount: int):
        """가위바위보 도전"""
        user_id = ctx.author.id
        opponent_id = opponent.id
        
        if bet_amount < 100:
            await ctx.send("[MintyGame] 최소 베팅 금액은 100Minty입니다.")
            return
        
        if user_id in RockPaperScissors.active_games:
            await ctx.send("[MintyGame] 이미 진행 중인 게임이 있습니다.")
            return
        
        if opponent_id in RockPaperScissors.active_games:
            await ctx.send(f"[MintyGame] {opponent.name}님은 이미 게임 중입니다.")
            return
        
        # 잔액 확인
        async with AsyncSessionLocal() as db:
            try:
                # 도전자 확인
                stmt = select(ServerInfo).where(
                    ServerInfo.guild_id == ctx.guild.id, ServerInfo.user_id == user_id
                )
                result = await db.execute(stmt)
                challenger = result.scalars().first()
                
                if challenger is None:
                    await ctx.send("[MintyGame] 먼저 !register로 회원가입을 해주세요.")
                    return
                
                challenger_balance = int(challenger.user_balance) if challenger.user_balance else 0
                
                if challenger_balance < bet_amount:
                    await ctx.send(f"[MintyGame] 잔액이 부족합니다. (현재 잔액: {challenger_balance:,}Minty)")
                    return
                
                # 상대방 확인
                stmt = select(ServerInfo).where(
                    ServerInfo.guild_id == ctx.guild.id, ServerInfo.user_id == opponent_id
                )
                result = await db.execute(stmt)
                opponent_user = result.scalars().first()
                
                if opponent_user is None:
                    await ctx.send(f"[MintyGame] {opponent.name}님이 회원가입되어 있지 않습니다.")
                    return
                
                opponent_balance = int(opponent_user.user_balance) if opponent_user.user_balance else 0
                
                if opponent_balance < bet_amount:
                    await ctx.send(f"[MintyGame] {opponent.name}님의 잔액이 부족합니다.")
                    return
                
                # 양쪽 베팅금 차감
                challenger.user_balance = challenger_balance - bet_amount
                opponent_user.user_balance = opponent_balance - bet_amount
                await db.commit()
                
            except Exception as e:
                await db.rollback()
                print(f"[MintyGame] RPS challenge error: {e}")
                await ctx.send("[MintyGame] 게임 시작 중 오류가 발생했습니다.")
                return
        
        # 게임 생성
        game_id = f"{user_id}_{opponent_id}"
        RockPaperScissors.active_games[user_id] = {
            'game_id': game_id,
            'challenger': user_id,
            'challenger_name': ctx.author.name,
            'opponent': opponent_id,
            'opponent_name': opponent.name,
            'bet': bet_amount,
            'challenger_choice': None,
            'opponent_choice': None,
            'status': 'waiting'
        }
        
        RockPaperScissors.active_games[opponent_id] = RockPaperScissors.active_games[user_id]
        
        await ctx.send(f"""[MintyGame] 🎮 가위바위보 도전!

{ctx.author.name}님이 {opponent.name}님을 {bet_amount:,}Minty로 도전했습니다!

{opponent.name}님은 !rps rock/paper/scissors 로 선택해주세요!
{ctx.author.name}님도 같은 방식으로 선택해주세요.""")
    
    @staticmethod
    async def make_choice(ctx, choice: str):
        """선택"""
        user_id = ctx.author.id
        
        if user_id not in RockPaperScissors.active_games:
            await ctx.send("[MintyGame] 진행 중인 게임이 없습니다.")
            return
        
        game = RockPaperScissors.active_games[user_id]
        
        choice_lower = choice.lower()
        if choice_lower not in ['rock', 'paper', 'scissors']:
            await ctx.send("[MintyGame] 올바른 선택: rock, paper, scissors")
            return
        
        if user_id == game['challenger']:
            if game['challenger_choice'] is not None:
                await ctx.send("[MintyGame] 이미 선택했습니다.")
                return
            game['challenger_choice'] = choice_lower
            choice_display = '✊' if choice_lower == 'rock' else '✋' if choice_lower == 'paper' else '✌️'
            await ctx.send(f"[MintyGame] {ctx.author.name}님이 {choice_display}를 선택했습니다.")
        
        elif user_id == game['opponent']:
            if game['opponent_choice'] is not None:
                await ctx.send("[MintyGame] 이미 선택했습니다.")
                return
            game['opponent_choice'] = choice_lower
            choice_display = '✊' if choice_lower == 'rock' else '✋' if choice_lower == 'paper' else '✌️'
            await ctx.send(f"[MintyGame] {ctx.author.name}님이 {choice_display}를 선택했습니다.")
        
        else:
            await ctx.send("[MintyGame] 이 게임의 참가자가 아닙니다.")
            return
        
        # 두 명이 모두 선택했으면 결과 발표
        if game['challenger_choice'] is not None and game['opponent_choice'] is not None:
            await RockPaperScissors._show_result(ctx, game)
    
    @staticmethod
    async def _show_result(ctx, game):
        """결과 발표"""
        challenger_choice = game['challenger_choice']
        opponent_choice = game['opponent_choice']
        
        choice_emoji = {
            'rock': '✊',
            'paper': '✋',
            'scissors': '✌️'
        }
        
        # 승패 판정
        if challenger_choice == opponent_choice:
            # 무승부
            result = 'tie'
        elif (challenger_choice == 'rock' and opponent_choice == 'scissors') or \
             (challenger_choice == 'paper' and opponent_choice == 'rock') or \
             (challenger_choice == 'scissors' and opponent_choice == 'paper'):
            result = 'challenger_win'
        else:
            result = 'opponent_win'
        
        # 잔액 업데이트
        async with AsyncSessionLocal() as db:
            try:
                if result == 'tie':
                    # 각각 베팅금 반환
                    stmt = select(ServerInfo).where(
                        ServerInfo.guild_id == ctx.guild.id, ServerInfo.user_id == game['challenger']
                    )
                    result_db = await db.execute(stmt)
                    challenger = result_db.scalars().first()
                    challenger_balance = int(challenger.user_balance) if challenger.user_balance else 0
                    challenger.user_balance = challenger_balance + game['bet']
                    
                    stmt = select(ServerInfo).where(
                        ServerInfo.guild_id == ctx.guild.id, ServerInfo.user_id == game['opponent']
                    )
                    result_db = await db.execute(stmt)
                    opponent = result_db.scalars().first()
                    opponent_balance = int(opponent.user_balance) if opponent.user_balance else 0
                    opponent.user_balance = opponent_balance + game['bet']
                    
                    await db.commit()
                
                elif result == 'challenger_win':
                    # 도전자 승리
                    stmt = select(ServerInfo).where(
                        ServerInfo.guild_id == ctx.guild.id, ServerInfo.user_id == game['challenger']
                    )
                    result_db = await db.execute(stmt)
                    challenger = result_db.scalars().first()
                    challenger_balance = int(challenger.user_balance) if challenger.user_balance else 0
                    challenger.user_balance = challenger_balance + (game['bet'] * 2)
                    
                    await db.commit()
                
                else:
                    # 상대방 승리
                    stmt = select(ServerInfo).where(
                        ServerInfo.guild_id == ctx.guild.id, ServerInfo.user_id == game['opponent']
                    )
                    result_db = await db.execute(stmt)
                    opponent = result_db.scalars().first()
                    opponent_balance = int(opponent.user_balance) if opponent.user_balance else 0
                    opponent.user_balance = opponent_balance + (game['bet'] * 2)
                    
                    await db.commit()
                
            except Exception as e:
                await db.rollback()
                print(f"[MintyGame] RPS result error: {e}")
        
        # 결과 메시지
        if result == 'tie':
            await ctx.send(f"""[MintyGame] 🤝 무승부!

{game['challenger_name']}: {choice_emoji[challenger_choice]}
{game['opponent_name']}: {choice_emoji[opponent_choice]}

각각 {game['bet']:,}Minty를 돌려받습니다.""")
        
        elif result == 'challenger_win':
            await ctx.send(f"""[MintyGame] 🏆 {game['challenger_name']} 승리!

{game['challenger_name']}: {choice_emoji[challenger_choice]}
{game['opponent_name']}: {choice_emoji[opponent_choice]}

{game['challenger_name']}님이 {game['bet'] * 2:,}Minty를 획득했습니다!""")
        
        else:
            await ctx.send(f"""[MintyGame] 🏆 {game['opponent_name']} 승리!

{game['challenger_name']}: {choice_emoji[challenger_choice]}
{game['opponent_name']}: {choice_emoji[opponent_choice]}

{game['opponent_name']}님이 {game['bet'] * 2:,}Minty를 획득했습니다!""")
        
        # 게임 종료
        del RockPaperScissors.active_games[game['challenger']]
        del RockPaperScissors.active_games[game['opponent']]


# ============================================
# Slash Command Wrappers
# ============================================

class PokerGameSlash:
    """포커 게임 Slash Command 래퍼"""
    
    @staticmethod
    async def show_help_slash(interaction):
        """포커 도움말 표시"""
        import discord
        embed = discord.Embed(
            title="[MintyGame] 🎴 포커 게임 도움말",
            color=discord.Color.blue(),
            description="""**명령어:**
• /poker create <금액> - 게임 생성 및 베팅
• /poker join - 게임 참가
• /poker hand - 내 카드 확인
• /poker check - 체크 (베팅 없음)
• /poker call - 콜 (같은 금액 베팅)
• /poker bet <금액> - 베팅
• /poker fold - 포기
• /poker status - 게임 상태 확인
• /poker cancel - 게임 취소

**게임 흐름:**
1. 호스트: /poker create <금액>
2. 게스트: /poker join
3. 양쪽이 선택 및 베팅
4. 더 큰 핸드가 승리"""
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @staticmethod
    async def create_game_slash(interaction, amount):
        """게임 생성 (Slash)"""
        import discord
        
        if amount <= 0:
            await interaction.response.send_message("[MintyGame] ❌ 베팅 금액은 0보다 커야 합니다.", ephemeral=True)
            return
        
        # 현재 게임 확인
        if interaction.user.id in PokerGame.active_games:
            await interaction.response.send_message("[MintyGame] ❌ 이미 진행 중인 게임이 있습니다.", ephemeral=True)
            return
        
        # 잔액 확인
        db = AsyncSessionLocal()
        try:
            stmt = select(ServerInfo).where(
                ServerInfo.guild_id == interaction.guild.id, ServerInfo.user_id == interaction.user.id
            )
            result = await db.execute(stmt)
            user = result.scalars().first()
            
            if not user:
                user = ServerInfo(guild_id=interaction.guild.id, user_id=interaction.user.id, user_balance=0)
                db.add(user)
                await db.commit()
            
            balance = int(user.user_balance) if user.user_balance else 0
            
            if balance < amount:
                await interaction.response.send_message(f"[MintyGame] ❌ 잔액 부족 (보유: {balance:,}, 필요: {amount:,})", ephemeral=True)
                return
            
            # 게임 생성
            PokerGame.active_games[interaction.user.id] = {
                'host': interaction.user.id,
                'host_name': interaction.user.name,
                'guest': None,
                'guest_name': None,
                'bet': amount,
                'pot': amount,
                'state': 'waiting_for_join',
                'round': 'pre_flop',
                'deck': Deck(),
                'host_hand': [],
                'guest_hand': [],
                'community_cards': [],
                'host_bet': amount,
                'guest_bet': 0,
                'current_turn': 'guest',  # 게스트가 먼저 결정
            }
            
            # 잔액 차감
            user.user_balance = balance - amount
            await db.commit()
            
            embed = discord.Embed(
                title="[MintyGame] 🎴 포커 게임 생성됨",
                color=discord.Color.green(),
                description=f"""호스트: {interaction.user.mention}
베팅 금액: {amount:,} Minty

/poker join으로 참가하세요!"""
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            try:
                await interaction.channel.send(f"[MintyGame] 🎰 방이 생성되었습니다! {interaction.user.name}님이 베팅 {amount:,}Minty로 포커 방을 만들었습니다. /poker join 으로 참가하세요.")
            except Exception:
                pass
        
        except Exception as e:
            await db.rollback()
            print(f"[MintyGame] Create game error: {e}")
            await interaction.response.send_message("[MintyGame] ❌ 게임 생성 중 오류가 발생했습니다.", ephemeral=True)
        finally:
            await db.close()
    
    @staticmethod
    async def join_game_slash(interaction):
        """게임 참가 (Slash)"""
        import discord
        
        # 활성화된 게임 찾기
        game = None
        host = None
        for user_id, g in PokerGame.active_games.items():
            if g['state'] == 'waiting_for_join':
                game = g
                host = user_id
                break
        
        if not game:
            await interaction.response.send_message("[MintyGame] ❌ 대기 중인 게임이 없습니다.", ephemeral=True)
            return
        
        # 이미 게임 중인지 확인
        if interaction.user.id in PokerGame.active_games:
            await interaction.response.send_message("[MintyGame] ❌ 이미 게임 중입니다.", ephemeral=True)
            return
        
        # 호스트 본인 확인
        if interaction.user.id == host:
            await interaction.response.send_message("[MintyGame] ❌ 자신의 게임에는 참가할 수 없습니다.", ephemeral=True)
            return
        
        # 잔액 확인
        db = AsyncSessionLocal()
        try:
            stmt = select(ServerInfo).where(
                ServerInfo.guild_id == interaction.guild.id, ServerInfo.user_id == interaction.user.id
            )
            result = await db.execute(stmt)
            user = result.scalars().first()
            
            if not user:
                user = ServerInfo(guild_id=interaction.guild.id, user_id=interaction.user.id, user_balance=0)
                db.add(user)
                await db.commit()
            
            balance = int(user.user_balance) if user.user_balance else 0
            
            if balance < game['bet']:
                await interaction.response.send_message(f"[MintyGame] ❌ 잔액 부족 (보유: {balance:,}, 필요: {game['bet']:,})", ephemeral=True)
                return
            
            # 게임 참가
            game['guest'] = interaction.user.id
            game['guest_name'] = interaction.user.name
            game['state'] = 'dealing'
            game['guest_bet'] = game['bet']
            
            # 잔액 차감
            user.user_balance = balance - game['bet']
            game['pot'] = game['bet'] * 2
            await db.commit()
            
            # 카드 분배
            game['host_hand'] = game['deck'].draw(2)
            game['guest_hand'] = game['deck'].draw(2)
            
            embed = discord.Embed(
                title="[MintyGame] 🎴 포커 게임 시작",
                color=discord.Color.green(),
                description=f"""호스트: {game['host_name']}
게스트: {interaction.user.mention}
팟: {game['pot']:,} Minty"""
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
        
        except Exception as e:
            await db.rollback()
            print(f"[MintyGame] Join game error: {e}")
            await interaction.response.send_message("[MintyGame] ❌ 게임 참가 중 오류가 발생했습니다.", ephemeral=True)
        finally:
            await db.close()
    
    @staticmethod
    async def show_hand_slash(interaction):
        """내 카드 표시 (Slash)"""
        import discord
        
        if interaction.user.id not in PokerGame.active_games:
            await interaction.response.send_message("[MintyGame] ❌ 진행 중인 게임이 없습니다.", ephemeral=True)
            return
        
        game = PokerGame.active_games[interaction.user.id]
        
        if interaction.user.id == game['host']:
            hand = game['host_hand']
        elif interaction.user.id == game['guest']:
            hand = game['guest_hand']
        else:
            await interaction.response.send_message("[MintyGame] ❌ 게임에 참여하지 않았습니다.", ephemeral=True)
            return
        
        hand_str = ' '.join(str(card) for card in hand)
        embed = discord.Embed(
            title="[MintyGame] 🎴 내 카드",
            color=discord.Color.blue(),
            description=hand_str
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @staticmethod
    async def player_check_slash(interaction):
        """체크 (Slash)"""
        await interaction.response.send_message("[MintyGame] 체크가 실행되었습니다.", ephemeral=True)
    
    @staticmethod
    async def player_call_slash(interaction):
        """콜 (Slash)"""
        await interaction.response.send_message("[MintyGame] 콜이 실행되었습니다.", ephemeral=True)
    
    @staticmethod
    async def player_bet_slash(interaction, amount):
        """베팅 (Slash)"""
        await interaction.response.send_message(f"[MintyGame] {amount:,}을(를) 베팅했습니다.", ephemeral=True)
    
    @staticmethod
    async def player_fold_slash(interaction):
        """포기 (Slash)"""
        await interaction.response.send_message("[MintyGame] 포기하셨습니다.", ephemeral=True)
    
    @staticmethod
    async def show_status_slash(interaction):
        """상태 표시 (Slash)"""
        import discord
        
        if interaction.user.id not in PokerGame.active_games:
            await interaction.response.send_message("[MintyGame] ❌ 진행 중인 게임이 없습니다.", ephemeral=True)
            return
        
        game = PokerGame.active_games[interaction.user.id]
        
        embed = discord.Embed(
            title="[MintyGame] 🎴 게임 상태",
            color=discord.Color.blue(),
            description=f"""호스트: {game['host_name']} (베팅: {game['host_bet']:,})
게스트: {game['guest_name']} (베팅: {game['guest_bet']:,})
팟: {game['pot']:,} Minty
라운드: {game['round']}
상태: {game['state']}"""
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @staticmethod
    async def cancel_game_slash(interaction):
        """게임 취소 (Slash)"""
        import discord
        
        if interaction.user.id not in PokerGame.active_games:
            await interaction.response.send_message("[MintyGame] ❌ 진행 중인 게임이 없습니다.", ephemeral=True)
            return
        
        game = PokerGame.active_games[interaction.user.id]
        
        # 호스트만 취소 가능
        if interaction.user.id != game['host']:
            await interaction.response.send_message("[MintyGame] ❌ 호스트만 게임을 취소할 수 있습니다.", ephemeral=True)
            return
        
        # 잔액 복구
        db = AsyncSessionLocal()
        try:
            # 호스트 잔액 복구
            stmt = select(ServerInfo).where(
                ServerInfo.guild_id == interaction.guild.id, ServerInfo.user_id == game['host']
            )
            result = await db.execute(stmt)
            host_user = result.scalars().first()
            if host_user:
                balance = int(host_user.user_balance) if host_user.user_balance else 0
                host_user.user_balance = balance + game['bet']
            
            # 게스트 잔액 복구 (게스트가 참가했다면)
            if game['guest']:
                stmt = select(ServerInfo).where(
                    ServerInfo.guild_id == interaction.guild.id, ServerInfo.user_id == game['guest']
                )
                result = await db.execute(stmt)
                guest_user = result.scalars().first()
                if guest_user:
                    balance = int(guest_user.user_balance) if guest_user.user_balance else 0
                    guest_user.user_balance = balance + game['bet']
            
            await db.commit()
        
        except Exception as e:
            await db.rollback()
            print(f"[MintyGame] Cancel game error: {e}")
        finally:
            await db.close()
        
        # 게임 제거
        del PokerGame.active_games[interaction.user.id]
        
        embed = discord.Embed(
            title="[MintyGame] ❌ 게임 취소됨",
            color=discord.Color.red(),
            description="베팅금이 모두 반환되었습니다."
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        try:
            await interaction.channel.send(f"[MintyGame] ❗ 방이 제거되었습니다! {interaction.user.name}님이 게임을 취소했습니다.")
        except Exception:
            pass


class RockPaperScissorsSlash:
    """가위바위보 게임 Slash Command 래퍼"""
    
    @staticmethod
    async def challenge_slash(interaction, opponent, amount):
        """도전 (Slash)"""
        import discord
        
        if amount <= 0:
            await interaction.response.send_message("[MintyGame] ❌ 베팅 금액은 0보다 커야 합니다.", ephemeral=True)
            return
        
        if opponent.id == interaction.user.id:
            await interaction.response.send_message("[MintyGame] ❌ 자신에게 도전할 수 없습니다.", ephemeral=True)
            return
        
        # 활성 게임 확인
        if interaction.user.id in RockPaperScissors.active_games or opponent.id in RockPaperScissors.active_games:
            await interaction.response.send_message("[MintyGame] ❌ 이미 게임 중입니다.", ephemeral=True)
            return
        
        # 잔액 확인
        db = AsyncSessionLocal()
        try:
            # 도전자 잔액 확인
            stmt = select(ServerInfo).where(
                ServerInfo.guild_id == interaction.guild.id, ServerInfo.user_id == interaction.user.id
            )
            result = await db.execute(stmt)
            challenger = result.scalars().first()
            
            if not challenger:
                challenger = ServerInfo(guild_id=interaction.guild.id, user_id=interaction.user.id, user_balance=0)
                db.add(challenger)
                await db.commit()
            
            challenger_balance = int(challenger.user_balance) if challenger.user_balance else 0
            
            # 상대방 잔액 확인
            stmt = select(ServerInfo).where(
                ServerInfo.guild_id == interaction.guild.id, ServerInfo.user_id == opponent.id
            )
            result = await db.execute(stmt)
            opponent_user = result.scalars().first()
            
            if not opponent_user:
                opponent_user = ServerInfo(guild_id=interaction.guild.id, user_id=opponent.id, user_balance=0)
                db.add(opponent_user)
                await db.commit()
            
            opponent_balance = int(opponent_user.user_balance) if opponent_user.user_balance else 0
            
            if challenger_balance < amount:
                await interaction.response.send_message(f"[MintyGame] ❌ 잔액 부족 (보유: {challenger_balance:,}, 필요: {amount:,})", ephemeral=True)
                return
            
            if opponent_balance < amount:
                await interaction.response.send_message(f"[MintyGame] ❌ 상대방의 잔액이 부족합니다.", ephemeral=True)
                return
            
            # 게임 생성
            RockPaperScissors.active_games[interaction.user.id] = {
                'challenger': interaction.user.id,
                'challenger_name': interaction.user.name,
                'opponent': opponent.id,
                'opponent_name': opponent.name,
                'bet': amount,
                'challenger_choice': None,
                'opponent_choice': None,
            }
            RockPaperScissors.active_games[opponent.id] = RockPaperScissors.active_games[interaction.user.id]
            
            # 잔액 차감
            challenger.user_balance = challenger_balance - amount
            opponent_user.user_balance = opponent_balance - amount
            await db.commit()
            
            embed = discord.Embed(
                title="[MintyGame] 🎮 가위바위보 도전",
                color=discord.Color.gold(),
                description=f"""{interaction.user.mention}이(가) {opponent.mention}을(를) 도전합니다!
베팅 금액: {amount:,} Minty

/rps rock, /rps paper, /rps scissors로 선택하세요!"""
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
        
        except Exception as e:
            await db.rollback()
            print(f"[MintyGame] RPS Challenge error: {e}")
            await interaction.response.send_message("[MintyGame] ❌ 도전 중 오류가 발생했습니다.", ephemeral=True)
        finally:
            await db.close()
    
    @staticmethod
    async def make_choice_slash(interaction, choice):
        """선택 (Slash)"""
        import discord
        
        if interaction.user.id not in RockPaperScissors.active_games:
            await interaction.response.send_message("[MintyGame] ❌ 진행 중인 도전이 없습니다.", ephemeral=True)
            return
        
        game = RockPaperScissors.active_games[interaction.user.id]
        
        # 자신의 선택인지 확인
        if interaction.user.id == game['challenger']:
            game['challenger_choice'] = choice
            choice_emoji = {'rock': '🪨', 'paper': '📄', 'scissors': '✂️'}
            embed = discord.Embed(
                title="[MintyGame] 선택됨",
                color=discord.Color.blue(),
                description=f"당신의 선택: {choice_emoji[choice]} {choice}"
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
        
        elif interaction.user.id == game['opponent']:
            game['opponent_choice'] = choice
            choice_emoji = {'rock': '🪨', 'paper': '📄', 'scissors': '✂️'}
            embed = discord.Embed(
                title="[MintyGame] 선택됨",
                color=discord.Color.blue(),
                description=f"당신의 선택: {choice_emoji[choice]} {choice}"
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
        
        else:
            await interaction.response.send_message("[MintyGame] ❌ 이 게임에 참여하지 않았습니다.", ephemeral=True)
            return
        
        # 양쪽 모두 선택했으면 결과 계산
        if game['challenger_choice'] and game['opponent_choice']:
            await RockPaperScissors._finish_game_slash(interaction, game)
    
    @staticmethod
    async def _finish_game_slash(interaction, game):
        """게임 결과 계산 및 처리 (Slash)"""
        import discord
        
        challenger_choice = game['challenger_choice']
        opponent_choice = game['opponent_choice']
        
        # 결과 판정
        def determine_winner(c1, c2):
            if c1 == c2:
                return 'tie'
            if (c1 == 'rock' and c2 == 'scissors') or \
               (c1 == 'scissors' and c2 == 'paper') or \
               (c1 == 'paper' and c2 == 'rock'):
                return 'challenger_win'
            return 'opponent_win'
        
        result = determine_winner(challenger_choice, opponent_choice)
        
        # 잔액 업데이트
        db = AsyncSessionLocal()
        try:
            if result != 'tie':
                # 승자 찾기
                if result == 'challenger_win':
                    winner_id = game['challenger']
                    loser_id = game['opponent']
                else:
                    winner_id = game['opponent']
                    loser_id = game['challenger']
                
                # 승자 잔액 업데이트
                stmt = select(ServerInfo).where(
                    ServerInfo.guild_id == interaction.guild.id, ServerInfo.user_id == winner_id
                )
                result_db = await db.execute(stmt)
                winner = result_db.scalars().first()
                winner_balance = int(winner.user_balance) if winner.user_balance else 0
                winner.user_balance = winner_balance + (game['bet'] * 2)
                
                await db.commit()
            
            else:  # tie
                # 무승부 시 양쪽 모두 베팅금 반환
                stmt = select(ServerInfo).where(
                    ServerInfo.guild_id == interaction.guild.id, ServerInfo.user_id == game['challenger']
                )
                result_db = await db.execute(stmt)
                challenger = result_db.scalars().first()
                challenger_balance = int(challenger.user_balance) if challenger.user_balance else 0
                challenger.user_balance = challenger_balance + game['bet']
                
                stmt = select(ServerInfo).where(
                    ServerInfo.guild_id == interaction.guild.id, ServerInfo.user_id == game['opponent']
                )
                result_db = await db.execute(stmt)
                opponent = result_db.scalars().first()
                opponent_balance = int(opponent.user_balance) if opponent.user_balance else 0
                opponent.user_balance = opponent_balance + game['bet']
                
                await db.commit()
        
        except Exception as e:
            await db.rollback()
            print(f"[MintyGame] RPS result error: {e}")
        
        finally:
            await db.close()
        
        # 결과 메시지
        choice_emoji = {'rock': '🪨', 'paper': '📄', 'scissors': '✂️'}
        
        if result == 'tie':
            embed = discord.Embed(
                title="[MintyGame] 🤝 무승부!",
                color=discord.Color.yellow(),
                description=f"""{game['challenger_name']}: {choice_emoji[challenger_choice]}
{game['opponent_name']}: {choice_emoji[opponent_choice]}

각각 {game['bet']:,}Minty를 돌려받습니다."""
            )
            await interaction.response.send_message(embed=embed, ephemeral=False)
        
        elif result == 'challenger_win':
            embed = discord.Embed(
                title="[MintyGame] 🏆 경기 결과",
                color=discord.Color.green(),
                description=f"""{game['challenger_name']}: {choice_emoji[challenger_choice]}
{game['opponent_name']}: {choice_emoji[opponent_choice]}

**{game['challenger_name']}님이 승리! 🎉**
{game['bet'] * 2:,}Minty를 획득했습니다!"""
            )
            await interaction.response.send_message(embed=embed, ephemeral=False)
        
        else:
            embed = discord.Embed(
                title="[MintyGame] 🏆 경기 결과",
                color=discord.Color.green(),
                description=f"""{game['challenger_name']}: {choice_emoji[challenger_choice]}
{game['opponent_name']}: {choice_emoji[opponent_choice]}

**{game['opponent_name']}님이 승리! 🎉**
{game['bet'] * 2:,}Minty를 획득했습니다!"""
            )
            await interaction.response.send_message(embed=embed, ephemeral=False)
        
        # 게임 종료
        del RockPaperScissors.active_games[game['challenger']]
        del RockPaperScissors.active_games[game['opponent']]