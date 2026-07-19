"""MGPT2 Function - Initialization module for MGPT2 library"""

import os

from dotenv import load_dotenv

from config import minty_env
from MintyGPT2 import MGPT2

load_dotenv()


async def initialize() -> None:
    """Initialize MGPT2 library if enabled"""
    try:
        mgpt_enabled = os.getenv("MGPT2_Enable", "false").lower() == "true"
        
        if mgpt_enabled:
            print("[MGPT2] 모델 로드 시작...")
            from MGPT2.MGPT2_lib import load_model
            load_model()
            print("[MGPT2] distilGPT2 모델 로드 완료")
        else:
            print("[MGPT2] MGPT2_Enable=false, 모델 로드 건너뛜")
    except Exception as e:
        print(f"[MGPT2] 초기화 중 에러: {e}")
        # Don't raise, allow bot to continue without MGPT2
