import asyncio
import json
import os
import traceback
import urllib.error
import urllib.request
from pathlib import Path

from dotenv import load_dotenv
from livekit import rtc
from livekit.rtc import ConnectionState

load_dotenv()
load_dotenv(Path(__file__).resolve().parent / "agent_runtime.env", override=True)

LIVEKIT_URL = os.getenv("LIVEKIT_URL", "wss://metaai-qz48somj.livekit.cloud")
AGENT_TOKEN = os.getenv("AGENT_TOKEN")
TOPIC = "chat"
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
OPENAI_URL = "https://api.openai.com/v1/responses"
SYSTEM_PROMPT = "You are a helpful assistant talking to a Unity user. Keep answers concise and clear."

if not AGENT_TOKEN:
    raise RuntimeError("Missing AGENT_TOKEN in environment or agent_runtime.env")


def _extract_output_text(response_json: dict) -> str:
    output_text = response_json.get("output_text")
    if isinstance(output_text, str) and output_text.strip():
        return output_text.strip()

    output = response_json.get("output", [])
    if isinstance(output, list):
        for item in output:
            content = item.get("content", []) if isinstance(item, dict) else []
            if not isinstance(content, list):
                continue
            for part in content:
                if not isinstance(part, dict):
                    continue
                if part.get("type") == "output_text":
                    text = part.get("text", "")
                    if isinstance(text, str) and text.strip():
                        return text.strip()

    raise RuntimeError("No text found in OpenAI response payload")


def generate_openai_reply(user_text: str) -> str:
    if not OPENAI_API_KEY:
        raise RuntimeError("Missing OPENAI_API_KEY in environment")

    request_body = {
        "model": OPENAI_MODEL,
        "input": [
            {
                "role": "system",
                "content": [{"type": "input_text", "text": SYSTEM_PROMPT}],
            },
            {
                "role": "user",
                "content": [{"type": "input_text", "text": user_text}],
            },
        ],
    }

    req = urllib.request.Request(
        OPENAI_URL,
        data=json.dumps(request_body).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {OPENAI_API_KEY}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    with urllib.request.urlopen(req, timeout=45) as resp:
        raw = resp.read().decode("utf-8")
        return _extract_output_text(json.loads(raw))


async def main():
    room = rtc.Room()
    print(f"agent booting; url={LIVEKIT_URL} topic={TOPIC}")
    print(f"openai model: {OPENAI_MODEL}")

    async def send_reply(msg: str, destination_identity: str, topic: str):
        try:
            ai_text = await asyncio.to_thread(generate_openai_reply, msg)
        except urllib.error.HTTPError as e:
            error_text = e.read().decode("utf-8", errors="replace")
            print(f"openai http error: {e.code} {error_text}")
            ai_text = "I could not get a response from OpenAI right now."
        except Exception as e:
            print(f"openai request failed: {e}")
            traceback.print_exc()
            ai_text = "I could not get a response from OpenAI right now."

        try:
            payload = ai_text.encode("utf-8")
            await room.local_participant.publish_data(
                payload,
                reliable=True,
                destination_identities=[destination_identity] if destination_identity else [],
                topic=topic,
            )
            target = destination_identity if destination_identity else "broadcast"
            print(f"sent to {target} (topic={topic}): {ai_text}")
        except Exception as e:
            print(f"publish failed: {e}")
            traceback.print_exc()

    @room.on("connected")
    def on_connected():
        local_id = room.local_participant.identity if room.local_participant else "unknown"
        print(f"agent connected as {local_id} (topic={TOPIC})")

    @room.on("connection_state_changed")
    def on_connection_state_changed(state: ConnectionState.ValueType):
        print(f"connection state: {ConnectionState.Name(state)}")

    @room.on("disconnected")
    def on_disconnected(reason):
        print(f"agent disconnected; reason={reason}")

    @room.on("participant_connected")
    def on_participant_connected(participant: rtc.RemoteParticipant):
        print(f"participant joined: {participant.identity}")

    @room.on("data_received")
    def on_data(packet: rtc.DataPacket):
        try:
            msg = packet.data.decode("utf-8")
            sender = packet.participant.identity if packet.participant else "unknown"
            incoming_topic = packet.topic if packet.topic else ""
            reply_topic = incoming_topic or TOPIC
            local_id = room.local_participant.identity if room.local_participant else ""
            topic_log = incoming_topic if incoming_topic else "(none)"
            print(f"recv from {sender} (topic={topic_log}): {msg}")
            if sender == local_id:
                print("ignoring local data packet")
                return
            asyncio.create_task(send_reply(msg, sender, reply_topic))
        except Exception as e:
            print(f"data handler failed: {e}")
            traceback.print_exc()

    await room.connect(LIVEKIT_URL, AGENT_TOKEN, rtc.RoomOptions(auto_subscribe=True))
    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
