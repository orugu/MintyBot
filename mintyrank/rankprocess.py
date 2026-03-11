import mariadb
import sys
import mintyrank.rank as rank




async def rank_process(message):
    # 봇 메시지 무시
    if message.author.bot:
            return
    
    try:
        # 메시지당 DB 연결 1회로 처리
        user = rank.RankDB.add_experience_and_save(message.author, message.content)
        # 레벨업 메시지 전송
        await user.level_up_message(message)        

        # 결과 출력 (test)
        print(f"{message.content}, {len(str(message.content))}, {user.nickname}")
        print(f"[RANK] {user.nickname} | LV:{user.level} EXP:{user.experience}/{user.max_experience}")

    except Exception as e:
        print(f"[RANK ERROR] Rank Processing Failed: {e}")


