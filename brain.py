import asyncio
import websockets
import json
import random
import os  # <--- Added for Cloud Port fetching

# --- THE MULTIVERSE MEMORY ---
# This stores all active matches. 
rooms = {}          

# This maps a player's physical connection to their room
client_to_room = {} 

async def brain_server(websocket):
    try:
        async for message in websocket:
            print(f"📥 Received: {message}")
            data = json.loads(message)
            action = data.get("action")

            # ==========================================
            # PHASE 1: LOBBY & MATCHMAKING LOGIC
            # ==========================================
            
            if action == "create_room":
                # 1. Host clicks "Create Game"
                host_name = data.get("playerName", "Unknown Host")
                room_id = str(random.randint(1000, 9999)) # Generate a 4-digit room code
                
                # Create the isolated game state for this specific room
                rooms[room_id] = {
                    "host_name": host_name,
                    "status": "waiting",
                    "players": {websocket: "player_1"}, # Host is always player 1
                    "current_round": 1,
                    "total_turns_taken": 0,
                    "current_turn": "player_1",
                    "current_weather": "Clear" # <--- Server tracks weather state
                }
                client_to_room[websocket] = room_id
                
                print(f"🏠 Room {room_id} created by {host_name}. Waiting for challenger...")
                await websocket.send(json.dumps({"type": "room_created", "roomId": room_id}))

            elif action == "get_rooms":
                # 2. Player hits "Radar Scan" to see waiting games
                waiting_rooms = [
                    {"roomId": r_id, "hostName": r_data["host_name"]}
                    for r_id, r_data in rooms.items() if r_data["status"] == "waiting"
                ]
                await websocket.send(json.dumps({"type": "room_list", "rooms": waiting_rooms}))

            elif action == "join_room":
                # 3. Challenger clicks on a Host's name to join
                room_id = data.get("roomId")
                
                if room_id in rooms and rooms[room_id]["status"] == "waiting":
                    # Lock the room and assign Player 2
                    rooms[room_id]["players"][websocket] = "player_2"
                    rooms[room_id]["status"] = "playing"
                    client_to_room[websocket] = room_id
                    
                    print(f"⚔️ Match started in Room {room_id}!")

                    # FIRE THE STARTING GUN: Send the welcome packet to BOTH players
                    for ws, p_id in rooms[room_id]["players"].items():
                        init_message = {
                            "type": "welcome",
                            "assignedId": p_id,
                            "activePlayer": "player_1"
                        }
                        await ws.send(json.dumps(init_message))
                else:
                    await websocket.send(json.dumps({"type": "error", "message": "Room full or does not exist."}))


            # ==========================================
            # PHASE 2: IN-GAME ARENA LOGIC
            # ==========================================
            
            else:
                # 1. Figure out which game this player belongs to
                room_id = client_to_room.get(websocket)
                if not room_id or room_id not in rooms:
                    continue # Ignore random attacks from people not in a game

                room = rooms[room_id]

                if action == "end_turn":
                    # ---> SECURITY CHECK: Ignore if it's not this player's turn! <---
                    sender_id = room["players"].get(websocket)
                    if sender_id != room["current_turn"]:
                        print(f"⚠️ {sender_id} tried to end turn out of order. Ignored.")
                        continue
                        
                    # 2. Turn Swap Logic (Scoped to this room only!)
                    room["current_turn"] = "player_2" if room["current_turn"] == "player_1" else "player_1"
                    
                    # 3. The God of Time logic
                    room["total_turns_taken"] += 1
                    event_msg = None

                    if room["total_turns_taken"] % 2 == 0:
                        room["current_round"] += 1
                        current_round = room["current_round"]
                        print(f"⏳ Room {room_id} advanced to Round {current_round}")

                        if current_round == 8 or current_round == 16:
                            event_msg = json.dumps({
                                "action": "round_event", 
                                "type": "sacrifice", 
                                "round": current_round
                            })
                        elif current_round == 12:
                            # ---> AUTHORITATIVE WEATHER ROLL <---
                            possible_weather = ["Rainstorm", "Harsh Sunlight", "Fog", "Windy"]
                            room["current_weather"] = random.choice(possible_weather)
                            
                            event_msg = json.dumps({
                                "action": "round_event", 
                                "type": "weather_change", 
                                "round": current_round,
                                "weather": room["current_weather"] 
                            })

                    # ---> BULLETPROOF TURN UPDATE MSG <---
                    # Includes BOTH 'type' and 'action' so Flutter won't drop it!
                    turn_msg = json.dumps({
                        "type": "turn_update", 
                        "action": "turn_update", 
                        "activePlayer": room["current_turn"],
                        "weather": room["current_weather"] 
                    })

                    for ws in room["players"]:
                        await ws.send(turn_msg)
                        if event_msg:
                            await ws.send(event_msg)

                else:
                    # 4. Standard Combat / Stealing / VFX passing
                    for ws in room["players"]:
                        if ws != websocket:
                            await ws.send(message)

    except websockets.exceptions.ConnectionClosed:
        pass
    finally:
        # ==========================================
        # PHASE 3: DISCONNECTION HANDLING
        # ==========================================
        room_id = client_to_room.get(websocket)
        if room_id and room_id in rooms:
            room = rooms[room_id]
            
            # Remove the player who left
            if websocket in room["players"]:
                del room["players"][websocket]

            # Tell the remaining opponent the game is aborted
            for ws in list(room["players"]):
                try:
                    await ws.send(json.dumps({"type": "opponent_disconnected"}))
                except:
                    pass

            # Destroy the room
            print(f"🧹 Cleaning up and destroying Room {room_id}")
            del rooms[room_id]

        if websocket in client_to_room:
            del client_to_room[websocket]


async def main():
    # ---> UPDATED FOR CLOUD HOSTING (RENDER) <---
    # Cloud providers use the PORT environment variable. Fallback to 8765 for local testing.
    port = int(os.environ.get("PORT", 8765)) 
    
    async with websockets.serve(brain_server, "0.0.0.0", port):
        print(f"⚖️  The Multi-Room Matchmaking Referee is online on port {port}...")
        await asyncio.Future()

if __name__ == "__main__":
    asyncio.run(main())