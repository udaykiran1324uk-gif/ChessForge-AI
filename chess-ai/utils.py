import json
import os
import hashlib
import chess

USER_DATA_FILE = "user_data.json"

LEVELS = [
    "Beginner", "Easy", "Intermediate", "Hard", "Advanced", 
    "Expert", "Candidate", "Master", "Grandmaster", "Champion"
]

AI_DEPTHS = {
    "Beginner": 1,
    "Easy": 2,
    "Intermediate": 3,
    "Hard": 4,
    "Advanced": 4,
    "Expert": 5,
    "Candidate": 5,
    "Master": 6,
    "Grandmaster": 6,
    "Champion": 7
}

AI_BLUNDERS = {
    "Beginner": 0.3, # 30% chance of random move
    "Easy": 0.15,
    "Intermediate": 0.05,
    "Hard": 0,
    "Advanced": 0,
    "Expert": 0,
    "Candidate": 0,
    "Master": 0,
    "Grandmaster": 0,
    "Champion": 0
}

def load_user_data():
    if not os.path.exists(USER_DATA_FILE):
        return {}
    with open(USER_DATA_FILE, 'r') as f:
        try:
            return json.load(f)
        except:
            return {}

def save_user_data(data):
    with open(USER_DATA_FILE, 'w') as f:
        json.dump(data, f, indent=4)

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def register_user(username, password):
    data = load_user_data()
    if username in data:
        return False, "Username already exists"
    data[username] = {
        "password": hash_password(password),
        "level": 0, # Index in LEVELS
        "replays": [],
        "style": {
            "aggressive": 0,
            "queen_attack": 0,
            "pawn_rush": 0,
            "castle_late": 0
        }
    }
    save_user_data(data)
    return True, "Registration successful"

def update_player_style(username, trait):
    data = load_user_data()
    if username in data:
        if "style" not in data[username]:
            data[username]["style"] = {"aggressive": 0, "queen_attack": 0, "pawn_rush": 0, "castle_late": 0}
        data[username]["style"][trait] = data[username]["style"].get(trait, 0) + 1
        save_user_data(data)
        return True
    return False

def login_user(username, password):
    data = load_user_data()
    if username not in data:
        return None, "User not found"
    if data[username]["password"] == hash_password(password):
        return data[username], "Login successful"
    return None, "Invalid password"

def update_user_progress(username, level_index):
    data = load_user_data()
    if username in data:
        if level_index > data[username]["level"]:
            data[username]["level"] = level_index
            save_user_data(data)
            return True
    return False

def save_replay(username, moves, start_fen=None):
    data = load_user_data()
    if username in data:
        replay_entry = {
            "moves": moves,
            "start_fen": start_fen if start_fen else chess.STARTING_FEN
        }
        if "replays" not in data[username]:
            data[username]["replays"] = []
        data[username]["replays"].append(replay_entry)
        save_user_data(data)
        return True
    return False
