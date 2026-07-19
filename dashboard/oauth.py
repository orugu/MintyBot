"""Discord OAuth2 helpers for the per-guild admin dashboard."""

import os
from urllib.parse import urlencode

import httpx

_API_BASE = "https://discord.com/api/v10"
_MANAGE_GUILD = 0x20


def client_id() -> str:
    return os.getenv("DASHBOARD_CLIENT_ID", "")


def client_secret() -> str:
    return os.getenv("DASHBOARD_CLIENT_SECRET", "")


def redirect_uri() -> str:
    return os.getenv("DASHBOARD_REDIRECT_URI", "http://localhost:8080/callback")


def build_authorize_url(state: str) -> str:
    params = {
        "client_id": client_id(),
        "redirect_uri": redirect_uri(),
        "response_type": "code",
        "scope": "identify guilds",
        "state": state,
        "prompt": "none",
    }
    return f"{_API_BASE}/oauth2/authorize?{urlencode(params)}"


async def exchange_code(code: str) -> dict:
    """Exchange an OAuth2 authorization code for an access token."""
    data = {
        "client_id": client_id(),
        "client_secret": client_secret(),
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": redirect_uri(),
    }
    async with httpx.AsyncClient() as http:
        resp = await http.post(f"{_API_BASE}/oauth2/token", data=data)
        resp.raise_for_status()
        return resp.json()


async def fetch_identity(access_token: str) -> dict:
    async with httpx.AsyncClient() as http:
        resp = await http.get(
            f"{_API_BASE}/users/@me", headers={"Authorization": f"Bearer {access_token}"}
        )
        resp.raise_for_status()
        return resp.json()


async def fetch_manageable_guild_ids(access_token: str) -> set:
    """Guild IDs where the OAuth user is the owner or has MANAGE_GUILD."""
    async with httpx.AsyncClient() as http:
        resp = await http.get(
            f"{_API_BASE}/users/@me/guilds", headers={"Authorization": f"Bearer {access_token}"}
        )
        resp.raise_for_status()
        guilds = resp.json()

    manageable = set()
    for g in guilds:
        if g.get("owner"):
            manageable.add(int(g["id"]))
            continue
        perms = int(g.get("permissions", 0))
        if perms & _MANAGE_GUILD:
            manageable.add(int(g["id"]))
    return manageable
