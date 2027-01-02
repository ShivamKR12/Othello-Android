import random
import sys
import pygame
from pygame.locals import *

from settings import (
    FPS, SPACESIZE, BOARDWIDTH, BOARDHEIGHT,
    WHITE_TILE, BLACK_TILE, EMPTY_SPACE,
    WHITE, BLACK, GREEN, resource_path
)
from board import (
    get_new_board, reset_board, get_score_of_board,
    is_valid_move, make_move, get_valid_moves, get_board_with_valid_moves
)
from ui import (
    draw_btn, render_board_tiles, draw_color_selection_overlay,
    draw_reset_confirmation_overlay, draw_game_over_overlay
)
from android_lifecycle import LifecycleManager, is_back_event, is_edge_touch, open_url

class Othello:
    def __init__(self):
        pygame.init()
        self.clock = pygame.time.Clock()
        
        self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        self.width, self.height = self.screen.get_size()
        self._board_cache_key = None
        self._cached_scaled_board = None
        self._cached_board_rect = None
        base_dim = min(self.width, self.height)
        self.font = pygame.font.Font('freesansbold.ttf', max(34, int(base_dim * 0.038)))
        self.large_font = pygame.font.Font('freesansbold.ttf', max(48, int(base_dim * 0.056)))
        self.hud_font = pygame.font.Font('freesansbold.ttf', max(36, int(base_dim * 0.044)))
        
        self.load_assets()
        
        self.ui_buttons = {}
        
        # Game State Variables
        self.main_board = get_new_board()
        reset_board(self.main_board)
        self.show_hints = False
        self.player_tile = None
        self.computer_tile = None
        self.turn = None
        self.consecutive_passes = 0
        self.game_over = False
        self.awaiting_reset_confirmation = False
        
        self.selecting_color = True
        self.screen_state = 'MENU'  # 'MENU', 'SETTINGS', 'PLAYING'
        self.ai_level = 'EASY'      # 'EASY' or 'SMART'
        self.sound_enabled = True
        self._pressed_pos = None
        self._menu_buttons = {}
        self.sounds = {}
        self._load_audio()
        self.lifecycle = LifecycleManager(
            has_audio=True,
            on_low_memory=lambda: setattr(self, '_board_cache_key', None),
            on_volume_scale=lambda _s: self._apply_audio(),
        )
        self._apply_audio()
        if 'bgm' in self.sounds:
            try:
                self.sounds['bgm'].play(-1)
            except Exception:
                pass

    def _load_audio(self):
        for name, fn in (('click', 'click.ogg'), ('place', 'place.wav'), ('flip', 'flip.wav'), ('win', 'win.wav'), ('bgm', 'bgm.ogg')):
            p = resource_path(f'audio/{fn}')
            try:
                self.sounds[name] = pygame.mixer.Sound(p)
            except Exception:
                pass

    def _apply_audio(self):
        base = 1.0 if self.sound_enabled else 0.0
        duck = self.lifecycle.volume_scale if hasattr(self, 'lifecycle') else 1.0
        for name, snd in self.sounds.items():
            try:
                snd.set_volume(max(0.0, min(1.0, base * duck * (0.28 if name == 'bgm' else 0.85))))
            except Exception:
                pass

    def _play_sfx(self, name):
        snd = self.sounds.get(name)
        if snd and self.sound_enabled:
            try:
                snd.play()
            except Exception:
                pass

    def load_assets(self):
        def safe_load(path, size, color):
            try:
                return pygame.image.load(resource_path(path)).convert_alpha()
            except Exception:
                surf = pygame.Surface(size)
                surf.fill(color)
                return surf

        self.board_image = safe_load('flippyboard.png', (BOARDWIDTH * SPACESIZE, BOARDHEIGHT * SPACESIZE), GREEN)
        self._social_icons = {}
        for _k in ('itch', 'github'):
            try:
                self._social_icons[_k] = pygame.image.load(resource_path(f'social/{_k}.png')).convert_alpha()
            except Exception:
                pass

    def run(self):
        while True:
            res = self.lifecycle.wait_if_paused(self.screen, self.clock)
            if res == 'quit':
                self.terminate()
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)

    def handle_events(self):
        for event in pygame.event.get():
            if self.lifecycle.handle_event(event):
                continue
            if event.type == QUIT:
                self.terminate()
            if is_back_event(event):
                if self.screen_state == 'SETTINGS':
                    self.screen_state = 'MENU'
                elif self.screen_state == 'PLAYING':
                    self.screen_state = 'MENU'
                else:
                    self.terminate()
                continue
                
            elif event.type == VIDEORESIZE:
                self.width, self.height = event.w, event.h
                self.screen = pygame.display.set_mode((self.width, self.height), pygame.FULLSCREEN)
                self._board_cache_key = None

            elif event.type == MOUSEBUTTONDOWN and not getattr(event, 'touch', False):
                self._pressed_pos = event.pos

            elif event.type == MOUSEBUTTONUP:
                self._pressed_pos = None
                if getattr(event, 'touch', False):
                    continue
                if self.screen_state in ('MENU', 'SETTINGS'):
                    self._handle_menu_tap(event.pos)
                else:
                    self.process_interaction_at_pos(event.pos)

            elif event.type == FINGERDOWN:
                if not is_edge_touch(event, bottom_margin=0.08, top_margin=0.03):
                    self._pressed_pos = (int(event.x * self.width), int(event.y * self.height))

            elif event.type == FINGERUP:
                self._pressed_pos = None
                if is_edge_touch(event, bottom_margin=0.08, top_margin=0.03):
                    continue
                px_x = int(event.x * self.width)
                px_y = int(event.y * self.height)
                if self.screen_state in ('MENU', 'SETTINGS'):
                    self._handle_menu_tap((px_x, px_y))
                else:
                    self.process_interaction_at_pos((px_x, px_y))

    def _handle_menu_tap(self, pos):
        for label, rect in list(self._menu_buttons.items()):
            if rect.collidepoint(pos):
                self._play_sfx('click')
                if self.screen_state == 'MENU':
                    if label == 'PLAY':
                        reset_board(self.main_board)
                        self.selecting_color = True
                        self.game_over = False
                        self.consecutive_passes = 0
                        self.awaiting_reset_confirmation = False
                        self._board_cache_key = None
                        self.screen_state = 'PLAYING'
                    elif label == 'SETTINGS':
                        self.screen_state = 'SETTINGS'
                    elif label == 'QUIT':
                        self.terminate()
                    elif label == '__ITCH__':
                        open_url('https://shivamkr12.itch.io/')
                    elif label == '__GITHUB__':
                        open_url('https://github.com/ShivamKR12/Othello-Android')
                elif self.screen_state == 'SETTINGS':
                    if label.startswith('HINTS:'):
                        self.show_hints = not self.show_hints
                        self._board_cache_key = None
                    elif label.startswith('AI LEVEL:'):
                        self.ai_level = 'SMART' if self.ai_level == 'EASY' else 'EASY'
                    elif label.startswith('SOUND:'):
                        self.sound_enabled = not self.sound_enabled
                        self._apply_audio()
                    elif label == 'BACK':
                        self.screen_state = 'MENU'
                return True
        return False

    def process_interaction_at_pos(self, pos):
        if self.check_ui_clicks(pos):
            return

        if self.selecting_color or self.game_over or getattr(self, 'awaiting_reset_confirmation', False):
            return

        if self.turn == 'player':
            board_coord = self.get_space_clicked(pos)
            if board_coord:
                x, y = board_coord
                if is_valid_move(self.main_board, self.player_tile, x, y):
                    print(f"[MOVE] Player placed tile at coordinates: ({x}, {y})")
                    make_move(self.main_board, self.player_tile, x, y)
                    self._play_sfx('place')
                    self.turn = 'computer'
                else:
                    print(f"[REJECTED] Player tried to tap ({x}, {y}), but it flips 0 pieces!")

    def check_ui_clicks(self, pos):
        # Reset Confirmation Screen Interfaces
        if getattr(self, 'awaiting_reset_confirmation', False):
            for choice, rect in self.ui_buttons.items():
                if rect.collidepoint(pos):
                    if choice == 'CONFIRM_YES':
                        reset_board(self.main_board)
                        self.turn = random.choice(['computer', 'player'])
                        self.game_over = False
                        self.consecutive_passes = 0
                        self.awaiting_reset_confirmation = False
                    elif choice == 'CONFIRM_NO':
                        self.awaiting_reset_confirmation = False
                    return True
            return False

        # Color Setup Screen Interfaces
        if self.selecting_color:
            for choice, rect in self.ui_buttons.items():
                if rect.collidepoint(pos):
                    if choice == 'WHITE':
                        self.player_tile, self.computer_tile = WHITE_TILE, BLACK_TILE
                    else:
                        self.player_tile, self.computer_tile = BLACK_TILE, WHITE_TILE
                    self.selecting_color = False
                    self.turn = random.choice(['computer', 'player'])
                    return True
            return False

        # End Game Play Again Overlays
        if self.game_over:
            for choice, rect in self.ui_buttons.items():
                if rect.collidepoint(pos):
                    if choice == 'GAME_OVER_YES':
                        self.__init__() 
                    elif choice == 'GAME_OVER_NO':
                        self.terminate()
                    return True
            return False

        # Active In-Game Core HUD Interfaces
        for label, rect in self.ui_buttons.items():
            if rect.collidepoint(pos):
                if label == "RESET":
                    self.awaiting_reset_confirmation = True
                elif label == "HINTS":
                    self.show_hints = not self.show_hints
                return True
        return False

    def get_space_clicked(self, mouse_pos):
        is_portrait = self.height > self.width
        
        if is_portrait:
            avail_w = self.width - 20
            avail_h = int(self.height * 0.62)
            map_center = (self.width // 2, self.height // 2 - 20)
        else:
            avail_w = int(self.width * 0.55)
            avail_h = max(200, self.height - 140)
            map_center = (self.width // 2, self.height // 2 + 28)

        map_w, map_h = BOARDWIDTH * SPACESIZE, BOARDHEIGHT * SPACESIZE
        scale = min(avail_w / map_w, avail_h / map_h)
        
        new_w = int(map_w * scale)
        new_h = int(map_h * scale)
        
        topleft_x = map_center[0] - new_w // 2
        topleft_y = map_center[1] - new_h // 2

        mx, my = mouse_pos
        x = int((mx - topleft_x) // (SPACESIZE * scale))
        y = int((my - topleft_y) // (SPACESIZE * scale))

        if 0 <= x < BOARDWIDTH and 0 <= y < BOARDHEIGHT:
            return (x, y)
        return None

    def update(self):
        if self.selecting_color or self.game_over or getattr(self, 'awaiting_reset_confirmation', False):
            return

        player_moves = get_valid_moves(self.main_board, self.player_tile)
        comp_moves = get_valid_moves(self.main_board, self.computer_tile)

        empty_squares = sum(row.count(EMPTY_SPACE) for row in self.main_board)

        if not player_moves and not comp_moves:
            print(f"[GAME OVER] No legal moves left for either entity. Empty spaces remaining: {empty_squares}")
            self.game_over = True
            self._play_sfx('win')
            return

        if self.turn == 'computer' and not self.game_over and self.screen_state == 'PLAYING':
            if comp_moves:
                pygame.time.wait(450)
                if self.ai_level == 'SMART':
                    # Greedy corner-weighted heuristic for SMART mode
                    def _score_move(mv):
                        mx, my = mv
                        bonus = 0
                        if (mx, my) in ((0, 0), (0, 7), (7, 0), (7, 7)):
                            bonus = 100
                        elif mx in (0, 7) or my in (0, 7):
                            bonus = 10
                        tmp = [row[:] for row in self.main_board]
                        make_move(tmp, self.computer_tile, mx, my)
                        return bonus + get_score_of_board(tmp)[self.computer_tile]
                    x, y = max(comp_moves, key=_score_move)
                else:
                    x, y = random.choice(comp_moves)
                print(f"[MOVE] Computer placed tile at coordinates: ({x}, {y}) | Level: {self.ai_level}")
                make_move(self.main_board, self.computer_tile, x, y)
                self._play_sfx('place')
                self.turn = 'player'
            else:
                print(f"[PASS] Computer has NO legal moves at ({empty_squares} empty squares left). Forcing Pass to Player.")
                self.turn = 'player'
        elif self.turn == 'player' and not self.game_over:
            if not player_moves:
                print(f"[PASS] Player has NO legal moves at ({empty_squares} empty squares left). Forcing Pass to Computer.")
                pygame.time.wait(600)
                self.turn = 'computer'

    def _draw_velvet_btn(self, label, rect, bg=(62, 158, 96), border=WHITE, text_col=WHITE):
        pressed = bool(self._pressed_pos and rect.collidepoint(self._pressed_pos))
        elev = 6
        lip = tuple(max(0, c - 34) for c in bg)
        if pressed:
            face = rect.move(0, elev)
            bg_c = tuple(min(255, c + 18) for c in bg)
        else:
            pygame.draw.rect(self.screen, lip, rect.move(0, elev), 0, 18)
            face = rect
            bg_c = bg
        pygame.draw.rect(self.screen, bg_c, face, 0, 18)
        sheen = pygame.Rect(face.left + 10, face.top + 6, max(1, face.width - 20), max(4, face.height // 3))
        hi = tuple(min(255, c + 24) for c in bg_c)
        pygame.draw.rect(self.screen, hi, sheen, 0, 12)
        pygame.draw.rect(self.screen, border, face, 4, 18)
        surf = self.large_font.render(label, True, text_col)
        self.screen.blit(surf, surf.get_rect(center=face.center))
        self._menu_buttons[label] = rect

    def _draw_menu_screen(self):
        # Bright sunlit mint-meadow backdrop matching Othello's bright daytime board (NO dark velvet/gold!)
        self.screen.fill((214, 236, 214))
        cx, cy = self.width // 2, self.height // 2
        is_portrait = self.height > self.width

        # Crisp white inlaid frame
        pad = int(min(self.width, self.height) * 0.05)
        frame = pygame.Rect(pad, pad + (60 if is_portrait else 10), self.width - pad * 2, self.height - pad * 2 - (100 if is_portrait else 20))
        pygame.draw.rect(self.screen, (248, 252, 246), frame, 4, 28)

        # Classic white & charcoal disc emblem above title
        r = max(44, int(min(self.width, self.height) * 0.065))
        disc_y = int(self.height * (0.24 if is_portrait else 0.22))
        pygame.draw.circle(self.screen, (166, 198, 170), (cx - r // 2, disc_y + 4), r)
        pygame.draw.circle(self.screen, (252, 254, 252), (cx - r // 2, disc_y), r)
        pygame.draw.circle(self.screen, (72, 138, 96), (cx - r // 2, disc_y), r, 3)
        pygame.draw.circle(self.screen, (166, 198, 170), (cx + r // 2, disc_y + 4), r)
        pygame.draw.circle(self.screen, (36, 48, 54), (cx + r // 2, disc_y), r)
        pygame.draw.circle(self.screen, (255, 255, 255), (cx + r // 2, disc_y), r, 3)

        title_font = pygame.font.Font('freesansbold.ttf', max(68, int(min(self.width, self.height) * 0.11)))
        tr = title_font.render("OTHELLO", True, (36, 98, 68)).get_rect(center=(cx, disc_y + r + (66 if is_portrait else 48)))
        self.screen.blit(title_font.render("OTHELLO", True, (255, 255, 255)), tr.move(3, 3))
        self.screen.blit(title_font.render("OTHELLO", True, (36, 98, 68)), tr)

        self._menu_buttons.clear()
        bw = int(self.width * (0.64 if is_portrait else 0.34))
        bh = max(92, int(self.height * (0.068 if is_portrait else 0.11)))
        gap = int(bh * 1.28)
        y0 = int(self.height * (0.50 if is_portrait else 0.50))

        if self.screen_state == 'SETTINGS':
            self._draw_velvet_btn(f"HINTS: {'ON' if self.show_hints else 'OFF'}", pygame.Rect(cx - bw // 2, y0 - int(gap * 0.45), bw, bh), bg=(248, 253, 246), border=(72, 146, 96), text_col=(34, 66, 50))
            self._draw_velvet_btn(f"AI LEVEL: {self.ai_level}", pygame.Rect(cx - bw // 2, y0 + int(gap * 0.55), bw, bh), bg=(248, 253, 246), border=(72, 146, 96), text_col=(34, 66, 50))
            self._draw_velvet_btn(f"SOUND: {'ON' if self.sound_enabled else 'OFF'}", pygame.Rect(cx - bw // 2, y0 + int(gap * 1.55), bw, bh), bg=(248, 253, 246), border=(72, 146, 96), text_col=(34, 66, 50))
            self._draw_velvet_btn("BACK", pygame.Rect(cx - bw // 2, y0 + int(gap * 2.55), bw, bh), bg=(62, 158, 96))
        else:
            self._draw_velvet_btn("PLAY", pygame.Rect(cx - bw // 2, y0, bw, bh), bg=(62, 158, 96))
            self._draw_velvet_btn("SETTINGS", pygame.Rect(cx - bw // 2, y0 + gap, bw, bh), bg=(68, 146, 198))
            self._draw_velvet_btn("QUIT", pygame.Rect(cx - bw // 2, y0 + gap * 2, bw, bh), bg=(226, 92, 82))
            _sz = max(72, int(min(self.width, self.height) * 0.115))
            if is_portrait:
                _sy = min(frame.bottom - _sz // 2 - 18, y0 + gap * 3 + int(_sz * 0.42))
                _ox = int(_sz * 0.85)
                for _k, _dx, _key in (('itch', -_ox, '__ITCH__'), ('github', _ox, '__GITHUB__')):
                    if _k in self._social_icons:
                        _s = pygame.transform.smoothscale(self._social_icons[_k], (_sz, _sz))
                        _r = _s.get_rect(center=(cx + _dx, _sy))
                        self.screen.blit(_s, _r)
                        self._menu_buttons[_key] = _r.inflate(16, 16)
            else:
                if 'itch' in self._social_icons:
                    _s = pygame.transform.smoothscale(self._social_icons['itch'], (_sz, _sz))
                    _r = _s.get_rect(bottomleft=(frame.left + 26, frame.bottom - 22))
                    self.screen.blit(_s, _r)
                    self._menu_buttons['__ITCH__'] = _r.inflate(16, 16)
                if 'github' in self._social_icons:
                    _s = pygame.transform.smoothscale(self._social_icons['github'], (_sz, _sz))
                    _r = _s.get_rect(bottomright=(frame.right - 26, frame.bottom - 22))
                    self.screen.blit(_s, _r)
                    self._menu_buttons['__GITHUB__'] = _r.inflate(16, 16)

        pygame.display.update()

    def draw(self):
        if self.screen_state in ('MENU', 'SETTINGS'):
            self._draw_menu_screen()
            return
        self.screen.fill((214, 236, 214))
        is_portrait = self.height > self.width
        self.ui_buttons.clear()

        if is_portrait:
            avail_w = self.width - 20
            avail_h = int(self.height * 0.62)
            map_center = (self.width // 2, self.height // 2 - 20)
        else:
            avail_w = int(self.width * 0.55)
            avail_h = max(200, self.height - 140)
            map_center = (self.width // 2, self.height // 2 + 28)

        # Cache scaled board surface so we don't run smoothscale every single frame!
        board_key = (
            tuple(tuple(row) for row in self.main_board),
            self.selecting_color,
            self.turn,
            self.show_hints,
            self.width,
            self.height,
        )
        if board_key != self._board_cache_key or self._cached_scaled_board is None:
            board_surf = pygame.Surface((BOARDWIDTH * SPACESIZE, BOARDHEIGHT * SPACESIZE))
            board_surf.blit(pygame.transform.scale(self.board_image, (BOARDWIDTH * SPACESIZE, BOARDHEIGHT * SPACESIZE)), (0, 0))
            if self.selecting_color:
                render_board_tiles(board_surf, self.main_board)
            else:
                board_to_render = self.main_board
                if self.turn == 'player' and self.show_hints:
                    board_to_render = get_board_with_valid_moves(self.main_board, self.player_tile)
                render_board_tiles(board_surf, board_to_render)
            map_w, map_h = board_surf.get_size()
            scale = min(avail_w / map_w, avail_h / map_h)
            new_w, new_h = int(map_w * scale), int(map_h * scale)
            self._cached_scaled_board = pygame.transform.smoothscale(board_surf, (new_w, new_h)).convert()
            self._cached_board_rect = self._cached_scaled_board.get_rect(center=map_center)
            self._board_cache_key = board_key

        board_rect = self._cached_board_rect
        self.screen.blit(self._cached_scaled_board, board_rect)

        if self.selecting_color:
            draw_color_selection_overlay(self.screen, map_center, self.ui_buttons, self.font, self.large_font)
        else:
            self.draw_ui(is_portrait, board_rect)
            if getattr(self, 'awaiting_reset_confirmation', False):
                draw_reset_confirmation_overlay(self.screen, map_center, self.ui_buttons, self.font, self.large_font)
            elif self.game_over:
                draw_game_over_overlay(
                    self.screen, map_center, self.main_board,
                    self.player_tile, self.computer_tile,
                    self.ui_buttons, self.font, self.large_font
                )

        pygame.display.update()

    def draw_ui(self, is_portrait, board_rect):
        scores = get_score_of_board(self.main_board)
        p_val = scores.get(self.player_tile, 0)
        c_val = scores.get(self.computer_tile, 0)
        turn_lbl = "Your Turn" if self.turn == 'player' else "AI Turn"
        hud_str = f"You: {p_val}   |   AI: {c_val}   |   {turn_lbl}"
        hud_surf = self.hud_font.render(hud_str, True, (34, 72, 52))
        hud_top = max(126, int(self.height * 0.068)) if is_portrait else max(18, board_rect.top - hud_surf.get_height() - 16)
        hud_rect = hud_surf.get_rect(midtop=(self.width // 2, hud_top))
        self.screen.blit(hud_surf, hud_rect)

        if is_portrait:
            btn_w, btn_h = 250, 120
            bottom_cy = board_rect.bottom + 115 + (btn_h // 2)
            if bottom_cy + (btn_h // 2) > self.height - 60:
                bottom_cy = self.height - (btn_h // 2) - 60
            util_cx = self.width // 2
            draw_btn(self.screen, 'RESET', util_cx - 145, bottom_cy, btn_w, btn_h, self.ui_buttons, self.hud_font)
            draw_btn(self.screen, 'HINTS', util_cx + 145, bottom_cy, btn_w, btn_h, self.ui_buttons, self.hud_font)
        else:
            btn_w, btn_h = 240, 108
            util_cx = max(btn_w // 2 + 24, int(self.width * 0.13))
            start_y = self.height // 2 - 72
            draw_btn(self.screen, 'RESET', util_cx, start_y, btn_w, btn_h, self.ui_buttons, self.hud_font)
            draw_btn(self.screen, 'HINTS', util_cx, start_y + 145, btn_w, btn_h, self.ui_buttons, self.hud_font)

    def terminate(self):
        pygame.quit()
        sys.exit()
