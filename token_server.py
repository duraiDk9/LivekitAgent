# token_server.py
import os
from livekit import api
from dotenv import load_dotenv

load_dotenv()

LIVEKIT_API_KEY = os.getenv("LIVEKIT_API_KEY")
LIVEKIT_API_SECRET = os.getenv("LIVEKIT_API_SECRET")

if not LIVEKIT_API_KEY or not LIVEKIT_API_SECRET:
    raise RuntimeError(
        "Missing LIVEKIT_API_KEY or LIVEKIT_API_SECRET. "
        "Set them in environment variables or a .env file."
    )

def make_token(identity: str, room_name: str) -> str:
    return (
        api.AccessToken(LIVEKIT_API_KEY, LIVEKIT_API_SECRET)
        .with_identity(identity)
        .with_grants(
            api.VideoGrants(
                room_join=True,
                room=room_name,
                can_publish=True,
                can_subscribe=True,
            )
        )
        .to_jwt()
    )

print("UNITY_TOKEN =", make_token("unity_user", "unity-agent-room"))
print("AGENT_TOKEN =", make_token("ai_agent", "unity-agent-room"))
