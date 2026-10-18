# Cyber Arena Brain

The Python WebSocket game-server component for Cyber Arena, a real-time multiplayer game prototype. This repository focuses on server-side room management and match coordination rather than the mobile client UI.

## What it does

- Accepts WebSocket connections from game clients
- Creates rooms and assigns room codes
- Lists rooms that are waiting for players
- Handles players joining a room
- Maintains in-memory match state, including players, turn information, round counters and weather state
- Exchanges game events as JSON messages

## Tech stack

- Python
- `asyncio`
- `websockets`
- JSON for client/server messages

## Getting started

Requires Python 3.10+ and a network port available for the WebSocket server.

```bash
git clone https://github.com/sivacs-tech/cyber-arena-brain.git
cd cyber-arena-brain
python -m venv .venv
```

Activate the environment and install dependencies:

```bash
# Windows PowerShell
.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

Run the server:

```bash
python brain.py
```

Check `brain.py` for the current host/port configuration and supported message actions before connecting a client.

## Message protocol

Messages are JSON objects sent over a WebSocket connection. The server dispatches requests using an `action` field. The implemented flow includes actions such as:

- `create_room` — create a match room
- `get_rooms` — retrieve rooms waiting for a challenger
- `join_room` — attempt to join an existing room

Responses use a `type` field, for example `room_created` and `room_list`. Refer to `brain.py` for the exact payload shape and additional actions.

## Important limitations

- Match state is stored in process memory; restarting the server clears active rooms.
- A single-process in-memory room registry is not a durable or horizontally shared game state.
- Room-code collision handling, authentication, input validation, rate limiting and disconnect recovery should be reviewed before public production use.
- Connect only a compatible client that follows the server's current JSON protocol.

## Next improvements

Persistent or shared match state, stronger room-code generation, explicit protocol documentation, automated integration tests and production WebSocket deployment configuration would improve reliability.
