import pygame
from settings import WHITE, BOARDWIDTH, BOARDHEIGHT, SPACESIZE, WHITE_TILE, BLACK_TILE, HINT_TILE, BROWN, BLACK
from board import get_score_of_board

# Cache of pre-rendered (normal, pressed) 3D emerald-felt & gold-bevel buttons
_BTN_CACHE = {}


def draw_btn(surface, label, cx, cy, w, h, target_dict, font, display_text=None, pressed=False):
    w, h = max(1, int(w)), max(1, int(h))
    rect = pygame.Rect(0, 0, w, h)
    rect.center = (int(cx), int(cy))
    target_dict[label] = rect

    text_to_show = display_text if display_text is not None else label
    key = (text_to_show, w, h, id(font), font.get_height())
    pair = _BTN_CACHE.get(key)
    if pair is None:
        if len(_BTN_CACHE) > 64:
            _BTN_CACHE.clear()
        elev = 5
        body_h = max(1, h - elev)

        def _make(is_p):
            s = pygame.Surface((w, h), pygame.SRCALPHA)
            if not is_p:
                pygame.draw.rect(s, (8, 28, 16, 235), (0, elev, w, body_h), border_radius=14)
                face = pygame.Rect(0, 0, w, body_h)
                pygame.draw.rect(s, (26, 86, 52, 240), face, border_radius=14)
                # Subtle glossy top highlight sheen
                sheen = pygame.Rect(8, 4, max(1, w - 16), max(2, body_h // 3))
                pygame.draw.rect(s, (68, 146, 98, 95), sheen, border_radius=10)
                pygame.draw.rect(s, (218, 185, 102, 245), face, 3, border_radius=14)
                ty = body_h // 2
            else:
                face = pygame.Rect(0, elev, w, body_h)
                pygame.draw.rect(s, (42, 118, 72, 245), face, border_radius=14)
                pygame.draw.rect(s, (248, 224, 148, 255), face, 3, border_radius=14)
                ty = elev + body_h // 2
            lbl_surf = font.render(text_to_show, True, WHITE)
            s.blit(lbl_surf, lbl_surf.get_rect(center=(w // 2, ty)))
            return s

        pair = (_make(False), _make(True))
        _BTN_CACHE[key] = pair

    surface.blit(pair[1] if pressed else pair[0], rect.topleft)

def render_board_tiles(surf, board):
    for x in range(BOARDWIDTH):
        for y in range(BOARDHEIGHT):
            cx = x * SPACESIZE + SPACESIZE // 2
            cy = y * SPACESIZE + SPACESIZE // 2
            if board[x][y] == WHITE_TILE:
                pygame.draw.circle(surf, WHITE, (cx, cy), SPACESIZE // 2 - 4)
            elif board[x][y] == BLACK_TILE:
                pygame.draw.circle(surf, BLACK, (cx, cy), SPACESIZE // 2 - 4)
            elif board[x][y] == HINT_TILE:
                pygame.draw.rect(surf, BROWN, (cx - 4, cy - 4, 8, 8))
            pygame.draw.rect(surf, BLACK, (x * SPACESIZE, y * SPACESIZE, SPACESIZE, SPACESIZE), 1)

def draw_color_selection_overlay(screen, map_center, ui_buttons, font, large_font):
    card_w, card_h = 550, 320
    overlay = pygame.Surface((card_w, card_h), pygame.SRCALPHA)
    pygame.draw.rect(overlay, (15, 15, 15, 230), overlay.get_rect(), border_radius=20)
    
    title_surf = large_font.render('Choose Your Color', True, WHITE)
    title_rect = title_surf.get_rect(center=(card_w // 2, 60))
    overlay.blit(title_surf, title_rect)
    
    screen.blit(overlay, overlay.get_rect(center=map_center))
    
    btn_w, btn_h = 180, 95
    side_offset = 120
    vertical_offset = 50
    
    draw_btn(screen, 'WHITE', map_center[0] - side_offset, map_center[1] + vertical_offset, btn_w, btn_h, ui_buttons, font)
    draw_btn(screen, 'BLACK', map_center[0] + side_offset, map_center[1] + vertical_offset, btn_w, btn_h, ui_buttons, font)

def draw_reset_confirmation_overlay(screen, map_center, ui_buttons, font, large_font):
    card_w, card_h = 550, 320
    overlay = pygame.Surface((card_w, card_h), pygame.SRCALPHA)
    pygame.draw.rect(overlay, (15, 15, 15, 230), overlay.get_rect(), border_radius=20)
    
    title_surf = large_font.render('Reset Board?', True, WHITE)
    title_rect = title_surf.get_rect(center=(card_w // 2, 60))
    overlay.blit(title_surf, title_rect)
    
    screen.blit(overlay, overlay.get_rect(center=map_center))
    
    btn_w, btn_h = 180, 95
    side_offset = 120
    vertical_offset = 50
    draw_btn(screen, 'CONFIRM_YES', map_center[0] - side_offset, map_center[1] + vertical_offset, btn_w, btn_h, ui_buttons, font, display_text='YES')
    draw_btn(screen, 'CONFIRM_NO', map_center[0] + side_offset, map_center[1] + vertical_offset, btn_w, btn_h, ui_buttons, font, display_text='NO')

def draw_game_over_overlay(screen, map_center, main_board, player_tile, computer_tile, ui_buttons, font, large_font):
    scores = get_score_of_board(main_board)
    p_score = scores.get(player_tile, 0)
    c_score = scores.get(computer_tile, 0)
    
    if p_score > c_score:
        msg = f"You won by {p_score - c_score} points!"
    elif c_score > p_score:
        msg = f"Computer won by {c_score - p_score} points."
    else:
        msg = "Tie game matching outcome!"

    m_surf = font.render(msg, True, WHITE)
    prompt_surf = large_font.render("Play Again?", True, WHITE)
    card_w = max(560, m_surf.get_width() + 96, prompt_surf.get_width() + 96)
    card_h = 310
    overlay = pygame.Surface((card_w, card_h), pygame.SRCALPHA)
    pygame.draw.rect(overlay, (12, 32, 20, 240), overlay.get_rect(), border_radius=20)
    pygame.draw.rect(overlay, (218, 185, 102, 245), overlay.get_rect(), 4, border_radius=20)
    
    overlay.blit(m_surf, m_surf.get_rect(center=(card_w // 2, 58)))
    overlay.blit(prompt_surf, prompt_surf.get_rect(center=(card_w // 2, 128)))
    
    screen.blit(overlay, overlay.get_rect(center=map_center))
    
    draw_btn(screen, 'GAME_OVER_YES', map_center[0] - 115, map_center[1] + 78, 175, 82, ui_buttons, font, display_text='YES')
    draw_btn(screen, 'GAME_OVER_NO', map_center[0] + 115, map_center[1] + 78, 175, 82, ui_buttons, font, display_text='NO')
