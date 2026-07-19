"""MintyModeration - kick/ban/timeout/warn/clear + warn escalation."""

from datetime import datetime, timedelta

import discord
from discord.ext import commands

from src import MintyBot
from src.lib import MintyModeration_lib as modlib

client = MintyBot.client


@client.command()
@commands.guild_only()
@commands.has_permissions(kick_members=True)
@commands.bot_has_permissions(kick_members=True)
async def kick(ctx, member: discord.Member, *, reason: str = "사유 없음"):
    if member.top_role >= ctx.author.top_role and ctx.author.id != ctx.guild.owner_id:
        await ctx.send("[MintyModeration] 자신보다 높거나 같은 역할의 멤버는 추방할 수 없습니다.")
        return
    try:
        await member.kick(reason=reason)
        await ctx.send(f"[MintyModeration] {member.mention}님을 추방했습니다. (사유: {reason})")
        await modlib.send_mod_log(
            ctx.guild, f"👢 **추방**: {member} (`{member.id}`)\n집행자: {ctx.author}\n사유: {reason}",
            color=discord.Color.red(),
        )
    except discord.Forbidden:
        await ctx.send("[MintyModeration] 권한이 부족해 추방할 수 없습니다.")


@client.command()
@commands.guild_only()
@commands.has_permissions(ban_members=True)
@commands.bot_has_permissions(ban_members=True)
async def ban(ctx, member: discord.Member, *, reason: str = "사유 없음"):
    if member.top_role >= ctx.author.top_role and ctx.author.id != ctx.guild.owner_id:
        await ctx.send("[MintyModeration] 자신보다 높거나 같은 역할의 멤버는 차단할 수 없습니다.")
        return
    try:
        await member.ban(reason=reason)
        await ctx.send(f"[MintyModeration] {member.mention}님을 차단했습니다. (사유: {reason})")
        await modlib.send_mod_log(
            ctx.guild, f"🔨 **차단**: {member} (`{member.id}`)\n집행자: {ctx.author}\n사유: {reason}",
            color=discord.Color.dark_red(),
        )
    except discord.Forbidden:
        await ctx.send("[MintyModeration] 권한이 부족해 차단할 수 없습니다.")


@client.command()
@commands.guild_only()
@commands.has_permissions(moderate_members=True)
@commands.bot_has_permissions(moderate_members=True)
async def timeout(ctx, member: discord.Member, minutes: int, *, reason: str = "사유 없음"):
    if minutes <= 0 or minutes > 40320:  # discord's own cap is 28 days
        await ctx.send("[MintyModeration] 타임아웃 시간은 1분 이상 28일 이하로 입력해주세요.")
        return
    try:
        await member.timeout(datetime.now() + timedelta(minutes=minutes), reason=reason)
        await ctx.send(f"[MintyModeration] {member.mention}님을 {minutes}분간 타임아웃했습니다. (사유: {reason})")
        await modlib.send_mod_log(
            ctx.guild, f"⏱️ **타임아웃 {minutes}분**: {member} (`{member.id}`)\n집행자: {ctx.author}\n사유: {reason}",
            color=discord.Color.orange(),
        )
    except discord.Forbidden:
        await ctx.send("[MintyModeration] 권한이 부족해 타임아웃할 수 없습니다.")


@client.command()
@commands.guild_only()
@commands.has_permissions(kick_members=True)
async def warn(ctx, member: discord.Member, *, reason: str = "사유 없음"):
    count = await modlib.add_warning(ctx.guild.id, member.id, ctx.author.id, reason)
    await ctx.send(f"[MintyModeration] {member.mention}님에게 경고를 부여했습니다. (누적 {count}회, 사유: {reason})")
    await modlib.send_mod_log(
        ctx.guild, f"⚠️ **경고 ({count}회)**: {member} (`{member.id}`)\n집행자: {ctx.author}\n사유: {reason}",
        color=discord.Color.gold(),
    )

    auto_result = await modlib.maybe_apply_auto_action(ctx.guild, member, count)
    if auto_result:
        await ctx.send(f"[MintyModeration] {auto_result}")
        await modlib.send_mod_log(ctx.guild, f"🚨 **자동 제재**: {member} - {auto_result}", color=discord.Color.dark_red())


@client.command()
@commands.guild_only()
@commands.has_permissions(kick_members=True)
async def warnings(ctx, member: discord.Member):
    rows = await modlib.get_warnings(ctx.guild.id, member.id)
    if not rows:
        await ctx.send(f"[MintyModeration] {member.mention}님은 경고 기록이 없습니다.")
        return
    lines = [f"{i}. {w.created_at:%Y-%m-%d %H:%M} - {w.reason or '사유 없음'}" for i, w in enumerate(rows, start=1)]
    await ctx.send(f"[MintyModeration] {member.mention}님의 경고 {len(rows)}건:\n```" + "\n".join(lines) + "```")


@client.command()
@commands.guild_only()
@commands.has_permissions(manage_messages=True)
@commands.bot_has_permissions(manage_messages=True)
async def clear(ctx, amount: int):
    if amount <= 0 or amount > 100:
        await ctx.send("[MintyModeration] 1~100 사이의 숫자를 입력해주세요.")
        return
    deleted = await ctx.channel.purge(limit=amount + 1)  # +1 to include the command message itself
    notice = await ctx.send(f"[MintyModeration] 메시지 {len(deleted) - 1}개를 삭제했습니다.")
    await notice.delete(delay=3)


def _parse_bool(value: str) -> bool:
    return value.lower() in ("on", "true", "yes", "1", "enable", "enabled", "켬", "활성화")


@client.group(name="settings", invoke_without_command=True)
@commands.guild_only()
async def settings_group(ctx):
    gs = await modlib.get_settings(ctx.guild.id)
    await ctx.send(
        "```"
        f"[MintyBot 서버 설정 - {ctx.guild.name}]\n"
        f"웰컴 메시지: {'ON' if gs.welcome_enabled else 'OFF'} (채널: {gs.welcome_channel_id or '미설정'})\n"
        f"모더레이션 로그 채널: {gs.mod_log_channel_id or '미설정'}\n"
        f"레벨업 메시지: {'ON' if gs.levelup_message_enabled else 'OFF'}\n"
        f"자동모드 - 욕설필터: {'ON' if gs.automod_profanity else 'OFF'}, "
        f"스팸필터: {'ON' if gs.automod_spam else 'OFF'}, "
        f"이미지필터: {'ON' if gs.automod_image_filter else 'OFF'}\n"
        f"경고 자동제재: {'ON' if gs.warn_auto_action_enabled else 'OFF'} "
        f"({gs.warn_auto_action_threshold}회 -> {gs.warn_auto_action})\n\n"
        "하위 명령어: !settings welcome / modlog / automod / warnaction\n"
        "```"
    )


@settings_group.command(name="welcome")
@commands.has_permissions(manage_guild=True)
async def settings_welcome(ctx, enabled: str, channel: discord.TextChannel = None, *, message: str = None):
    """!settings welcome on #채널 {user}님 환영합니다!"""
    fields = {"welcome_enabled": _parse_bool(enabled)}
    if channel is not None:
        fields["welcome_channel_id"] = channel.id
    if message:
        fields["welcome_message"] = message
    await modlib.upsert_settings(ctx.guild.id, **fields)
    await ctx.send("[MintyModeration] 웰컴 메시지 설정을 업데이트했습니다.")


@settings_group.command(name="modlog")
@commands.has_permissions(manage_guild=True)
async def settings_modlog(ctx, channel: discord.TextChannel):
    await modlib.upsert_settings(ctx.guild.id, mod_log_channel_id=channel.id)
    await ctx.send(f"[MintyModeration] 모더레이션 로그 채널을 {channel.mention}(으)로 설정했습니다.")


@settings_group.command(name="levelup")
@commands.has_permissions(manage_guild=True)
async def settings_levelup(ctx, enabled: str):
    await modlib.upsert_settings(ctx.guild.id, levelup_message_enabled=_parse_bool(enabled))
    await ctx.send("[MintyModeration] 레벨업 메시지 설정을 업데이트했습니다.")


@settings_group.command(name="automod")
@commands.has_permissions(manage_guild=True)
async def settings_automod(ctx, feature: str, enabled: str):
    """!settings automod profanity|spam|image on|off"""
    field_map = {
        "profanity": "automod_profanity",
        "spam": "automod_spam",
        "image": "automod_image_filter",
    }
    field = field_map.get(feature.lower())
    if field is None:
        await ctx.send("[MintyModeration] feature는 profanity, spam, image 중 하나여야 합니다.")
        return
    await modlib.upsert_settings(ctx.guild.id, **{field: _parse_bool(enabled)})
    await ctx.send(f"[MintyModeration] 자동모드 - {feature} 필터를 {'ON' if _parse_bool(enabled) else 'OFF'}로 설정했습니다.")


@settings_group.command(name="warnaction")
@commands.has_permissions(manage_guild=True)
async def settings_warnaction(ctx, enabled: str, threshold: int = 3, action: str = "timeout", minutes: int = 10):
    """!settings warnaction on 3 timeout 10"""
    if action not in ("timeout", "kick", "ban"):
        await ctx.send("[MintyModeration] action은 timeout, kick, ban 중 하나여야 합니다.")
        return
    await modlib.upsert_settings(
        ctx.guild.id,
        warn_auto_action_enabled=_parse_bool(enabled),
        warn_auto_action_threshold=max(1, threshold),
        warn_auto_action=action,
        warn_auto_timeout_minutes=max(1, minutes),
    )
    await ctx.send("[MintyModeration] 경고 자동제재 설정을 업데이트했습니다.")
