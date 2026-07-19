import mintyrank.rank as rank


async def rank_process(message):
    # 봇 메시지/DM 무시
    if message.author.bot or message.guild is None:
        return

    try:
        level, experience, max_experience, leveled_up = await rank.add_experience_and_save(
            message.author, message.guild.id, message.content
        )

        if leveled_up and await rank.is_levelup_message_enabled(message.guild.id):
            await message.channel.send(
                f"축하합니다, {message.author.display_name}님! 레벨 {level}로 상승하셨습니다! 🎉"
            )

        print(f"[RANK] {message.author.name} | LV:{level} EXP:{experience}/{max_experience}")

    except Exception as e:
        print(f"[RANK ERROR] Rank Processing Failed: {e}")
