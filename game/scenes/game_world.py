import pygame, math, random
from game.scenes.base_scene import BaseScene
from game.constants import *
from game.ui.hud import HUD
from game.ui.dialog import Dialog
from game.ui.map_overlay import MapOverlay
from game.ui.followers_overlay import FollowersOverlay
from game.ui.ranks_overlay import RanksOverlay
from game.ui.inventory_overlay import InventoryOverlay

SPEED = 200

# Zonas de entrada dos edificios
ZONES = {
    "house":    {"rect": pygame.Rect(80,  280, 120, 100), "scene": "house",    "label_key": "press_e_enter"},
    "plaza":    {"rect": pygame.Rect(520, 160, 160, 120), "scene": "plaza",    "label_key": "press_e_enter"},
    "work":     {"rect": pygame.Rect(900, 380, 140, 100), "scene": "work",     "label_key": "press_e_enter"},
    "airport":  {"rect": pygame.Rect(520, 530, 240, 120), "scene": "travel",   "label_key": "airport_prompt"},
}

# Zonas caminhaveis
WALKABLE = [
    pygame.Rect(60,  290, 200, 130),
    pygame.Rect(160, 300, 420,  60),
    pygame.Rect(480, 200, 220, 160),
    pygame.Rect(580, 220, 380,  60),
    pygame.Rect(900, 240,  60, 200),
    pygame.Rect(860, 360, 200, 140),
    # Caminho sul → aeroporto
    pygame.Rect(580, 360, 120, 300),
]

# Rank minimo para acessar o aeroporto
AIRPORT_UNLOCK_FOLLOWERS = 10000

PATH_COLOR = (160, 130, 80)
PATH_EDGE  = (140, 110, 60)

# Predios decorativos (x, y, w, h, cor_principal, janelas, nome)
DECO_BUILDINGS = [
    # Fundo esquerdo
    {"x": 0,    "y": 30,  "w": 70,  "h": 200, "color": (70,  80, 110), "windows": 3, "label": ""},
    {"x": 0,    "y": 0,   "w": 55,  "h": 120, "color": (55,  65,  95), "windows": 2, "label": ""},
    # Fundo centro-esquerdo
    {"x": 270,  "y": 0,   "w": 80,  "h": 160, "color": (80,  60,  90), "windows": 3, "label": ""},
    {"x": 350,  "y": 20,  "w": 60,  "h": 130, "color": (90,  70,  50), "windows": 2, "label": ""},
    # Fundo centro
    {"x": 440,  "y": 0,   "w": 75,  "h": 140, "color": (60,  90,  80), "windows": 3, "label": ""},
    {"x": 710,  "y": 0,   "w": 65,  "h": 120, "color": (100, 70,  60), "windows": 2, "label": ""},
    {"x": 780,  "y": 10,  "w": 80,  "h": 150, "color": (65,  75, 100), "windows": 3, "label": ""},
    # Fundo direito
    {"x": 1060, "y": 0,   "w": 70,  "h": 180, "color": (75,  85,  65), "windows": 3, "label": ""},
    {"x": 1140, "y": 20,  "w": 80,  "h": 140, "color": (85,  60,  80), "windows": 2, "label": ""},
    {"x": 1210, "y": 0,   "w": 70,  "h": 160, "color": (60,  80,  90), "windows": 3, "label": ""},
    # Lateral esquerda (abaixo da casa)
    {"x": 0,    "y": 420, "w": 65,  "h": 140, "color": (70,  75,  55), "windows": 2, "label": ""},
    {"x": 0,    "y": 530, "w": 80,  "h": 190, "color": (55,  65,  80), "windows": 2, "label": ""},
    # Lateral direita (abaixo do trabalho)
    {"x": 1090, "y": 450, "w": 70,  "h": 130, "color": (80,  65,  55), "windows": 2, "label": ""},
    {"x": 1170, "y": 400, "w": 110, "h": 180, "color": (65,  55,  85), "windows": 3, "label": ""},
    # Predio alto no fundo
    {"x": 170,  "y": 0,   "w": 50,  "h": 200, "color": (50,  60, 100), "windows": 4, "label": ""},
    {"x": 860,  "y": 0,   "w": 55,  "h": 180, "color": (90,  55,  70), "windows": 3, "label": ""},
]

class GameWorld(BaseScene):
    def __init__(self, manager):
        super().__init__(manager)
        self.hud         = HUD(self.player, self.loc)
        self.dialog      = Dialog()
        self.followers_ov= FollowersOverlay(self.player, self.loc)
        self.ranks_ov    = RanksOverlay(self.player, self.loc)
        self.inventory_ov = InventoryOverlay(self.player, self.loc)
        self.map_ov      = MapOverlay(self.loc)
        self._font       = None
        self._font_s     = None
        self._anim       = 0.0
        self._near_zone  = None

        self.player.current_world = "home"

        self.px = float(self.player.world_x)
        self.py = float(self.player.world_y)
        if not self._on_walkable(self.px, self.py):
            self.px, self.py = 200.0, 340.0

        self._walk_frame = 0
        self._walk_timer = 0.0
        self._facing     = "down"
        self._moving     = False

    def _ensure_fonts(self):
        if self._font is None:
            self._font  = pygame.font.SysFont("consolas", 20, bold=True)
            self._font_s= pygame.font.SysFont("consolas", 15)

    def _on_walkable(self, x, y):
        pr = pygame.Rect(x - 10, y - 10, 20, 20)
        return any(w.colliderect(pr) for w in WALKABLE)

    def handle_event(self, event):
        self.followers_ov.handle_event(event)
        self.ranks_ov.handle_event(event)
        self.inventory_ov.handle_event(event)
        self.map_ov.handle_event(event)
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.player.save()
                self.switch_to("main_menu")
            if event.key in (pygame.K_e, pygame.K_RETURN):
                if self._near_zone:
                    if self._near_zone == "airport" and self.player.followers < AIRPORT_UNLOCK_FOLLOWERS:
                        self.dialog.show(self.loc.get("airport_locked"))
                    else:
                        dest = ZONES[self._near_zone]["scene"]
                        self.player.world_x = int(self.px)
                        self.player.world_y = int(self.py)
                        self.player.save()
                        self.switch_to(dest)

    def update(self, dt):
        self.followers_ov.update(dt)
        self.ranks_ov.update(dt)
        self.inventory_ov.update(dt)
        self.dialog.update(dt)
        self._anim += dt

        keys = pygame.key.get_pressed()
        dx = dy = 0
        if keys[pygame.K_LEFT]  or keys[pygame.K_a]: dx -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]: dx += 1
        if keys[pygame.K_UP]    or keys[pygame.K_w]: dy -= 1
        if keys[pygame.K_DOWN]  or keys[pygame.K_s]: dy += 1

        self._moving = (dx != 0 or dy != 0)
        if self._moving:
            if   dx < 0: self._facing = "left"
            elif dx > 0: self._facing = "right"
            elif dy < 0: self._facing = "up"
            else:        self._facing = "down"
            self._walk_timer += dt
            if self._walk_timer >= 0.15:
                self._walk_frame = (self._walk_frame + 1) % 4
                self._walk_timer = 0.0

        if dx != 0 and dy != 0:
            dx *= 0.707; dy *= 0.707

        new_x = self.px + dx * SPEED * dt
        new_y = self.py + dy * SPEED * dt
        if self._on_walkable(new_x, self.py):
            self.px = max(20, min(SCREEN_WIDTH  - 20, new_x))
        if self._on_walkable(self.px, new_y):
            self.py = max(20, min(SCREEN_HEIGHT - 80, new_y))

        pr = pygame.Rect(self.px - 16, self.py - 16, 32, 32)
        self._near_zone = None
        for key, zone in ZONES.items():
            if zone["rect"].colliderect(pr.inflate(40, 40)):
                self._near_zone = key
                break

    def draw(self, screen):
        self._ensure_fonts()

        # Ceu / fundo
        for i in range(SCREEN_HEIGHT):
            t = i / SCREEN_HEIGHT
            r = int(20 + t * 14)
            g = int(28 + t * 20)
            b = int(18 + t * 12)
            pygame.draw.line(screen, (r, g, b), (0, i), (SCREEN_WIDTH, i))

        # Predios decorativos NO FUNDO (antes da grama)
        # Clip: predios nao podem vazar abaixo do chao (y=180)
        screen.set_clip(pygame.Rect(0, 0, SCREEN_WIDTH, 180))
        for b in DECO_BUILDINGS:
            self._draw_deco_building(screen, b)
        screen.set_clip(None)

        # Grama (tiles)
        tile = 48
        for row in range(4, SCREEN_HEIGHT // tile + 1):
            for col in range(SCREEN_WIDTH // tile + 1):
                c = (30, 75, 30) if (row + col) % 2 == 0 else (34, 85, 34)
                pygame.draw.rect(screen, c, (col*tile, row*tile, tile, tile))

        # Calçada (borda inferior dos predios de fundo)
        pygame.draw.rect(screen, (100, 90, 75), (0, 180, SCREEN_WIDTH, 14))
        pygame.draw.rect(screen, (85,  76, 62), (0, 192, SCREEN_WIDTH,  4))

        # Caminhos
        for w in WALKABLE:
            pygame.draw.rect(screen, PATH_EDGE,  w.inflate(6, 6), border_radius=4)
            pygame.draw.rect(screen, PATH_COLOR, w, border_radius=4)
            for px2 in range(w.x + 16, w.right, 32):
                pygame.draw.line(screen, PATH_EDGE, (px2, w.y), (px2, w.bottom), 1)
            for py2 in range(w.y + 16, w.bottom, 24):
                pygame.draw.line(screen, PATH_EDGE, (w.x, py2), (w.right, py2), 1)

        # Arvores
        trees = [(300,210),(450,195),(750,215),(200,500),(1050,210),(1150,430),(380,510),(1000,510)]
        for tx, ty in trees:
            if not self._on_walkable(tx, ty):
                pygame.draw.rect(screen, (55, 35, 15), (tx-5, ty+18, 10, 22))
                pygame.draw.circle(screen, (20, 90, 20),  (tx, ty), 30)
                pygame.draw.circle(screen, (30, 110, 30), (tx, ty), 24)
                pygame.draw.circle(screen, (40, 140, 40), (tx-7, ty-7), 14)
                pygame.draw.circle(screen, (50, 160, 50), (tx+5, ty-4), 10)

        # Postes de luz
        for lx in [130, 490, 750, 1000]:
            self._draw_lamppost(screen, lx, 230)

        # Edificios principais (casa, praca, trabalho)
        self._draw_main_building(screen, ZONES["house"]["rect"],
                                 self.loc.get("map_house"), (70, 110, 190), roof_color=(50, 80, 150))
        self._draw_main_building(screen, ZONES["plaza"]["rect"],
                                 self.loc.get("map_plaza"), (200, 165, 40), roof_color=(160, 130, 20))
        self._draw_main_building(screen, ZONES["work"]["rect"],
                                 self.loc.get("map_work"), (190, 70, 70), roof_color=(140, 40, 40))

        # Aeroporto
        self._draw_airport(screen)

        # Dica zona
        if self._near_zone:
            hint = self.loc.get(ZONES[self._near_zone]["label_key"])
            hs   = self._font.render(hint, True, WHITE)
            hx   = SCREEN_WIDTH//2 - hs.get_width()//2
            bg   = pygame.Surface((hs.get_width()+16, hs.get_height()+8), pygame.SRCALPHA)
            bg.fill((0, 0, 0, 160))
            screen.blit(bg, (hx-8, SCREEN_HEIGHT//2 + 80 - 4))
            screen.blit(hs, (hx,   SCREEN_HEIGHT//2 + 80))

        self._draw_player(screen, int(self.px), int(self.py))
        self.followers_ov.draw(screen)
        self.hud.draw(screen)

        map_hint = self._font_s.render(self.loc.get("press_m_map"), True, LIGHT_GRAY)
        screen.blit(map_hint, (SCREEN_WIDTH - map_hint.get_width() - 10,
                               SCREEN_HEIGHT - map_hint.get_height() - 10))
        q_hint = self._font_s.render(self.loc.get("j_canal"), True, LIGHT_GRAY)
        screen.blit(q_hint, (SCREEN_WIDTH - q_hint.get_width() - 10,
                             SCREEN_HEIGHT - map_hint.get_height() - q_hint.get_height() - 16))
        g_hint = self._font_s.render(self.loc.get("g_ranks"), True, LIGHT_GRAY)
        screen.blit(g_hint, (SCREEN_WIDTH - g_hint.get_width() - 10,
                             SCREEN_HEIGHT - map_hint.get_height() - q_hint.get_height() - g_hint.get_height() - 22))
        l_hint = self._font_s.render(self.loc.get("l_inventory"), True, LIGHT_GRAY)
        screen.blit(l_hint, (SCREEN_WIDTH - l_hint.get_width() - 10,
                             SCREEN_HEIGHT - map_hint.get_height() - q_hint.get_height() - g_hint.get_height() - l_hint.get_height() - 28))
        self.ranks_ov.draw(screen)
        self.inventory_ov.draw(screen)
        self.dialog.draw(screen)
        self.map_ov.draw(screen, player_scene=self._near_zone)

    # ------------------------------------------------------------------ DRAWS

    def _draw_deco_building(self, screen, b):
        GROUND_Y = 180   # nivel da calcada no mundo 1
        x, w, h  = b["x"], b["w"], b["h"]
        # Predios de fundo (y original < 200): ancorar o FUNDO ao chao
        # Predios laterais (y original >= 200): manter posicao original
        if b["y"] < 200:
            y = GROUND_Y - h
        else:
            y = b["y"]
        color = b["color"]
        dark  = tuple(max(0, c - 25) for c in color)
        light = tuple(min(255, c + 20) for c in color)

        # Sombra lateral
        pygame.draw.rect(screen, tuple(max(0,c-40) for c in color),
                         (x+w, y+4, 6, h), border_radius=2)

        # Corpo
        pygame.draw.rect(screen, color, (x, y, w, h))

        # Telhado (flat com borda)
        pygame.draw.rect(screen, dark,  (x-2, y-6, w+4, 10), border_radius=3)
        pygame.draw.rect(screen, light, (x-2, y-6, w+4,  5), border_radius=3)

        # Detalhe vertical (pilastras)
        pygame.draw.rect(screen, dark, (x, y, 5, h))
        pygame.draw.rect(screen, dark, (x+w-5, y, 5, h))

        # Janelas com luz acesa (animadas)
        t   = self._anim
        nw  = b["windows"]
        ww, wh = 12, 14
        col_gap = (w - 10) // max(1, nw)
        for col in range(nw):
            for row in range(h // 30):
                wx = x + 5 + col * col_gap + (col_gap - ww) // 2
                wy = y + 10 + row * 28
                if wy + wh > y + h - 8:
                    continue
                # Janela acesa ou apagada
                seed_val = (wx * 7 + wy * 13) % 100
                lit = seed_val > 35
                if lit:
                    blink = abs(math.sin(t * 0.3 + seed_val * 0.1))
                    wc = (
                        int(220 + blink * 20),
                        int(200 + blink * 30),
                        int(80  + blink * 20)
                    )
                else:
                    wc = tuple(max(0, c - 40) for c in color)
                pygame.draw.rect(screen, wc, (wx, wy, ww, wh), border_radius=2)
                pygame.draw.rect(screen, dark, (wx, wy, ww, wh), 1, border_radius=2)
                # Cruz da janela
                pygame.draw.line(screen, dark, (wx+ww//2, wy), (wx+ww//2, wy+wh), 1)
                pygame.draw.line(screen, dark, (wx, wy+wh//2), (wx+ww, wy+wh//2), 1)

    def _draw_lamppost(self, screen, x, y):
        t = self._anim
        pygame.draw.rect(screen, (55, 50, 40), (x-3, y-70, 6, 70))
        pygame.draw.rect(screen, (55, 50, 40), (x-3, y-70, 22,  5))
        pygame.draw.rect(screen, (50, 46, 35), (x+12, y-80, 16, 16), border_radius=3)
        bright = int(210 + math.sin(t + x) * 20)
        glow   = pygame.Surface((50, 50), pygame.SRCALPHA)
        for r in range(25, 0, -4):
            alpha = int((25-r)/25 * 50)
            pygame.draw.circle(glow, (bright, bright-30, 0, alpha), (25, 8), r)
        screen.blit(glow, (x - 10, y - 82))
        pygame.draw.circle(screen, (bright, bright-20, 40), (x+20, y-72), 5)

    def _draw_main_building(self, screen, rect, name, color, roof_color):
        x, y, w, h = rect.x, rect.y, rect.w, rect.h
        dark  = tuple(max(0, c-35) for c in color)
        light = tuple(min(255, c+35) for c in color)

        # Sombra
        pygame.draw.rect(screen, (0,0,0), (x+5, y+5, w, h), border_radius=8)

        # Telhado triangular
        pygame.draw.polygon(screen, roof_color,
                            [(x-8, y), (x+w//2, y-36), (x+w+8, y)])
        pygame.draw.polygon(screen, tuple(min(255,c+20) for c in roof_color),
                            [(x-4, y+2), (x+w//2, y-30), (x+w+4, y+2)])
        # Chamine
        pygame.draw.rect(screen, dark, (x+w-22, y-46, 12, 18), border_radius=2)
        pygame.draw.rect(screen, tuple(min(255,c+10) for c in dark),
                         (x+w-24, y-50, 16, 6), border_radius=2)

        # Corpo
        pygame.draw.rect(screen, color, rect, border_radius=6)
        # Fachada superior
        pygame.draw.rect(screen, light, (x, y, w, 18), border_radius=6)
        # Borda
        pygame.draw.rect(screen, dark, rect, 2, border_radius=6)

        # Pilastras laterais
        pygame.draw.rect(screen, dark, (x, y, 8, h), border_radius=3)
        pygame.draw.rect(screen, dark, (x+w-8, y, 8, h), border_radius=3)

        # Janelas (2 em cima)
        for wi in range(2):
            wx = x + 14 + wi * (w//2 - 8)
            wy = y + 22
            pygame.draw.rect(screen, (180, 220, 255), (wx, wy, 30, 22), border_radius=3)
            pygame.draw.rect(screen, dark, (wx, wy, 30, 22), 1, border_radius=3)
            pygame.draw.line(screen, dark, (wx+15, wy), (wx+15, wy+22), 1)
            pygame.draw.line(screen, dark, (wx, wy+11), (wx+30, wy+11), 1)

        # Porta
        dw, dh = 24, 32
        dx2 = rect.centerx - dw//2
        dy2 = rect.bottom  - dh
        pygame.draw.rect(screen, dark, (dx2, dy2, dw, dh), border_radius=4)
        pygame.draw.rect(screen, tuple(max(0,c-10) for c in dark),
                         (dx2+2, dy2+2, dw-4, dh-2), border_radius=3)
        pygame.draw.circle(screen, (200, 170, 80), (dx2+dw-6, dy2+dh//2), 3)

        # Placa com nome
        if self._font_s:
            lbl = self._font_s.render(name, True, WHITE)
            lx2 = rect.centerx - lbl.get_width()//2
            ly2 = rect.y + 4
            screen.blit(lbl, (lx2, ly2))

    def _draw_airport(self, screen):
        t        = self._anim
        unlocked = self.player.followers >= AIRPORT_UNLOCK_FOLLOWERS
        rect     = ZONES["airport"]["rect"]
        rx, ry, rw, rh = rect.x, rect.y, rect.w, rect.h
        cx = rect.centerx

        # Tarmac (pista de pouso atras do terminal)
        pygame.draw.rect(screen, (60, 60, 65), (rx - 30, ry + rh - 10, rw + 60, 55), border_radius=4)
        # Marcacoes da pista
        for i in range(rx - 10, rx + rw + 20, 30):
            pygame.draw.rect(screen, (220, 220, 180), (i, ry + rh + 12, 18, 6), border_radius=2)

        # Aviao na pista (animado: sobe/desce levemente)
        plane_y = ry + rh + 8 + int(math.sin(t * 0.8) * 3)
        plane_x = cx - 35
        if unlocked:
            plane_body = (220, 230, 245)
            plane_wing = (180, 190, 210)
            plane_acc  = (60, 140, 220)
        else:
            plane_body = (100, 100, 110)
            plane_wing = (80, 80, 90)
            plane_acc  = (70, 70, 80)
        # Fuselagem
        pygame.draw.ellipse(screen, plane_body, (plane_x, plane_y + 4, 70, 18))
        # Nariz
        pygame.draw.polygon(screen, plane_body,
                            [(plane_x + 68, plane_y + 8),
                             (plane_x + 68, plane_y + 16),
                             (plane_x + 82, plane_y + 12)])
        # Asa
        pygame.draw.polygon(screen, plane_wing,
                            [(plane_x + 22, plane_y + 10),
                             (plane_x + 38, plane_y + 10),
                             (plane_x + 44, plane_y + 28),
                             (plane_x + 16, plane_y + 28)])
        # Cauda
        pygame.draw.polygon(screen, plane_wing,
                            [(plane_x + 4, plane_y + 4),
                             (plane_x + 14, plane_y + 4),
                             (plane_x + 14, plane_y - 4)])
        # Janelas
        for wi in range(4):
            pygame.draw.circle(screen, plane_acc, (plane_x + 28 + wi * 10, plane_y + 10), 3)

        # Sombra do terminal
        pygame.draw.rect(screen, (0, 0, 0), (rx + 4, ry + 4, rw, rh), border_radius=8)

        # Terminal — desbloqueado: azul/vidro; bloqueado: cinza
        if unlocked:
            wall_c  = (50, 80, 130)
            glass_c = (130, 190, 230)
            roof_c  = (35, 55, 100)
            text_c  = WHITE
        else:
            wall_c  = (70, 70, 80)
            glass_c = (90, 90, 100)
            roof_c  = (50, 50, 60)
            text_c  = (130, 130, 140)

        # Corpo
        pygame.draw.rect(screen, wall_c, rect, border_radius=6)
        # Faixa de topo (controle de voo)
        pygame.draw.rect(screen, roof_c, (rx, ry, rw, 22), border_radius=6)
        # Janeloes de vidro (fachada)
        for gi in range(4):
            gx = rx + 14 + gi * 54
            pygame.draw.rect(screen, glass_c, (gx, ry + 28, 44, 54), border_radius=4)
            if unlocked:
                # Reflexo animado no vidro
                ref_alpha = int(60 + abs(math.sin(t * 1.2 + gi)) * 40)
                ref = pygame.Surface((44, 54), pygame.SRCALPHA)
                ref.fill((200, 230, 255, ref_alpha))
                screen.blit(ref, (gx, ry + 28))
            pygame.draw.rect(screen, roof_c, (gx, ry + 28, 44, 54), 1, border_radius=4)
            # Divisao da janela
            pygame.draw.line(screen, roof_c, (gx + 22, ry + 28), (gx + 22, ry + 82), 1)
            pygame.draw.line(screen, roof_c, (gx, ry + 55), (gx + 44, ry + 55), 1)

        # Torre de controle (canto direito)
        tower_x = rx + rw - 28
        pygame.draw.rect(screen, roof_c, (tower_x, ry - 36, 22, 40), border_radius=3)
        pygame.draw.rect(screen, glass_c, (tower_x - 4, ry - 44, 30, 16), border_radius=4)
        pygame.draw.rect(screen, roof_c,  (tower_x - 4, ry - 44, 30, 16), 1, border_radius=4)
        # Luz piscante na torre
        blink_c = (255, 80, 80) if int(t * 2) % 2 == 0 else (120, 40, 40)
        pygame.draw.circle(screen, blink_c, (tower_x + 11, ry - 50), 4)

        # Porta de entrada
        pygame.draw.rect(screen, roof_c, (cx - 18, ry + rh - 30, 36, 30), border_radius=3)
        pygame.draw.rect(screen, glass_c,(cx - 16, ry + rh - 28, 15, 27), border_radius=2)
        pygame.draw.rect(screen, glass_c,(cx - 0,  ry + rh - 28, 15, 27), border_radius=2)

        # Borda do terminal
        pygame.draw.rect(screen, roof_c, rect, 2, border_radius=6)

        # Nome
        lbl = self._font_s.render(self.loc.get("airport_label"), True, text_c)
        screen.blit(lbl, (cx - lbl.get_width()//2, ry + 5))

        # Cadeado se bloqueado
        if not unlocked:
            lk_x, lk_y = cx - 14, ry + rh // 2 - 10
            pygame.draw.rect(screen, (160, 140, 50), (lk_x, lk_y + 10, 28, 22), border_radius=4)
            pygame.draw.arc(screen, (160, 140, 50),
                            pygame.Rect(lk_x + 4, lk_y, 20, 20), 0, math.pi, 5)
            pygame.draw.circle(screen, (100, 80, 20), (cx, lk_y + 20), 5)
            # Texto de requisito (pequeno, abaixo do edificio)
            req = self._font_s.render("10k seguidores", True, (200, 180, 80))
            screen.blit(req, (cx - req.get_width()//2, ry + rh + 42))

    def _draw_player(self, screen, x, y):
        body_color = (60, 100, 180)
        legs_color = (40,  40,  80)
        skin_color = (255, 210, 170)
        hair_color = (60,  40,  20)
        offset = [0, 6, 0, -6][self._walk_frame] if self._moving else 0
        pygame.draw.ellipse(screen, (0,0,0), (x-14, y+20, 28, 8))
        pygame.draw.rect(screen, legs_color, (x-10, y+8,  8, 14 + offset), border_radius=3)
        pygame.draw.rect(screen, legs_color, (x+2,  y+8,  8, 14 - offset), border_radius=3)
        pygame.draw.rect(screen, body_color, (x-12, y-10, 24, 20), border_radius=4)
        pygame.draw.circle(screen, skin_color, (x, y - 18), 12)
        pygame.draw.rect(screen, hair_color,   (x-12, y-30, 24, 8), border_radius=4)
        ex = 4 if self._facing == "right" else (-4 if self._facing == "left" else 0)
        pygame.draw.circle(screen, (40,40,40), (x + ex - 3, y-18), 2)
        pygame.draw.circle(screen, (40,40,40), (x + ex + 3, y-18), 2)
