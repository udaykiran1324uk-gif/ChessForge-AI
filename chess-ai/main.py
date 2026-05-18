import pygame
import chess
import os
from board import draw_board, draw_pieces, draw_board_custom, draw_pieces_custom
from ai import get_best_move, evaluate_board
from utils import (
    register_user, login_user, update_user_progress, 
    save_replay, LEVELS, AI_DEPTHS, AI_BLUNDERS,
    update_player_style
)
from ai_profiles import AI_PROFILES
from openings import setup_random_opening

# Initialize Pygame
pygame.init()

# Constants
SIDEBAR_WIDTH = 320
MIN_WIDTH = 1200
MIN_HEIGHT = 800

# Colors
BG_COLOR = (25, 25, 25)
SIDEBAR_COLOR = (28, 28, 32)
HIGHLIGHT_SELECTED = (50, 200, 255, 150)
HIGHLIGHT_MOVE = (50, 255, 100, 150)
TEXT_COLOR = (240, 240, 240)

# Fonts
font_main = pygame.font.SysFont("Segoe UI", 24)
font_small = pygame.font.SysFont("Segoe UI", 18)
font_title = pygame.font.SysFont("Segoe UI", 48, bold=True)

class Button:
    def __init__(self, x, y, w, h, text, color=(60, 60, 60), hover_color=(80, 80, 80)):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text
        self.color = color
        self.hover_color = hover_color

    def draw(self, screen):
        mouse = pygame.mouse.get_pos()
        current_color = self.hover_color if self.rect.collidepoint(mouse) else self.color
        
        # Shadow/Glow effect
        shadow = pygame.Surface((self.rect.width + 8, self.rect.height + 8), pygame.SRCALPHA)
        pygame.draw.rect(shadow, (0, 0, 0, 80), shadow.get_rect(), border_radius=12)
        screen.blit(shadow, (self.rect.x - 4, self.rect.y - 4))

        pygame.draw.rect(screen, current_color, self.rect, border_radius=12)
        pygame.draw.rect(screen, (100, 100, 100), self.rect, 2, border_radius=12)
        
        text_surf = font_main.render(self.text, True, TEXT_COLOR)
        text_rect = text_surf.get_rect(center=self.rect.center)
        screen.blit(text_surf, text_rect)

    def is_clicked(self, pos):
        return self.rect.collidepoint(pos)

class TextInput:
    def __init__(self, x, y, w, h, label, is_password=False):
        self.rect = pygame.Rect(x, y, w, h)
        self.label = label
        self.text = ""
        self.active = False
        self.is_password = is_password
        self.show_password = False
        self.eye_rect = pygame.Rect(x + w - 40, y + 10, 30, 30)

    def draw(self, screen):
        color = (100, 200, 255) if self.active else (100, 100, 100)
        pygame.draw.rect(screen, color, self.rect, 2, border_radius=8)
        
        display_text = self.text if (not self.is_password or self.show_password) else "*" * len(self.text)
        text_surf = font_main.render(display_text, True, TEXT_COLOR)
        screen.blit(text_surf, (self.rect.x + 10, self.rect.y + 10))
        
        label_surf = font_small.render(self.label, True, (150, 150, 150))
        screen.blit(label_surf, (self.rect.x, self.rect.y - 25))
        
        if self.is_password:
            eye_color = (200, 200, 200) if self.show_password else (100, 100, 100)
            pygame.draw.circle(screen, eye_color, self.eye_rect.center, 10, 2)
            pygame.draw.circle(screen, eye_color, self.eye_rect.center, 4)

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.is_password and self.eye_rect.collidepoint(event.pos):
                self.show_password = not self.show_password
            else:
                self.active = self.rect.collidepoint(event.pos)
        if event.type == pygame.KEYDOWN and self.active:
            if event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            else:
                if event.unicode.isprintable():
                    self.text += event.unicode

def load_images(sq_size):
    base_dir = os.path.dirname(os.path.abspath(__file__))
    pieces = ['wp','bp','wr','br','wn','bn','wb','bb','wq','bq','wk','bk']
    images = {}
    for piece in pieces:
        img_path = os.path.join(base_dir, 'pieces', f'{piece}.png')
        try:
            img = pygame.image.load(img_path)
            images[piece] = pygame.transform.smoothscale(img, (int(sq_size * 0.92), int(sq_size * 0.92)))
        except:
            pass
    return images

def main():
    screen = pygame.display.set_mode((MIN_WIDTH, MIN_HEIGHT), pygame.RESIZABLE)
    pygame.display.set_caption("AI Chess")
    
    fullscreen = False
    state = "ACCOUNT" # ACCOUNT, MENU, LEVEL_SELECT, COLOR_SELECT, GAME, REPLAY_SELECT, REPLAY, INSTRUCTIONS
    current_user = None
    username_input = TextInput(MIN_WIDTH//2 - 150, 300, 300, 50, "Username")
    password_input = TextInput(MIN_WIDTH//2 - 150, 380, 300, 50, "Password", is_password=True)
    account_msg = ""
    
    board = chess.Board()
    selected_square = None
    ai_enabled = True
    current_level_name = "Beginner"
    ai_depth = 1
    current_blunder_chance = 0.3
    current_ai_profile = AI_PROFILES["Beginner"]
    player_color = chess.WHITE
    
    show_hints = True
    hints_remaining = 5
    best_move_hint = None
    captured_pieces = {"w": [], "b": []}
    promotion_pending = None
    promotion_animation = 0
    san_history = []
    move_log = []
    last_move = None
    
    replay_index = 0
    replay_speed = 1000 
    last_replay_tick = 0
    
    # New game state
    show_moves = True
    history_scroll = 0
    replay_paused = False
    current_start_fen = chess.STARTING_FEN
    
    clock = pygame.time.Clock()
    running = True

    AI_MOVE_EVENT = pygame.USEREVENT + 1
    pygame.time.set_timer(AI_MOVE_EVENT, 500)

    while running:
        width, height = screen.get_size()
        margin = 30
        eval_bar_width = 25
        available_board_width = width - SIDEBAR_WIDTH - eval_bar_width - (margin * 3)
        available_board_height = height - (margin * 2)
        
        board_size = min(available_board_width, available_board_height)
        sq_size = max(40, board_size // 8)
        board_size = sq_size * 8
        
        eval_bar_x = margin
        eval_bar_y = (height - board_size) // 2
        board_x = eval_bar_x + eval_bar_width + margin
        board_y = (height - board_size) // 2
        
        images = load_images(sq_size)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            
            # Scroll handling for move history
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 4: # Scroll up
                    history_scroll = max(0, history_scroll - 1)
                elif event.button == 5: # Scroll down
                    history_scroll += 1
            
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F11:
                    fullscreen = not fullscreen
                    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN) if fullscreen else pygame.display.set_mode((MIN_WIDTH, MIN_HEIGHT), pygame.RESIZABLE)

            if event.type == AI_MOVE_EVENT:
                if (
                    state == "GAME"
                    and ai_enabled
                    and board.turn != player_color
                    and not board.is_game_over()
                    and not promotion_pending
                ):
                    best_move = get_best_move(
                        board,
                        current_ai_profile,
                        current_blunder_chance
                    )
                    if best_move:
                        if board.is_capture(best_move):
                            target = board.piece_at(best_move.to_square)
                            if target:
                                captured_pieces[
                                    "w" if target.color == chess.WHITE else "b"
                                ].append(target.symbol().lower())
                        san_history.append(board.san(best_move))
                        move_log.append(best_move.uci())
                        last_move = best_move
                        board.push(best_move)
                        best_move_hint = None

            if state == "ACCOUNT":
                username_input.handle_event(event)
                password_input.handle_event(event)
                if event.type == pygame.MOUSEBUTTONDOWN:
                    pos = pygame.mouse.get_pos()
                    btn_login = Button(width//2 - 150, 480, 140, 50, "Login")
                    btn_register = Button(width//2 + 10, 480, 140, 50, "Register")
                    btn_exit = Button(width//2 - 150, 540, 300, 50, "Exit Application", color=(100, 40, 40))
                    if btn_login.is_clicked(pos):
                        user, msg = login_user(username_input.text, password_input.text)
                        if user:
                            current_user = {"username": username_input.text, **user}
                            state = "MENU"
                        account_msg = msg
                    if btn_register.is_clicked(pos):
                        success, msg = register_user(username_input.text, password_input.text)
                        account_msg = msg
                    if btn_exit.is_clicked(pos):
                        running = False

            elif state == "MENU":
                if event.type == pygame.MOUSEBUTTONDOWN:
                    pos = pygame.mouse.get_pos()
                    btn_start_ai = Button(width//2 - 150, 200, 300, 60, "Player vs AI ")
                    btn_start_pvp = Button(width//2 - 150, 280, 300, 60, "Local Multiplayer")
                    btn_instructions = Button(width//2 - 150, 360, 300, 60, "Instructions")
                    btn_view_replays = Button(width//2 - 150, 440, 300, 60, "View Replays")
                    btn_logout = Button(width//2 - 150, 520, 300, 60, "Logout")
                    
                    if btn_start_ai.is_clicked(pos):
                        state = "LEVEL_SELECT"
                    if btn_start_pvp.is_clicked(pos):
                        ai_enabled = False
                        player_color = chess.WHITE
                        state = "GAME"
                        board.reset()
                        current_start_fen = board.fen()
                        hints_remaining = 5
                        captured_pieces = {"w": [], "b": []}
                        san_history = []
                        move_log = []
                    if btn_instructions.is_clicked(pos):
                        state = "INSTRUCTIONS"
                        history_scroll = 0
                    if btn_view_replays.is_clicked(pos):
                        if current_user and current_user.get("replays"):
                            state = "REPLAY_SELECT"
                    if btn_logout.is_clicked(pos):
                        current_user = None
                        state = "ACCOUNT"
                        account_msg = ""

            elif state == "INSTRUCTIONS":
                if event.type == pygame.MOUSEBUTTONDOWN:
                    pos = pygame.mouse.get_pos()
                    btn_back = Button(width//2 - 150, height - 80, 300, 50, "Back")
                    if btn_back.is_clicked(pos):
                        state = "MENU"

            elif state == "LEVEL_SELECT":
                if event.type == pygame.MOUSEBUTTONDOWN:
                    pos = pygame.mouse.get_pos()
                    for i, level in enumerate(LEVELS):
                        if i <= current_user["level"]:
                            btn_rect = pygame.Rect(width//2 - 150, 150 + i * 50, 300, 40)
                            if btn_rect.collidepoint(pos):
                                current_level_name = level
                                ai_depth = AI_DEPTHS[level]
                                current_blunder_chance = AI_BLUNDERS[level]
                                current_ai_profile = AI_PROFILES.get(level, AI_PROFILES["Beginner"])
                                state = "COLOR_SELECT"
                    btn_back = Button(width//2 - 150, height - 100, 300, 50, "Back")
                    if btn_back.is_clicked(pos):
                        state = "MENU"

            elif state == "COLOR_SELECT":
                if event.type == pygame.MOUSEBUTTONDOWN:
                    pos = pygame.mouse.get_pos()
                    btn_white = Button(width//2 - 150, 300, 300, 60, "Play as White")
                    btn_black = Button(width//2 - 150, 380, 300, 60, "Play as Black")
                    btn_back = Button(width//2 - 150, 460, 300, 60, "Back")
                    if btn_white.is_clicked(pos):
                        player_color = chess.WHITE
                        ai_enabled = True
                        state = "GAME"
                        board.reset()
                        current_start_fen = chess.STARTING_FEN
                        setup_random_opening(board, current_level_name, player_color)
                        hints_remaining = 5
                        captured_pieces = {"w": [], "b": []}
                        san_history = []
                        move_log = []
                        # Correctly reconstruct SAN and move log from opening stack
                        temp_b = chess.Board()
                        for m in board.move_stack:
                            san_history.append(temp_b.san(m))
                            move_log.append(m.uci())
                            temp_b.push(m)
                    if btn_black.is_clicked(pos):
                        player_color = chess.BLACK
                        ai_enabled = True
                        state = "GAME"
                        board.reset()
                        current_start_fen = chess.STARTING_FEN
                        setup_random_opening(board, current_level_name, player_color)
                        hints_remaining = 5
                        captured_pieces = {"w": [], "b": []}
                        san_history = []
                        move_log = []
                        temp_b = chess.Board()
                        for m in board.move_stack:
                            san_history.append(temp_b.san(m))
                            move_log.append(m.uci())
                            temp_b.push(m)
                    if btn_back.is_clicked(pos):
                        state = "LEVEL_SELECT"

            elif state == "GAME":
                if event.type == pygame.MOUSEBUTTONDOWN:
                    pos = pygame.mouse.get_pos()
                    if promotion_pending:
                        popup_x, popup_y = width // 2 - 140, height // 2 - 50
                        for i, (text, p_type) in enumerate([("q", chess.QUEEN), ("r", chess.ROOK), ("b", chess.BISHOP), ("n", chess.KNIGHT)]):
                            rect = pygame.Rect(popup_x + 15 + i * 65, popup_y + 40, 55, 55)
                            if rect.collidepoint(pos):
                                from_sq, to_sq = promotion_pending
                                move = chess.Move(from_sq, to_sq, promotion=p_type)
                                if move in board.legal_moves:
                                    if best_move_hint and move == best_move_hint:
                                        hints_remaining -= 1
                                    best_move_hint = None

                                    # Track capture before pushing move
                                    if board.is_capture(move):
                                        target = board.piece_at(to_sq)
                                        if target: captured_pieces["w" if target.color == chess.WHITE else "b"].append(target.symbol().lower())
                                    
                                    san_history.append(board.san(move))
                                    move_log.append(move.uci())
                                    last_move = move
                                    board.push(move)
                                promotion_pending = None
                                break
                        continue

                    padding = 20
                    sidebar_x = width - SIDEBAR_WIDTH
                    button_width = (SIDEBAR_WIDTH - (padding * 3)) // 2
                    button_height = 45

                    btn_undo = Button(sidebar_x + padding, height - 235, button_width, button_height, "Undo")
                    btn_reset = Button(sidebar_x + padding * 2 + button_width, height - 235, button_width, button_height, "Reset")
                    btn_show_moves = Button(sidebar_x + padding, height - 180, SIDEBAR_WIDTH - (padding * 2), button_height, f"Move Hints: {'ON' if show_moves else 'OFF'}")
                    btn_hint = Button(sidebar_x + padding, height - 125, SIDEBAR_WIDTH - (padding * 2), button_height, "Hint")
                    btn_menu = Button(sidebar_x + padding, height - 70, SIDEBAR_WIDTH - (padding * 2), button_height, "Menu")
                    
                    if btn_hint.is_clicked(pos) and hints_remaining > 0 and not board.is_game_over():
                        best_move_hint = get_best_move(board, current_ai_profile)
                    
                    if btn_show_moves.is_clicked(pos):
                        show_moves = not show_moves
                        best_move_hint = None # Clear hint if toggling hints
                    if btn_undo.is_clicked(pos) and not board.is_game_over():
                        def undo_move():
                            if board.move_stack:
                                move = board.move_stack[-1]
                                if board.is_capture(move):
                                    # Need to find which piece was captured to remove it from list
                                    # Since we don't know the exact piece symbol easily after capture, 
                                    # it's better to reconstruct captured pieces from move_log
                                    pass 
                                board.pop()
                                if san_history: san_history.pop()
                                if move_log: move_log.pop()
                                return True
                            return False

                        if undo_move():
                            if ai_enabled and board.turn != player_color:
                                undo_move()
                            
                            # Reconstruct captured pieces to stay accurate
                            temp_b = chess.Board(current_start_fen)
                            captured_pieces = {"w": [], "b": []}
                            for m_uci in move_log:
                                m = chess.Move.from_uci(m_uci)
                                if temp_b.is_capture(m):
                                    target = temp_b.piece_at(m.to_square)
                                    if target:
                                        captured_pieces["w" if target.color == chess.WHITE else "b"].append(target.symbol().lower())
                                    elif temp_b.is_en_passant(m):
                                        captured_pieces["w" if temp_b.turn == chess.BLACK else "b"].append('p')
                                temp_b.push(m)
                            last_move = board.move_stack[-1] if board.move_stack else None
                    if btn_reset.is_clicked(pos):
                        board.reset()
                        san_history, move_log, captured_pieces = [], [], {"w": [], "b": []}
                        hints_remaining = 5
                        last_move = None
                        promotion_pending = None
                        best_move_hint = None
                    if btn_menu.is_clicked(pos):
                        state = "MENU"
                    
                    if board_x <= pos[0] <= board_x + board_size and board_y <= pos[1] <= board_y + board_size:
                        if not ai_enabled or board.turn == player_color:
                            col, row = (pos[0] - board_x) // sq_size, (pos[1] - board_y) // sq_size
                            square = chess.square(col, 7 - row) if player_color == chess.WHITE else chess.square(7 - col, row)
                            if selected_square is None:
                                piece = board.piece_at(square)
                                if piece and piece.color == board.turn: selected_square = square
                            else:
                                move = chess.Move(selected_square, square)
                                # Basic promotion check
                                piece = board.piece_at(selected_square)
                                if piece and piece.piece_type == chess.PAWN and chess.square_rank(square) in [0, 7]:
                                    # Check if ANY promotion move to this square is legal
                                    is_legal_promo = any(chess.Move(selected_square, square, promotion=p) in board.legal_moves for p in [chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT])
                                    if is_legal_promo:
                                        promotion_pending = (selected_square, square)
                                        promotion_animation = 0
                                        selected_square = None
                                    else:
                                        selected_square = None
                                elif move in board.legal_moves:
                                    # Analyze player style
                                    piece = board.piece_at(selected_square)
                                    if piece:
                                        if piece.piece_type == chess.QUEEN:
                                            update_player_style(current_user["username"], "queen_attack")
                                        if piece.piece_type == chess.PAWN:
                                            update_player_style(current_user["username"], "pawn_rush")
                                        if board.is_capture(move):
                                            update_player_style(current_user["username"], "aggressive")

                                    if best_move_hint and move == best_move_hint:
                                        hints_remaining -= 1
                                    best_move_hint = None

                                    if board.is_capture(move):
                                        target = board.piece_at(move.to_square)
                                        if target: captured_pieces["w" if target.color == chess.WHITE else "b"].append(target.symbol().lower())
                                    san_history.append(board.san(move))
                                    move_log.append(move.uci())
                                    last_move = move
                                    board.push(move)
                                    selected_square = None
                                else:
                                    selected_square = None

            elif state == "REPLAY_SELECT":
                if event.type == pygame.MOUSEBUTTONDOWN:
                    pos = pygame.mouse.get_pos()
                    replays = current_user.get("replays", [])[-10:]
                    for i, replay in enumerate(replays):
                        btn_rect = pygame.Rect(width//2 - 150, 150 + i * 50, 300, 40)
                        if btn_rect.collidepoint(pos):
                            if isinstance(replay, dict):
                                move_log = replay.get("moves", [])
                                board = chess.Board(replay.get("start_fen", chess.STARTING_FEN))
                            else:
                                # Legacy support for old move-only replays
                                move_log = replay
                                board.reset()
                            replay_index = 0
                            last_replay_tick = pygame.time.get_ticks()
                            captured_pieces = {"w": [], "b": []}
                            san_history = []
                            state = "REPLAY"
                    btn_back = Button(width//2 - 150, height - 100, 300, 50, "Back")
                    if btn_back.is_clicked(pos): state = "MENU"

            elif state == "REPLAY":
                if event.type == pygame.MOUSEBUTTONDOWN:
                    pos = pygame.mouse.get_pos()
                    padding = 20
                    sidebar_x = width - SIDEBAR_WIDTH
                    button_height = 45
                    btn_stop = Button(sidebar_x + padding, height - 125, SIDEBAR_WIDTH - (padding * 2), button_height, "Resume Replay" if replay_paused else "Stop Replay")
                    btn_exit = Button(sidebar_x + padding, height - 70, SIDEBAR_WIDTH - (padding * 2), button_height, "Exit Replay")
                    if btn_stop.is_clicked(pos):
                        replay_paused = not replay_paused
                    if btn_exit.is_clicked(pos):
                        state = "MENU"

        # Replay Playback Logic
        if state == "REPLAY" and replay_index < len(move_log) and not replay_paused:
            if pygame.time.get_ticks() - last_replay_tick > replay_speed:
                move = chess.Move.from_uci(move_log[replay_index])
                if board.is_pseudo_legal(move):
                    if board.is_capture(move):
                        target = board.piece_at(move.to_square)
                        if target: captured_pieces["w" if target.color == chess.WHITE else "b"].append(target.symbol().lower())
                    san_history.append(board.san(move))
                    last_move = move
                    board.push(move)
                replay_index += 1
                last_replay_tick = pygame.time.get_ticks()

        # Update Progress on Win
        if state == "GAME" and board.is_game_over() and move_log:
            res = board.result()
            win = (player_color == chess.WHITE and res == "1-0") or (player_color == chess.BLACK and res == "0-1")
            if win and ai_enabled:
                lvl_idx = LEVELS.index(current_level_name)
                if update_user_progress(current_user["username"], lvl_idx + 1):
                    current_user["level"] = lvl_idx + 1
            
            save_replay(current_user["username"], move_log, current_start_fen)
            current_user.setdefault("replays", []).append({
                "moves": move_log,
                "start_fen": current_start_fen
            })
            move_log = []

        # Rendering
        screen.fill(BG_COLOR)
        if state == "ACCOUNT":
            title = font_title.render("CHESS AI", True, TEXT_COLOR)
            screen.blit(title, (width//2 - title.get_width()//2, 100))
            username_input.draw(screen)
            password_input.draw(screen)
            btn_login = Button(width//2 - 150, 480, 140, 50, "Login")
            btn_register = Button(width//2 + 10, 480, 140, 50, "Register")
            btn_exit = Button(width//2 - 150, 540, 300, 50, "Exit Application", color=(100, 40, 40))
            btn_login.draw(screen); btn_register.draw(screen); btn_exit.draw(screen)
            if account_msg:
                msg_surf = font_small.render(account_msg, True, (255, 100, 100) if "successful" not in account_msg.lower() else (100, 255, 100))
                screen.blit(msg_surf, (width//2 - msg_surf.get_width()//2, 435))
        
        elif state == "MENU":
            title = font_title.render(f"Hi, {current_user['username']}!", True, TEXT_COLOR)
            screen.blit(title, (width//2 - title.get_width()//2, 80))
            btn_start_ai = Button(width//2 - 150, 200, 300, 60, "Player vs AI")
            btn_start_pvp = Button(width//2 - 150, 280, 300, 60, "Multiplayer")
            btn_instructions = Button(width//2 - 150, 360, 300, 60, "Instructions")
            btn_view_replays = Button(width//2 - 150, 440, 300, 60, "Replays")
            btn_logout = Button(width//2 - 150, 520, 300, 60, "Logout")
            btn_start_ai.draw(screen); btn_start_pvp.draw(screen); btn_instructions.draw(screen); btn_view_replays.draw(screen); btn_logout.draw(screen)

        elif state == "INSTRUCTIONS":
            title = font_title.render("Chess Instructions", True, TEXT_COLOR)
            screen.blit(title, (width//2 - title.get_width()//2, 30))
            
            inst_rect = pygame.Rect(width//2 - 400, 100, 800, height - 200)
            pygame.draw.rect(screen, (35, 35, 40), inst_rect, border_radius=15)
            pygame.draw.rect(screen, (70, 70, 90), inst_rect, 2, border_radius=15)
            
            instructions_text = [
                ("Objective of the Game", True),
                ("The goal of chess is to checkmate your opponent’s king.", False),
                ("Checkmate means: The king is under attack (check) and cannot escape.", False),
                ("", False),
                ("Starting the Game", True),
                ("- Chess is played between 2 players (White and Black).", False),
                ("- White always moves first. Players take turns moving one piece at a time.", False),
                ("", False),
                ("Piece Movements", True),
                ("PAWN: Moves forward 1 square (or 2 on first move). Captures diagonally.", False),
                ("ROOK: Moves horizontally or vertically any number of squares.", False),
                ("BISHOP: Moves diagonally any number of squares.", False),
                ("KNIGHT: Moves in an 'L' shape and can jump over pieces.", False),
                ("QUEEN: Strongest piece. Combined moves of Rook and Bishop.", False),
                ("KING: Moves 1 square in any direction. Cannot move into check.", False),
                ("", False),
                ("Special Rules", True),
                ("CASTLING: Special move involving King and Rook for safety.", False),
                ("EN PASSANT: Special diagonal pawn capture 'in passing'.", False),
                ("PROMOTION: Pawn reaching the end can become Queen, Rook, Bishop, or Knight.", False),
                ("", False),
                ("Game Situations", True),
                ("CHECK: King is under attack and must be protected immediately.", False),
                ("CHECKMATE: King is in check and no legal move can save it. Game ends.", False),
                ("STALEMATE: No legal moves but NOT in check. Game results in a Draw.", False),
                ("", False),
                ("Draw Rules", True),
                ("1. Stalemate (No legal moves).", False),
                ("2. Threefold Repetition (Same position 3 times).", False),
                ("3. Fifty-Move Rule (No capture/pawn move for 50 turns).", False),
                ("4. Insufficient Material (Not enough pieces left to mate).", False),
                ("", False),
                ("Strategy Tips", True),
                ("- Control the center of the board.", False),
                ("- Protect your king and develop pieces early.", False),
                ("- Do not move the queen too early.", False)
            ]
            
            # Scrollable rendering
            start_y = 120 - (history_scroll * 25)
            for text, is_bold in instructions_text:
                if 100 < start_y < height - 120:
                    color = (255, 255, 255) if is_bold else (200, 200, 200)
                    font = font_main if is_bold else font_small
                    surf = font.render(text, True, color)
                    screen.blit(surf, (inst_rect.x + 20, start_y))
                start_y += 30 if is_bold else 25
            
            btn_back = Button(width//2 - 150, height - 80, 300, 50, "Back")
            btn_back.draw(screen)

        elif state == "LEVEL_SELECT":
            for i, level in enumerate(LEVELS):
                locked = i > current_user["level"]
                btn_rect = pygame.Rect(width//2 - 150, 150 + i * 50, 300, 40)
                pygame.draw.rect(screen, (40, 40, 40) if locked else (60, 60, 60), btn_rect, border_radius=8)
                txt = font_main.render(level + (" (Locked)" if locked else ""), True, (100,100,100) if locked else TEXT_COLOR)
                screen.blit(txt, (btn_rect.centerx - txt.get_width()//2, btn_rect.centery - txt.get_height()//2))
            btn_back = Button(width//2 - 150, height - 100, 300, 50, "Back")
            btn_back.draw(screen)

        elif state == "COLOR_SELECT":
            btn_white = Button(width//2 - 150, 300, 300, 60, "White")
            btn_black = Button(width//2 - 150, 380, 300, 60, "Black")
            btn_back = Button(width//2 - 150, 460, 300, 60, "Back")
            btn_white.draw(screen); btn_black.draw(screen); btn_back.draw(screen)

        elif state in ["GAME", "REPLAY"]:
            # Board
            board_surf = pygame.Surface((board_size, board_size))
            draw_board_custom(board_surf, sq_size, font_small, player_color)
            
            # Highlight last move
            if last_move:
                for sq in [last_move.from_square, last_move.to_square]:
                    c, r = chess.square_file(sq), 7 - chess.square_rank(sq)
                    if player_color == chess.BLACK: c, r = 7 - c, 7 - r
                    s = pygame.Surface((sq_size, sq_size), pygame.SRCALPHA)
                    s.fill((255, 255, 0, 80)) # Soft yellow for last move
                    board_surf.blit(s, (c * sq_size, r * sq_size))

            if selected_square is not None:
                c, r = chess.square_file(selected_square), 7 - chess.square_rank(selected_square)
                if player_color == chess.BLACK: c, r = 7 - c, 7 - r
                s = pygame.Surface((sq_size, sq_size), pygame.SRCALPHA); s.fill(HIGHLIGHT_SELECTED)
                board_surf.blit(s, (c * sq_size, r * sq_size))
                
                # Show legal moves if enabled
                if show_moves:
                    for move in board.legal_moves:
                        if move.from_square == selected_square:
                            tc, tr = chess.square_file(move.to_square), 7 - chess.square_rank(move.to_square)
                            if player_color == chess.BLACK: tc, tr = 7 - tc, 7 - tr
                            
                            # Draw a small semi-transparent dot for legal moves
                            center = (tc * sq_size + sq_size // 2, tr * sq_size + sq_size // 2)
                            if board.piece_at(move.to_square):
                                # If it's a capture, draw a ring
                                pygame.draw.circle(board_surf, (0, 0, 0, 30), center, sq_size // 2 - 5, 5)
                            else:
                                # Normal move dot
                                pygame.draw.circle(board_surf, (0, 0, 0, 30), center, 8)
            draw_pieces_custom(board_surf, board, images, sq_size, player_color)
            screen.blit(board_surf, (board_x, board_y))
            
            # ================= SIDEBAR =================
            sidebar_x = width - SIDEBAR_WIDTH
            pygame.draw.rect(screen, SIDEBAR_COLOR, (sidebar_x, 0, SIDEBAR_WIDTH, height))

            padding = 20
            current_y = 20

            # ================= MOVE HISTORY =================
            history_title = font_main.render("Move History", True, TEXT_COLOR)
            screen.blit(history_title, (sidebar_x + padding, current_y))

            current_y += 40
            history_height = 220 # Smaller history box

            history_rect = pygame.Rect(
                sidebar_x + padding,
                current_y,
                SIDEBAR_WIDTH - (padding * 2),
                history_height
            )

            pygame.draw.rect(screen, (35, 35, 45), history_rect, border_radius=12)
            pygame.draw.rect(screen, (70, 70, 90), history_rect, 2, border_radius=12)

            # Draw moves inside history box (with scrolling)
            move_y = current_y + 10
            num_pairs = (len(san_history) + 1) // 2
            max_scroll = max(0, num_pairs - 8) # Show 8 pairs
            history_scroll = min(history_scroll, max_scroll)
            
            for i in range(history_scroll, min(num_pairs, history_scroll + 8)):
                m_idx = i * 2
                w_m = san_history[m_idx]
                b_m = san_history[m_idx+1] if m_idx+1 < len(san_history) else ""
                move_txt = font_small.render(f"{i+1}. {w_m}  {b_m}", True, TEXT_COLOR)
                screen.blit(move_txt, (sidebar_x + padding + 10, move_y))
                move_y += 24 # Spacing

            current_y += history_height + 20

            # ================= CAPTURED PIECES (in gap) =================
            if state in ["GAME", "REPLAY"]:
                gap_x = board_x + board_size + 5
                gap_w = sidebar_x - gap_x - 5
                
                if gap_w > 60:
                    for idx, (color, label) in enumerate([("w", "White"), ("b", "Black")]):
                        cap_rect = pygame.Rect(
                            gap_x + 5,
                            board_y + 20 + idx * 300,
                            gap_w - 10,
                            280
                        )

                        pygame.draw.rect(screen, (40, 40, 45), cap_rect, border_radius=10)
                        pygame.draw.rect(screen, (60, 60, 75), cap_rect, 2, border_radius=10)

                        title = font_small.render(f"{label}:", True, (180, 180, 180))
                        screen.blit(title, (cap_rect.x + 5, cap_rect.y + 5))

                        # Draw captured pieces in a grid inside the box
                        for i, p_sym in enumerate(captured_pieces[color]):
                            piece_key = color + p_sym
                            if piece_key in images:
                                # Adjust size based on gap width
                                p_size = min(32, (cap_rect.width - 10) // 2)
                                small_img = pygame.transform.smoothscale(images[piece_key], (p_size, p_size))
                                
                                # Grid layout based on box width
                                cols = max(1, (cap_rect.width - 10) // (p_size + 2))
                                row = i // cols
                                col_in_row = i % cols
                                screen.blit(
                                    small_img,
                                    (cap_rect.x + 5 + col_in_row * (p_size + 2), cap_rect.y + 35 + row * (p_size + 2))
                                )

            # Status and Check Alert
            if state == "GAME" and board.is_check() and not board.is_game_over():
                check_surf = font_main.render("CHEQUE!", True, (255, 50, 50))
                screen.blit(check_surf, (sidebar_x + padding, current_y))
                current_y += 35

            if state == "GAME":
                # Draw Hint Arrow if hint active
                if best_move_hint:
                    f_col, f_row = chess.square_file(best_move_hint.from_square), 7 - chess.square_rank(best_move_hint.from_square)
                    t_col, t_row = chess.square_file(best_move_hint.to_square), 7 - chess.square_rank(best_move_hint.to_square)
                    if player_color == chess.BLACK:
                        f_col, f_row = 7 - f_col, 7 - f_row
                        t_col, t_row = 7 - t_col, 7 - t_row
                    pygame.draw.rect(board_surf, (255, 255, 0, 100), (f_col * sq_size, f_row * sq_size, sq_size, sq_size), 4)
                    pygame.draw.circle(board_surf, (255, 255, 0), (t_col * sq_size + sq_size//2, t_row * sq_size + sq_size//2), 15, 3)
                    screen.blit(board_surf, (board_x, board_y))

            # ================= BUTTONS =================
            button_width = (SIDEBAR_WIDTH - (padding * 3)) // 2
            button_height = 45

            if state == "GAME":
                is_over = board.is_game_over()
                btn_undo = Button(sidebar_x + padding, height - 235, button_width, button_height, "Undo", color=(60,60,60) if is_over else (50,50,50))
                btn_reset = Button(sidebar_x + padding * 2 + button_width, height - 235, button_width, button_height, "Reset")
                btn_show_moves = Button(sidebar_x + padding, height - 180, SIDEBAR_WIDTH - (padding * 2), button_height, f"Move Hints: {'ON' if show_moves else 'OFF'}")
                btn_hint = Button(sidebar_x + padding, height - 125, SIDEBAR_WIDTH - (padding * 2), button_height, f"Get Hint ({hints_remaining} left)" if not is_over else "Hint Disabled", color=(60,60,60) if is_over else (50,50,50))
                btn_menu = Button(sidebar_x + padding, height - 70, SIDEBAR_WIDTH - (padding * 2), button_height, "Menu")
                
                btn_undo.draw(screen); btn_reset.draw(screen); btn_show_moves.draw(screen); btn_hint.draw(screen); btn_menu.draw(screen)
            
            elif state == "REPLAY":
                btn_stop = Button(sidebar_x + padding, height - 125, SIDEBAR_WIDTH - (padding * 2), button_height, "Resume Replay" if replay_paused else "Stop Replay", color=(100, 40, 40))
                btn_exit = Button(sidebar_x + padding, height - 70, SIDEBAR_WIDTH - (padding * 2), button_height, "Exit Replay", color=(40, 40, 40))
                btn_stop.draw(screen); btn_exit.draw(screen)

            # Game Over / Cheque Mate Overlay
            if board.is_game_over():
                overlay = pygame.Surface((width, height), pygame.SRCALPHA)
                overlay.fill((0, 0, 0, 180))
                screen.blit(overlay, (0, 0))
                
                res = board.result()
                if board.is_checkmate():
                    winner = "WHITE" if board.turn == chess.BLACK else "BLACK"
                    msg = f"CHEQUE MATE! {winner} WINS"
                else:
                    msg = f"GAME OVER: {res}"
                
                msg_surf = font_title.render(msg, True, (255, 255, 255))
                screen.blit(msg_surf, (width//2 - msg_surf.get_width()//2, height//2 - 100))
                
                comp_surf = font_main.render("Game Completed", True, (100, 255, 100))
                screen.blit(comp_surf, (width//2 - comp_surf.get_width()//2, height//2 - 20))
                
                btn_return = Button(width//2 - 150, height//2 + 50, 300, 60, "Return to Menu")
                btn_return.draw(screen)
                if event.type == pygame.MOUSEBUTTONDOWN and btn_return.is_clicked(event.pos):
                    state = "MENU"

            # Promotion Popup
            if promotion_pending:
                if promotion_animation < 1:
                    promotion_animation += 0.08
                
                overlay = pygame.Surface((width, height), pygame.SRCALPHA)
                overlay.fill((0, 0, 0, 180))
                screen.blit(overlay, (0, 0))
                
                scale = min(promotion_animation, 1)
                popup_w, popup_h = int(280 * scale), int(100 * scale)
                popup_x, popup_y = width // 2 - popup_w // 2, height // 2 - popup_h // 2
                
                pygame.draw.rect(screen, (45, 45, 45), (popup_x, popup_y, popup_w, popup_h), border_radius=15)
                
                if scale > 0.8:
                    title = font_small.render("Choose Promotion", True, (255, 255, 255))
                    screen.blit(title, (popup_x + 50, popup_y + 10))
                    
                    for i, (text, _) in enumerate([("q", chess.QUEEN), ("r", chess.ROOK), ("b", chess.BISHOP), ("n", chess.KNIGHT)]):
                        rect = pygame.Rect(popup_x + 15 + i * 65, popup_y + 40, 55, 55)
                        mouse = pygame.mouse.get_pos()
                        color = (85, 85, 85) if rect.collidepoint(mouse) else (65, 65, 65)
                        pygame.draw.rect(screen, color, rect, border_radius=10)
                        
                        piece_key = ("w" if board.turn == chess.WHITE else "b") + text
                        if piece_key in images:
                            img = pygame.transform.smoothscale(images[piece_key], (45, 45))
                            screen.blit(img, img.get_rect(center=rect.center))

        elif state == "REPLAY_SELECT":
            replays = current_user.get("replays", [])[-10:]
            for i, replay in enumerate(replays):
                btn_rect = pygame.Rect(width//2 - 150, 150 + i * 50, 300, 40)
                pygame.draw.rect(screen, (60, 60, 60), btn_rect, border_radius=8)
                txt = font_main.render(f"Replay {i+1}", True, TEXT_COLOR)
                screen.blit(txt, (btn_rect.centerx - txt.get_width()//2, btn_rect.centery - txt.get_height()//2))
            btn_back = Button(width//2 - 150, height - 100, 300, 50, "Back")
            btn_back.draw(screen)

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()

if __name__ == "__main__":
    main()
