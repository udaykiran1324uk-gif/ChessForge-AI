import chess
import random

PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 20000
}

# Piece-Square Tables (simplified)
# Values for white, mirrored for black
PST_PAWN = [
    0,  0,  0,  0,  0,  0,  0,  0,
    50, 50, 50, 50, 50, 50, 50, 50,
    10, 10, 20, 30, 30, 20, 10, 10,
     5,  5, 10, 25, 25, 10,  5,  5,
     0,  0,  0, 20, 20,  0,  0,  0,
     5, -5,-10,  0,  0,-10, -5,  5,
     5, 10, 10,-20,-20, 10, 10,  5,
     0,  0,  0,  0,  0,  0,  0,  0
]

PST_KNIGHT = [
    -50,-40,-30,-30,-30,-30,-40,-50,
    -40,-20,  0,  0,  0,  0,-20,-40,
    -30,  0, 10, 15, 15, 10,  0,-30,
    -30,  5, 15, 20, 20, 15,  5,-30,
    -30,  0, 15, 20, 20, 15,  0,-30,
    -30,  5, 10, 15, 15, 10,  5,-30,
    -40,-20,  0,  5,  5,  0,-20,-40,
    -50,-40,-30,-30,-30,-30,-40,-50,
]

PST_BISHOP = [
    -20,-10,-10,-10,-10,-10,-10,-20,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -10,  0,  5, 10, 10,  5,  0,-10,
    -10,  5,  5, 10, 10,  5,  5,-10,
    -10,  0, 10, 10, 10, 10,  0,-10,
    -10, 10, 10, 10, 10, 10, 10,-10,
    -10,  5,  0,  0,  0,  0,  5,-10,
    -20,-10,-10,-10,-10,-10,-10,-20,
]

PST_ROOK = [
     0,  0,  0,  0,  0,  0,  0,  0,
     5, 10, 10, 10, 10, 10, 10,  5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
     0,  0,  0,  5,  5,  0,  0,  0
]

PST_QUEEN = [
    -20,-10,-10, -5, -5,-10,-10,-20,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -10,  0,  5,  5,  5,  5,  0,-10,
     -5,  0,  5,  5,  5,  5,  0, -5,
      0,  0,  5,  5,  5,  5,  0, -5,
    -10,  5,  5,  5,  5,  5,  0,-10,
    -10,  0,  5,  0,  0,  0,  0,-10,
    -20,-10,-10, -5, -5,-10,-10,-20
]

PST_KING = [
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -20,-30,-30,-40,-40,-30,-30,-20,
    -10,-20,-20,-20,-20,-20,-20,-10,
     20, 20,  0,  0,  0,  0, 20, 20,
     20, 30, 10,  0,  0, 10, 30, 20
]

PST = {
    chess.PAWN: PST_PAWN,
    chess.KNIGHT: PST_KNIGHT,
    chess.BISHOP: PST_BISHOP,
    chess.ROOK: PST_ROOK,
    chess.QUEEN: PST_QUEEN,
    chess.KING: PST_KING
}

def evaluate_board(board, profile=None):
    if board.is_checkmate():
        return -99999 if board.turn == chess.WHITE else 99999
    if board.is_stalemate() or board.is_insufficient_material():
        return 0

    score = 0
    
    # Material and Position
    for square in chess.SQUARES:
        piece = board.piece_at(square)
        if piece:
            val = PIECE_VALUES[piece.piece_type]
            
            # Position score
            pst_val = PST[piece.piece_type]
            if piece.color == chess.WHITE:
                # White uses normal index (but rank 0 is at bottom)
                # chess-python squares: a1=0, h8=63
                # Our PST is top-down, so we need to flip rank
                rank = chess.square_rank(square)
                file = chess.square_file(square)
                idx = (7 - rank) * 8 + file
                score += val + pst_val[idx]
            else:
                rank = chess.square_rank(square)
                file = chess.square_file(square)
                idx = rank * 8 + file # Flipped for black
                score -= val + pst_val[idx]
                
    # Check bonus
    if board.is_check():
        score += 20 if board.turn == chess.BLACK else -20
        
    return score

def quiescence_search(board, alpha, beta, profile):
    stand_pat = evaluate_board(board, profile)
    if stand_pat >= beta:
        return beta
    if alpha < stand_pat:
        alpha = stand_pat
        
    moves = [m for m in board.legal_moves if board.is_capture(m)]
    # MVV-LVA (Most Valuable Victim - Least Valuable Aggressor) could be added here
    
    for move in moves:
        board.push(move)
        eval = -quiescence_search(board, -beta, -alpha, profile)
        board.pop()
        
        if eval >= beta:
            return beta
        if eval > alpha:
            alpha = eval
            
    return alpha

def minimax(board, depth, alpha, beta, maximizing_player, profile):
    if depth == 0:
        return quiescence_search(board, alpha, beta, profile)
    if board.is_game_over():
        return evaluate_board(board, profile)

    moves = sorted(
        board.legal_moves,
        key=lambda m: (board.is_capture(m), PIECE_VALUES.get(board.piece_at(m.to_square).piece_type if board.piece_at(m.to_square) else 0)),
        reverse=True
    )

    if maximizing_player:
        max_eval = -float('inf')
        for move in moves:
            board.push(move)
            eval = minimax(board, depth - 1, alpha, beta, False, profile)
            board.pop()
            max_eval = max(max_eval, eval)
            alpha = max(alpha, eval)
            if beta <= alpha:
                break
        return max_eval
    else:
        min_eval = float('inf')
        for move in moves:
            board.push(move)
            eval = minimax(board, depth - 1, alpha, beta, True, profile)
            board.pop()
            min_eval = min(min_eval, eval)
            beta = min(beta, eval)
            if beta <= alpha:
                break
        return min_eval

def get_best_move(board, profile, blunder_chance=0):
    if blunder_chance > 0 and random.random() < blunder_chance:
        return random.choice(list(board.legal_moves))

    depth = profile.get("depth", 3)
    best_move = None
    moves = list(board.legal_moves)
    random.shuffle(moves)
    
    moves.sort(key=lambda m: (board.is_capture(m), PIECE_VALUES.get(board.piece_at(m.to_square).piece_type if board.piece_at(m.to_square) else 0)), reverse=True)

    if board.turn == chess.WHITE:
        max_eval = -float('inf')
        for move in moves:
            board.push(move)
            eval = minimax(board, depth - 1, -float('inf'), float('inf'), False, profile)
            board.pop()
            if eval > max_eval:
                max_eval = eval
                best_move = move
    else:
        min_eval = float('inf')
        for move in moves:
            board.push(move)
            eval = minimax(board, depth - 1, -float('inf'), float('inf'), True, profile)
            board.pop()
            if eval < min_eval:
                min_eval = eval
                best_move = move
    
    return best_move if best_move else random.choice(list(board.legal_moves))
