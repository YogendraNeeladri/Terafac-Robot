import base64
import json
import time
import requests
import cv2
import numpy as np
import websocket
import threading

# ==============================
# CONFIG
# ==============================
BASE = 'http://127.0.0.1:5000'   # Flask API
WS_URL = 'ws://127.0.0.1:8765'   # WebSocket (change port if you edited server.py)

GOALS = ['NE', 'NW', 'SE', 'SW']  # Four corners

# ==============================
# GLOBALS
# ==============================
collision_count = 0
goal_reached = False

# ==============================
# WEBSOCKET HANDLER
# ==============================
def ws_handler(ws, msg):
    global collision_count, goal_reached
    data = json.loads(msg)
    if data['type'] == 'collision':
        collision_count += 1
    elif data['type'] == 'goal_reached':
        goal_reached = True

# Start websocket in background
ws = websocket.WebSocketApp(WS_URL, on_message=ws_handler)
threading.Thread(target=ws.run_forever, daemon=True).start()

# ==============================
# API HELPERS
# ==============================
def reset_sim():
    requests.post(f'{BASE}/reset')
    time.sleep(0.5)

def set_goal(goal):
    requests.post(f'{BASE}/goal', json={'corner': goal})
    time.sleep(0.5)

def capture_image():
    r = requests.post(f'{BASE}/capture')
    data = r.json()
    img = base64.b64decode(data['image'])
    arr = np.frombuffer(img, np.uint8)
    return cv2.imdecode(arr, cv2.IMREAD_COLOR)

def move(move_cmd):
    requests.post(f'{BASE}/move_rel', json=move_cmd)
    time.sleep(0.2)

# ==============================
# MAIN NAVIGATION LOOP
# ==============================
def run_to_goal(goal):
    global collision_count, goal_reached
    collision_count = 0
    goal_reached = False
    reset_sim()
    set_goal(goal)

    while not goal_reached:
        img = capture_image()

        # Very simple navigation: just keep moving forward
        # (Later you can add obstacle detection with cv2)
        move({'turn': 0, 'distance': 5})

    return collision_count

# ==============================
# RUN 4 TIMES
# ==============================
if __name__ == "__main__":
    results = {}
    for g in GOALS:
        print(f"Running towards {g} corner...")
        results[g] = run_to_goal(g)
        print(f"Collisions in run {g}: {results[g]}")

    avg = sum(results.values()) / len(results)
    print("Results:", results)
    print("Average collisions:", avg)
