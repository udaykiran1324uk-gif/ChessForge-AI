import pygame
import os

def create_placeholders():
    pygame.init()
    if not os.path.exists('pieces'):
        os.makedirs('pieces')
    
    pieces = ['wp', 'bp', 'wr', 'br', 'wn', 'bn', 'wb', 'bb', 'wq', 'bq', 'wk', 'bk']
    font = pygame.font.SysFont('Arial', 40, bold=True)
    
    for piece in pieces:
        surface = pygame.Surface((75, 75), pygame.SRCALPHA)
        color = (255, 255, 255) if piece[0] == 'w' else (0, 0, 0)
        bg_color = (150, 150, 150) if piece[0] == 'w' else (50, 50, 50)
        
        pygame.draw.circle(surface, bg_color, (37, 37), 35)
        text = font.render(piece[1].upper(), True, color)
        text_rect = text.get_rect(center=(37, 37))
        surface.blit(text, text_rect)
        
        pygame.image.save(surface, f'pieces/{piece}.png')
    
    print("Placeholder images created in 'pieces/' directory.")

if __name__ == "__main__":
    create_placeholders()
