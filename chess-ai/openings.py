import chess
import random

OPENINGS = {
    "Beginner": [
        ["e4"], ["d4"], ["c4"], ["Nf3"], ["g3"], ["b3"]
    ],

    "Easy": [
        ["e4", "e5"], ["d4", "d5"], ["c4", "e5"], ["Nf3", "d5"],
        ["e4", "c5"], ["d4", "Nf6"], ["e4", "e6"]
    ],

    "Intermediate": [
        ["e4", "e5", "Nf3", "Nc6"],
        ["d4", "d5", "c4", "e6"],
        ["e4", "c5", "Nf3", "d6"],
        ["d4", "Nf6", "c4", "g6"],
        ["e4", "e6", "d4", "d5"],
        ["c4", "e5", "Nc3", "Nf6"]
    ],

    "Hard": [
        ["e4", "c5", "Nf3", "d6", "d4", "cxd4"],
        ["e4", "e5", "Nf3", "Nc6", "Bb5", "a6"],
        ["d4", "Nf6", "c4", "e6", "Nc3", "Bb4"],
        ["e4", "c6", "d4", "d5", "Nc3", "dxe4"],
        ["d4", "d5", "c4", "c6", "Nf3", "Nf6"],
        ["g3", "d5", "Bg2", "Nf6", "Nf3", "c6"]
    ],
    "Advanced": [
        ["e4", "c5", "Nf3", "e6", "d4", "cxd4", "Nxd4", "a6"],
        ["d4", "d5", "c4", "e6", "Nc3", "Nf6", "Bg5", "Be7"],
        ["e4", "e5", "Nf3", "Nc6", "Bb5", "Nf6", "O-O", "Nxe4"],
        ["d4", "Nf6", "c4", "g6", "Nc3", "Bg7", "e4", "d6"]
    ]
}

def setup_random_opening(board, level, player_color):
    if level not in OPENINGS:
        # Fallback to similar levels if specific one missing
        if level in ["Candidate", "Master", "Grandmaster", "Champion"]:
            level = "Advanced"
        else:
            return

    opening = random.choice(OPENINGS[level])

    try:
        for san_move in opening:
            # STOP if it's now player's turn
            if board.turn == player_color:
                break

            move = board.parse_san(san_move)

            if move in board.legal_moves:
                board.push(move)

    except Exception as e:
        print(f"Opening Error: {e}")
