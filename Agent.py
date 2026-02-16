# echo_agent.py
import asyncio
from livekit import rtc

LIVEKIT_URL = "wss://metaai-qz48somj.livekit.cloud"
AGENT_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ2aWRlbyI6eyJyb29tSm9pbiI6dHJ1ZSwicm9vbSI6InVuaXR5LWFnZW50LXJvb20iLCJjYW5QdWJsaXNoIjp0cnVlLCJjYW5TdWJzY3JpYmUiOnRydWUsImNhblB1Ymxpc2hEYXRhIjp0cnVlfSwic3ViIjoiYWlfYWdlbnQiLCJpc3MiOiJBUElqOWp0VmtGaW43NFgiLCJuYmYiOjE3NzEyMjgyNzgsImV4cCI6MTc3MTI0OTg3OH0.fQPt_LUDDWoQByoh7R-F0duPXRIPAb3YrQ_JVQncAi0"

async def main():
    room = rtc.Room()

    @room.on("data_received")
    def on_data(packet: rtc.DataPacket):
        msg = packet.data.decode("utf-8")
        sender = packet.participant.identity if packet.participant else "unknown"
        print(f"recv from {sender}: {msg}")
        asyncio.create_task(
            room.local_participant.publish_data(
                f"echo: {msg}",
                reliable=True,
                destination_identities=[sender],
                topic="chat",
            )
        )

    await room.connect(LIVEKIT_URL, AGENT_TOKEN)
    print("agent connected")
    await asyncio.Event().wait()

asyncio.run(main())
