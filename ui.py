import pygame
from settings import WHITE, BOARDWIDTH, BOARDHEIGHT, SPACESIZE, WHITE_TILE, BLACK_TILE, HINT_TILE, BROWN, BLACK
from board import get_score_of_board

# Cache of pre-rendered (normal, pressed) bright meadow-sage & white-rimmed buttons (NO dark velvet/gold!)
_BTN_CACHE = {}

_SAGE_LIP = (158, 192, 164, 255)
_CARD_BG = (250, 253, 246, 248)
_CARD_BORDER = (62, 146, 94, 255)
_INK = (34, 66, 50)


def draw_btn(surface, label, cx, cy, w, h, target_dict, font, display_text=None, pressed=False,
             bg=(62, 158, 96), border=(255, 255, 255), text_col=WHITE):
    w, h = max(1, int(w)), max(1, int(h))
    rect = pygame.Rect(0, 0, w, h)
    rect.center = (int(cx), int(cy))
    target_dict[label] = rect

    text_to_show = display_text if display_text is not None else label
    key = (text_to_show, w, h, id(font), font.get_height(), bg, border, text_col)
    pair = _BTN_CACHE.get(key)
    if pair is None:
        if len(_BTN_CACHE) > 96:
            _BTN_CACHE.clear()
        elev = 5
        body_h = max(1, h - elev)
        lip = (max(0, bg[0] - 34), max(0, bg[1] - 34), max(0, bg[2] - 30), 255)

        def _make(is_p):
            s = pygame.Surface((w, h), pygame.SRCALPHA)
            if not is_p:
                pygame.draw.rect(s, lip, (0, elev, w, body_h), border_radius=14)
                face = pygame.Rect(0, 0, w, body_h)
                pygame.draw.rect(s, (*bg, 255), face, border_radius=14)
                sheen = pygame.Rect(8, 4, max(1, w - 16), max(2, body_h // 3))
                hi = (min(255, bg[0] + 24), min(255, bg[1] + 24), min(255, bg[2] + 22), 180)
                pygame.draw.rect(s, hi, sheen, border_radius=10)
                pygame.draw.rect(s, (*border, 255), face, 3, border_radius=14)
                ty = body_h // 2
            else:
                face = pygame.Rect(0, elev, w, body_h)
                pbg = (min(255, bg[0] + 18), min(255, bg[1] + 18), min(255, bg[2] + 18), 255)
                pygame.draw.rect(s, pbg, face, border_radius=14)
                pygame.draw.rect(s, (*border, 255), face, 3, border_radius=14)
                ty = elev + body_h // 2
            lbl_surf = font.render(text_to_show, True, text_col)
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
                pygame.draw.circle(surf, (28, 34, 38), (cx, cy), SPACESIZE // 2 - 4)
            elif board[x][y] == HINT_TILE:
                pygame.draw.rect(surf, (242, 236, 178), (cx - 5, cy - 5, 10, 10), border_radius=3)
            pygame.draw.rect(surf, (38, 76, 48), (x * SPACESIZE, y * SPACESIZE, SPACESIZE, SPACESIZE), 1)


def _draw_light_card(screen, map_center, card_w, card_h):
    card = pygame.Rect(0, 0, card_w, card_h)
    card.center = map_center
    pygame.draw.rect(screen, (162, 194, 168), card.move(0, 6), border_radius=22)
    pygame.draw.rect(screen, _CARD_BG[:3], card, border_radius=22)
    pygame.draw.rect(screen, _CARD_BORDER[:3], card, 4, border_radius=22)
    return card


def draw_color_selection_overlay(screen, map_center, ui_buttons, font, large_font):
    card = _draw_light_card(screen, map_center, 550, 320)
    title_surf = large_font.render('Choose Your Color', True, _INK)
    screen.blit(title_surf, title_surf.get_rect(center=(card.centerx, card.top + 66)))

    btn_w, btn_h = 185, 95
    side_offset = 120
    vertical_offset = 48
    draw_btn(screen, 'WHITE', map_center[0] - side_offset, map_center[1] + vertical_offset, btn_w, btn_h,
             ui_buttons, font, bg=(242, 248, 242), border=(78, 138, 98), text_col=_INK)
    draw_btn(screen, 'BLACK', map_center[0] + side_offset, map_center[1] + vertical_offset, btn_w, btn_h,
             ui_buttons, font, bg=(42, 54, 62), border=(255, 255, 255), text_col=WHITE)


def draw_reset_confirmation_overlay(screen, map_center, ui_buttons, font, large_font):
    card = _draw_light_card(screen, map_center, 550, 320)
    title_surf = large_font.render('Reset Board?', True, _INK)
    screen.blit(title_surf, title_surf.get_rect(center=(card.centerx, card.top + 66)))

    btn_w, btn_h = 180, 95
    side_offset = 120
    vertical_offset = 48
    draw_btn(screen, 'CONFIRM_YES', map_center[0] - side_offset, map_center[1] + vertical_offset, btn_w, btn_h,
             ui_buttons, font, display_text='YES', bg=(62, 158, 96), border=WHITE)
    draw_btn(screen, 'CONFIRM_NO', map_center[0] + side_offset, map_center[1] + vertical_offset, btn_w, btn_h,
             ui_buttons, font, display_text='NO', bg=(224, 92, 82), border=WHITE)


def draw_game_over_overlay(screen, map_center, main_board, player_tile, computer_tile, ui_buttons, font, large_font):
    scores = get_score_of_board(main_board)
    p_score = scores.get(player_tile, 0)
    c_score = scores.get(computer_tile, 0)

    if p_score > c_score:
        msg = f"You won by {p_score - c_score} points!"
    elif c_score > p_score:
        msg = f"Computer won by {c_score - p_score} points."
    else:
        msg = "Tie game!"

    m_surf = font.render(msg, True, _INK)
    prompt_surf = large_font.render("Play Again?", True, (52, 134, 82))
    card_w = max(560, m_surf.get_width() + 96, prompt_surf.get_width() + 96)
    card = _draw_light_card(screen, map_center, card_w, 310)
    screen.blit(m_surf, m_surf.get_rect(center=(card.centerx, card.top + 62)))
    screen.blit(prompt_surf, prompt_surf.get_rect(center=(card.centerx, card.top + 128)))

    draw_btn(screen, 'GAME_OVER_YES', map_center[0] - 115, map_center[1] + 74, 175, 82,
             ui_buttons, font, display_text='YES', bg=(62, 158, 96), border=WHITE)
    draw_btn(screen, 'GAME_OVER_NO', map_center[0] + 115, map_center[1] + 74, 175, 82,
             ui_buttons, font, display_text='NO', bg=(224, 92, 82), border=WHITE)
