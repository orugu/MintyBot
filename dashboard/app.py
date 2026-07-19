"""FastAPI admin dashboard - per-guild settings, Discord OAuth2 login.

Runs in the same process as the bot (see main.py) so it can read guild
membership/permissions straight from the live discord.py gateway cache
instead of a second bot-token REST round trip.
"""

import os
import secrets

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from starlette.middleware.sessions import SessionMiddleware

from dashboard import oauth
from lib.sqlalchemy_lib.engine import AsyncSessionLocal
from lib.sqlalchemy_lib.model import ServerShopInfo
from src import settings
from src.lib import MintyModeration_lib as modlib

_TEMPLATES_DIR = os.path.join(os.path.dirname(__file__), "templates")
templates = Jinja2Templates(directory=_TEMPLATES_DIR)

_session_secret = os.getenv("DASHBOARD_SESSION_SECRET")
if not _session_secret:
    _session_secret = secrets.token_hex(32)
    settings.logger.warning(
        "[Dashboard] DASHBOARD_SESSION_SECRET not set - using an ephemeral secret "
        "(all sessions will be invalidated on every restart)."
    )

app = FastAPI(title="MintyBot Dashboard")
app.add_middleware(SessionMiddleware, secret_key=_session_secret)

_bot_client = None  # attached by main.py once the discord.py client exists


def attach_bot(client) -> None:
    global _bot_client
    _bot_client = client


def _current_user(request: Request):
    return request.session.get("user")


def _check_guild_access(request: Request, guild_id: int):
    """Return the live discord.Guild if the logged-in user may manage it, else None."""
    if not _current_user(request):
        return None
    manageable_ids = set(request.session.get("manageable_guild_ids", []))
    if guild_id not in manageable_ids or _bot_client is None:
        return None
    return _bot_client.get_guild(guild_id)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    if _current_user(request):
        return RedirectResponse("/dashboard")
    return templates.TemplateResponse(request, "login.html", {"user": None})


@app.get("/login")
async def login(request: Request):
    state = secrets.token_urlsafe(16)
    request.session["oauth_state"] = state
    return RedirectResponse(oauth.build_authorize_url(state))


@app.get("/callback")
async def callback(request: Request, code: str = None, state: str = None):
    if not code or not state or state != request.session.get("oauth_state"):
        return RedirectResponse("/")

    token_data = await oauth.exchange_code(code)
    access_token = token_data["access_token"]
    identity = await oauth.fetch_identity(access_token)
    manageable = await oauth.fetch_manageable_guild_ids(access_token)

    request.session["user"] = {"id": identity["id"], "username": identity.get("username", "unknown")}
    request.session["manageable_guild_ids"] = list(manageable)
    return RedirectResponse("/dashboard")


@app.get("/logout")
async def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/")


@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard_home(request: Request):
    user = _current_user(request)
    if not user:
        return RedirectResponse("/")

    manageable_ids = set(request.session.get("manageable_guild_ids", []))
    guilds = []
    if _bot_client is not None:
        guilds = [{"id": g.id, "name": g.name} for g in _bot_client.guilds if g.id in manageable_ids]

    return templates.TemplateResponse(request, "guilds.html", {"user": user, "guilds": guilds})


@app.get("/dashboard/{guild_id}", response_class=HTMLResponse)
async def guild_settings_page(request: Request, guild_id: int, saved: bool = False):
    guild = _check_guild_access(request, guild_id)
    if guild is None:
        return RedirectResponse("/dashboard")

    gs = await modlib.get_settings(guild_id)
    text_channels = [{"id": ch.id, "name": ch.name} for ch in guild.text_channels]
    return templates.TemplateResponse(
        request,
        "guild_settings.html",
        {
            "user": _current_user(request), "guild": guild,
            "settings": gs, "text_channels": text_channels, "saved": saved,
        },
    )


@app.post("/dashboard/{guild_id}")
async def guild_settings_save(
    request: Request,
    guild_id: int,
    welcome_enabled: str = Form(None),
    welcome_channel_id: str = Form(""),
    welcome_message: str = Form(""),
    mod_log_channel_id: str = Form(""),
    levelup_message_enabled: str = Form(None),
    automod_profanity: str = Form(None),
    automod_spam: str = Form(None),
    automod_spam_limit: int = Form(5),
    automod_spam_seconds: int = Form(5),
    automod_image_filter: str = Form(None),
    warn_auto_action_enabled: str = Form(None),
    warn_auto_action_threshold: int = Form(3),
    warn_auto_action: str = Form("timeout"),
    warn_auto_timeout_minutes: int = Form(10),
):
    guild = _check_guild_access(request, guild_id)
    if guild is None:
        return RedirectResponse("/dashboard")

    await modlib.upsert_settings(
        guild_id,
        welcome_enabled=welcome_enabled is not None,
        welcome_channel_id=int(welcome_channel_id) if welcome_channel_id else None,
        welcome_message=welcome_message or None,
        mod_log_channel_id=int(mod_log_channel_id) if mod_log_channel_id else None,
        levelup_message_enabled=levelup_message_enabled is not None,
        automod_profanity=automod_profanity is not None,
        automod_spam=automod_spam is not None,
        automod_spam_limit=max(1, automod_spam_limit),
        automod_spam_seconds=max(1, automod_spam_seconds),
        automod_image_filter=automod_image_filter is not None,
        warn_auto_action_enabled=warn_auto_action_enabled is not None,
        warn_auto_action_threshold=max(1, warn_auto_action_threshold),
        warn_auto_action=warn_auto_action if warn_auto_action in ("timeout", "kick", "ban") else "timeout",
        warn_auto_timeout_minutes=max(1, warn_auto_timeout_minutes),
    )
    return RedirectResponse(f"/dashboard/{guild_id}?saved=1", status_code=303)


@app.get("/dashboard/{guild_id}/shop", response_class=HTMLResponse)
async def guild_shop_page(request: Request, guild_id: int, saved: bool = False):
    guild = _check_guild_access(request, guild_id)
    if guild is None:
        return RedirectResponse("/dashboard")

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(ServerShopInfo).where(ServerShopInfo.guild_id == guild_id))
        items = result.scalars().all()

    return templates.TemplateResponse(
        request,
        "guild_shop.html",
        {"user": _current_user(request), "guild": guild, "items": items, "saved": saved},
    )


@app.post("/dashboard/{guild_id}/shop")
async def guild_shop_add(
    request: Request,
    guild_id: int,
    item_name: str = Form(...),
    item_price: int = Form(...),
    item_description: str = Form(""),
    item_type: str = Form("misc"),
    item_value: str = Form(""),
):
    guild = _check_guild_access(request, guild_id)
    if guild is None:
        return RedirectResponse("/dashboard")

    async with AsyncSessionLocal() as db:
        db.add(ServerShopInfo(
            guild_id=guild_id,
            item_name=item_name,
            item_price=item_price,
            item_description=item_description or "-",
            item_type=item_type or "misc",
            item_value=item_value or None,
        ))
        await db.commit()
    return RedirectResponse(f"/dashboard/{guild_id}/shop?saved=1", status_code=303)


@app.post("/dashboard/{guild_id}/shop/{item_id}/delete")
async def guild_shop_delete(request: Request, guild_id: int, item_id: int):
    guild = _check_guild_access(request, guild_id)
    if guild is None:
        return RedirectResponse("/dashboard")

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(ServerShopInfo).where(ServerShopInfo.guild_id == guild_id, ServerShopInfo.item_id == item_id)
        )
        item = result.scalars().first()
        if item is not None:
            await db.delete(item)
            await db.commit()
    return RedirectResponse(f"/dashboard/{guild_id}/shop?saved=1", status_code=303)
