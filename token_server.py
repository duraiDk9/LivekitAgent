# token_server.py
import json
import os
from pathlib import Path
from datetime import timedelta
from livekit import api
from dotenv import load_dotenv

load_dotenv()

LIVEKIT_API_KEY = os.getenv("LIVEKIT_API_KEY")
LIVEKIT_API_SECRET = os.getenv("LIVEKIT_API_SECRET")
TOKEN_TTL_HOURS = int(os.getenv("LIVEKIT_TOKEN_TTL_HOURS", "24"))

if not LIVEKIT_API_KEY or not LIVEKIT_API_SECRET:
    raise RuntimeError(
        "Missing LIVEKIT_API_KEY or LIVEKIT_API_SECRET. "
        "Set them in environment variables or a .env file."
    )

def make_token(identity: str, room_name: str) -> str:
    return (
        api.AccessToken(LIVEKIT_API_KEY, LIVEKIT_API_SECRET)
        .with_identity(identity)
        .with_ttl(timedelta(hours=TOKEN_TTL_HOURS))
        .with_grants(
            api.VideoGrants(
                room_join=True,
                room=room_name,
                can_publish=True,
                can_subscribe=True,
                can_publish_data=True,
            )
        )
        .to_jwt()
    )

LIVEKIT_URL = os.getenv("LIVEKIT_URL", "wss://metaai-qz48somj.livekit.cloud")
ROOM_NAME = "unity-agent-room"
UNITY_IDENTITY = "unity_user"
AGENT_IDENTITY = "ai_agent"

unity_token = make_token(UNITY_IDENTITY, ROOM_NAME)
agent_token = make_token(AGENT_IDENTITY, ROOM_NAME)

BASE_DIR = Path(__file__).resolve().parent
AGENT_ENV_PATH = BASE_DIR / "agent_runtime.env"
UNITY_CONFIG_PATH = BASE_DIR / "livekit_unity_config.json"

AGENT_ENV_PATH.write_text(
    "\n".join(
        [
            f"LIVEKIT_URL={LIVEKIT_URL}",
            f"AGENT_TOKEN={agent_token}",
        ]
    )
    + "\n",
    encoding="utf-8",
)

UNITY_CONFIG_PATH.write_text(
    json.dumps(
        {
            "url": LIVEKIT_URL,
            "roomName": ROOM_NAME,
            "identity": UNITY_IDENTITY,
            "token": unity_token,
            "topic": "chat",
        },
        ensure_ascii=True,
        indent=2,
    ),
    encoding="utf-8",
)

print(f"LIVEKIT_URL={LIVEKIT_URL}")
print(f"ROOM_NAME={ROOM_NAME}")
print(f"UNITY_IDENTITY={UNITY_IDENTITY}")
print(f"AGENT_IDENTITY={AGENT_IDENTITY}")
print(f"TOKEN_TTL_HOURS={TOKEN_TTL_HOURS}")
print(f"UNITY_TOKEN={unity_token}")
print(f"AGENT_TOKEN={agent_token}")
print(f"AGENT_ENV_FILE={AGENT_ENV_PATH}")
print(f"UNITY_CONFIG_FILE={UNITY_CONFIG_PATH}")
