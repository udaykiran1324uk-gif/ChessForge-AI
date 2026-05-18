import chess

AI_PROFILES = {
    "Beginner": {
        "depth": 1,
        "aggression": 0.2,
        "defense": 0.2,
        "center_control": 0.3,
        "king_safety": 0.1,
        "randomness": 0.4,
        "opening_book": False
    },
    "Easy": {
        "depth": 2,
        "aggression": 0.4,
        "defense": 0.4,
        "center_control": 0.5,
        "king_safety": 0.4,
        "randomness": 0.2,
        "opening_book": False
    },
    "Intermediate": {
        "depth": 3,
        "aggression": 0.6,
        "defense": 0.5,
        "center_control": 0.7,
        "king_safety": 0.6,
        "randomness": 0.1,
        "opening_book": True
    },
    "Hard": {
        "depth": 4,
        "aggression": 0.8,
        "defense": 0.7,
        "center_control": 0.9,
        "king_safety": 0.8,
        "randomness": 0.03,
        "opening_book": True
    },
    "Advanced": {
        "depth": 4,
        "aggression": 0.9,
        "defense": 0.8,
        "center_control": 1.0,
        "king_safety": 0.9,
        "randomness": 0.01,
        "opening_book": True
    },
    "Expert": {
        "depth": 5,
        "aggression": 1.0,
        "defense": 0.9,
        "center_control": 1.0,
        "king_safety": 1.0,
        "randomness": 0.0,
        "opening_book": True
    },
    "Candidate": {
        "depth": 5,
        "aggression": 1.1,
        "defense": 1.0,
        "center_control": 1.0,
        "king_safety": 1.0,
        "randomness": 0.0,
        "opening_book": True
    },
    "Master": {
        "depth": 6,
        "aggression": 1.2,
        "defense": 1.1,
        "center_control": 1.0,
        "king_safety": 1.0,
        "randomness": 0.0,
        "opening_book": True
    },
    "Grandmaster": {
        "depth": 6,
        "aggression": 1.3,
        "defense": 1.2,
        "center_control": 1.0,
        "king_safety": 1.0,
        "randomness": 0.0,
        "opening_book": True
    },
    "Champion": {
        "depth": 7,
        "aggression": 1.5,
        "defense": 1.3,
        "center_control": 1.0,
        "king_safety": 1.0,
        "randomness": 0.0,
        "opening_book": True
    }
}
