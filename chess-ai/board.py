import pygame
import chess

# Modern Lichess-style colors
LIGHT = (240, 240, 240)
DARK = (181, 136, 99)
COORDINATE_COLOR = (100, 100, 100)

def draw_board(screen, sq_size, font):
    draw_board_custom(screen, sq_size, font, chess.WHITE)

def draw_board_custom(screen, sq_size, font, player_color):
    for row in range(8):
        for col in range(8):
            color = LIGHT if (row + col) % 2 == 0 else DARK
            pygame.draw.rect(screen, color, pygame.Rect(col * sq_size, row * sq_size, sq_size, sq_size))
            
            # Draw coordinates on edges
            if col == 0: # Row numbers
                val = str(8 - row) if player_color == chess.WHITE else str(row + 1)
                num_text = font.render(val, True, COORDINATE_COLOR if row % 2 == 0 else LIGHT)
                screen.blit(num_text, (5, row * sq_size + 5))
            if row == 7: # Column letters
                val = chr(65 + col) if player_color == chess.WHITE else chr(65 + (7 - col))
                let_text = font.render(val, True, COORDINATE_COLOR if col % 2 != 0 else LIGHT)
                screen.blit(let_text, (col * sq_size + sq_size - 15, row * sq_size + sq_size - 20))

def draw_pieces(screen, board, images, sq_size):
    draw_pieces_custom(screen, board, images, sq_size, chess.WHITE)

def draw_pieces_custom(screen, board, images, sq_size, player_color):
    for row in range(8):
        for col in range(8):
            # Adjust square calculation for perspective
            if player_color == chess.WHITE:
                square = chess.square(col, 7 - row)
            else:
                square = chess.square(7 - col, row)
                
            piece = board.piece_at(square)
            if piece:
                color = 'w' if piece.color == chess.WHITE else 'b'
                piece_type = piece.symbol().lower()
                piece_name = color + piece_type
                if piece_name in images:
                    img = images[piece_name]
                    pos_x = col * sq_size + (sq_size - img.get_width()) // 2
                    pos_y = row * sq_size + (sq_size - img.get_height()) // 2
                    
                    screen.blit(img, (pos_x, pos_y))
