import os
import logging
from dotenv import load_dotenv

load_dotenv()

# Core settings
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN", "")
FFMPEG_PATH = os.getenv("FFMPEG_PATH", "/usr/bin/ffmpeg")
COMMAND_PREFIX = os.getenv("COMMAND_PREFIX", "!")
MGPT2_ENABLE = os.getenv("MGPT2_Enable", os.getenv("MGPT2_ENABLE", "false")).lower() == "true"

# Database defaults (not secrets)
MINTYBOT_DB_HOST = os.getenv("MINTYBOT_DB_HOST", "localhost")
MINTYBOT_DB_USER = os.getenv("MINTYBOT_DB_USER", "")
MINTYBOT_DB_DATABASE = os.getenv("MINTYBOT_DB_DATABASE", "mintybot")

# Logging setup
LOG_LEVEL = os.getenv("MINTY_LOG_LEVEL", "INFO").upper()
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="[%(asctime)s] %(levelname)s:%(name)s: %(message)s",
)
logger = logging.getLogger("minty")


def validate_required_envs():
    """Return list of missing required env vars."""
    missing = []
    if not DISCORD_TOKEN:
        missing.append("DISCORD_TOKEN")
    return missing
