import pygame, math, random
from game.scenes.base_scene import BaseScene
from game.constants import *
from game.ui.hud import HUD
from game.ui.dialog import Dialog
from game.ui.followers_overlay import FollowersOverlay
from game.ui.ranks_overlay import RanksOverlay
from game.ui.inventory_overlay import InventoryOverlay

SPEED = 200

# Zonas de interacao na Cidade 2
ZONES2 = {
    "studio": pygame.Rect(80,  300, 180, 120),
    "agency": pygame.Rect(520, 200, 180, 120),
    "event":  pygame.Rect(950, 300, 180, 120),
}

# Caminhos caminhaveis
WALKABLE2 = [
    pygame.Rect(60,  300, 280, 140),
    pygame.Rect(220, 340, 420,  60),
    pygame.Rect(500, 220, 230, 180),
    pygame.Rect(600, 260, 380,  60),
    pygame.Rect(940, 300, 200, 140),
    # Caminho para o aeroporto (centro-baixo)
    pygame.Rect(560, 380, 160, 280),
    pygame.Rect(480, 500, 320, 160),
]

PORTAL_RECT   = pygame.Rect(580, 560, 120, 100)
AIRPORT2_RECT = pygame.Rect(500, 530, 280, 130)

PATH_C  = (80, 60, 120)
PATH_ED = (60, 45, 95)

# Predios de fundo (cidade futurista)
BG_BUILDINGS = [
    {"x": 0,    "y": 0,   "w": 80,  "h": 220, "color": (40,  20, 80),  "windows": 3},
    {"x": 0,    "y": 0,   "w": 55,  "h": 140, "color": (20,  40, 90),  "windows": 2},
    {"x": 175,  "y": 0,   "w": 65,  "h": 200, "color": (30,  60, 110), "windows": 3},
    {"x": 270,  "y": 0,   "w": 75,  "h": 160, "color": (60,  20, 100), "windows": 3},
    {"x": 350,  "y": 0,   "w": 60,  "h": 130, "color": (80,  30,  70), "windows": 2},
    {"x": 440,  "y": 0,   "w": 80,  "h": 180, "color": (25,  50, 100), "windows": 3},
    {"x": 730,  "y": 0,   "w": 70,  "h": 170, "color": (50,  20, 100), "windows": 3},
    {"x": 820,  "y": 0,   "w": 60,  "h": 140, "color": (30,  60,  90), "windows": 2},
    {"x": 1070, "y": 0,   "w": 75,  "h": 210, "color": (40,  30, 110), "windows": 3},
    {"x": 1160, "y": 0,   "w": 120, "h": 180, "color": (60,  20,  90), "windows": 3},
]


class City2Scene(BaseScene):
    def __init__(self, manager):
        super().__init__(manager)
        self.hud          = HUD(self.player, self.loc)
        self.dialog       = Dialog()
        self.followers_ov = FollowersOverlay(self.player, self.loc)
        self.ranks_ov     = RanksOverlay(self.player, self.loc)
        self.inventory_ov = InventoryOverlay(self.player, self.loc)

        self._font   = None
        self._font_s = None
        self._anim   = 0.0
        self._near_zone    = None
        self._near_portal  = False
        self._near_airport = False

        self.player.current_world = "city2"

        self.px = 640.0
        self.py = 400.0
        self._walk_frame = 0
        self._walk_timer = 0.0
        self._moving     = False
        self._facing     = "down"

        random.seed(99)
        self._stars = [(random.randint(0, SCREEN_WIDTH), random.randint(0, 160))
                       for _ in range(80)]

    def _ensure_fonts(self):
        if self._font is None:
            self._font  = pygame.font.SysFont("consolas", 20, bold=True)
            self._font_s= pygame.font.SysFont("consolas", 15)

    def _on_walkable(self, x, y):
        pr = pygame.Rect(x - 10, y - 10, 20, 20)
        return any(w.colliderect(pr) for w in WALKABLE2)

    # ------------------------------------------------------------------
    def handle_event(self, event):
        self.followers_ov.handle_event(event)
        self.ranks_ov.handle_event(event)
        self.inventory_ov.handle_event(event)
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE or (
                    event.key in (pygame.K_e, pygame.K_RETURN) and self._near_portal):
                self.player.save()
                self.switch_to("travel")
            elif event.key in (pygame.K_e, pygame.K_RETURN) and self._near_airport:
                self.player.save()
                self.switch_to("travel")
            elif event.key in (pygame.K_e, pygame.K_RETURN) and self._near_zone:
                self._interact(self._near_zone)

    def _interact(self, zone):
        self.player.save()
        if zone == "studio":
            self.switch_to("studio")
        elif zone == "agency":
            self.switch_to("agency")
        elif zone == "event":
            self.switch_to("event")

    # ------------------------------------------------------------------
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
            self.px = max(20, min(SCREEN_WIDTH - 20, new_x))
        if self._on_walkable(self.px, new_y):
            self.py = max(20, min(SCREEN_HEIGHT - 80, new_y))

        pr = pygame.Rect(self.px - 16, self.py - 16, 32, 32)
        self._near_zone = None
        for key, rect in ZONES2.items():
            if rect.inflate(40, 40).colliderect(pr):
                self._near_zone = key
                break
        self._near_portal  = PORTAL_RECT.inflate(30, 30).colliderect(pr)
        self._near_airport = AIRPORT2_RECT.inflate(20, 20).colliderect(pr)

    # ------------------------------------------------------------------
    def draw(self, screen):
        self._ensure_fonts()
        t = self._anim

        # === CEU NOTURNO ROXO/AZUL ===
        for i in range(SCREEN_HEIGHT):
            frac = i / SCREEN_HEIGHT
            r = int(8  + frac * 12)
            g = int(5  + frac * 10)
            b = int(30 + frac * 20)
            pygame.draw.line(screen, (r, g, b), (0, i), (SCREEN_WIDTH, i))

        # Estrelas
        for sx, sy in self._stars:
            blink = abs(math.sin(t * 1.5 + sx * 0.05))
            c = int(120 + blink * 135)
            pygame.draw.circle(screen, (c, c, int(c * 0.8)), (sx, sy), 1)

        # Lua grande
        pygame.draw.circle(screen, (220, 215, 180), (1100, 60), 45)
        pygame.draw.circle(screen, (8, 5, 30),      (1120, 45), 36)

        # Predios de fundo futuristas
        # Clip: predios nao podem vazar abaixo do chao (y=190)
        screen.set_clip(pygame.Rect(0, 0, SCREEN_WIDTH, 190))
        for b in BG_BUILDINGS:
            self._draw_bg_building(screen, b)
        screen.set_clip(None)

        # Calcada neon
        pygame.draw.rect(screen, (25, 18, 55), (0, 190, SCREEN_WIDTH, 16))
        neon_hue = int(t * 60) % 360
        pygame.draw.rect(screen, self._rgb(neon_hue), (0, 190, SCREEN_WIDTH, 3))

        # Chao (tiles roxos)
        tile = 48
        for row in range(4, SCREEN_HEIGHT // tile + 1):
            for col in range(SCREEN_WIDTH // tile + 1):
                c = (18, 12, 38) if (row + col) % 2 == 0 else (22, 15, 45)
                pygame.draw.rect(screen, c, (col*tile, row*tile, tile, tile))

        # Caminhos
        for w in WALKABLE2:
            pygame.draw.rect(screen, PATH_ED, w.inflate(6, 6), border_radius=4)
            pygame.draw.rect(screen, PATH_C,  w, border_radius=4)
            for px2 in range(w.x + 16, w.right, 32):
                pygame.draw.line(screen, PATH_ED, (px2, w.y), (px2, w.bottom), 1)
            for py2 in range(w.y + 16, w.bottom, 24):
                pygame.draw.line(screen, PATH_ED, (w.x, py2), (w.right, py2), 1)

        # Arvores neon
        for tx, ty in [(260,220),(490,215),(780,215),(1050,230),(350,520),(950,510)]:
            if not self._on_walkable(tx, ty):
                pygame.draw.rect(screen, (40, 15, 50), (tx-5, ty+18, 10, 22))
                neon_green = self._rgb(int(t * 40 + tx) % 360)
                pygame.draw.circle(screen, (20, 60, 40),   (tx, ty), 28)
                pygame.draw.circle(screen, neon_green,     (tx, ty), 22)
                pygame.draw.circle(screen, (80, 200, 120), (tx-7, ty-7), 12)

        # Postes neon
        for lx in [150, 510, 770, 1020]:
            self._draw_neon_lamppost(screen, lx, 240)

        # Edificios principais
        self._draw_city2_building(screen, ZONES2["studio"],
                                  self.loc.get("city2_studio"),  (100, 40, 180), (70, 20, 140))
        self._draw_city2_building(screen, ZONES2["agency"],
                                  self.loc.get("city2_agency"),  (20, 100, 180), (10, 70, 140))
        self._draw_city2_building(screen, ZONES2["event"],
                                  self.loc.get("city2_event"),   (180, 40, 100), (140, 20, 70))

        # Portal de retorno
        self._draw_portal(screen)

        # Aeroporto futurista
        self._draw_airport2(screen)

        # Dica zona / portal / aeroporto
        hint_txt = None
        if self._near_airport:
            hint_txt = self.loc.get("airport_prompt")
        elif self._near_portal:
            hint_txt = self.loc.get("city2_back")
        elif self._near_zone:
            hint_txt = self.loc.get("press_e_interact")
            z_rect = ZONES2[self._near_zone]
            pygame.draw.rect(screen, YELLOW, z_rect, 3, border_radius=6)

        if hint_txt:
            hs = self._font.render(hint_txt, True, WHITE)
            hx = SCREEN_WIDTH//2 - hs.get_width()//2
            bg = pygame.Surface((hs.get_width()+16, hs.get_height()+8), pygame.SRCALPHA)
            bg.fill((0, 0, 0, 160))
            screen.blit(bg, (hx-8, SCREEN_HEIGHT//2 + 80 - 4))
            screen.blit(hs, (hx,   SCREEN_HEIGHT//2 + 80))

        self._draw_player(screen, int(self.px), int(self.py))

        # Titulo
        title = self._font.render(self.loc.get("scene_city2"), True,
                                  self._rgb(int(t * 40) % 360))
        screen.blit(title, (SCREEN_WIDTH//2 - title.get_width()//2, 12))

        # Hints de teclado
        back = self._font_s.render(self.loc.get("esc_back"), True, (100, 80, 160))
        screen.blit(back, (10, SCREEN_HEIGHT - 28))
        q_hint = self._font_s.render(self.loc.get("j_canal"), True, (100, 80, 160))
        screen.blit(q_hint, (SCREEN_WIDTH - q_hint.get_width() - 10, SCREEN_HEIGHT - 28))
        g_hint = self._font_s.render(self.loc.get("g_ranks"), True, (100, 80, 160))
        screen.blit(g_hint, (SCREEN_WIDTH - g_hint.get_width() - 10, SCREEN_HEIGHT - 48))
        l_hint = self._font_s.render(self.loc.get("l_inventory"), True, (100, 80, 160))
        screen.blit(l_hint, (SCREEN_WIDTH - l_hint.get_width() - 10, SCREEN_HEIGHT - 68))

        self.followers_ov.draw(screen)
        self.ranks_ov.draw(screen)
        self.inventory_ov.draw(screen)
        self.hud.draw(screen)
        self.dialog.draw(screen)

    # ------------------------------------------------------------------ DRAWS

    def _draw_bg_building(self, screen, b):
        GROUND_Y = 190   # nivel da calcada neon no mundo 2
        x, w, h  = b["x"], b["w"], b["h"]
        # Ancorar o FUNDO do predio ao chao (nunca flutuar)
        y = GROUND_Y - h
        color = b["color"]
        dark  = tuple(max(0, c - 20) for c in color)
        light = tuple(min(255, c + 30) for c in color)
        t = self._anim

        # Sombra
        pygame.draw.rect(screen, tuple(max(0, c - 30) for c in color),
                         (x + w, y + 4, 6, h), border_radius=2)
        pygame.draw.rect(screen, color, (x, y, w, h))
        pygame.draw.rect(screen, dark,  (x - 2, y - 6, w + 4, 10), border_radius=3)

        # Linha neon no topo
        neon_c = self._rgb((int(t * 30) + x) % 360)
        pygame.draw.rect(screen, neon_c, (x - 2, y - 6, w + 4, 3), border_radius=3)

        nw = b["windows"]
        ww, wh = 12, 14
        col_gap = (w - 10) // max(1, nw)
        for col in range(nw):
            for row in range(h // 30):
                wx = x + 5 + col * col_gap + (col_gap - ww) // 2
                wy = y + 10 + row * 28
                if wy + wh > y + h - 8:
                    continue
                seed_val = (wx * 7 + wy * 13) % 100
                lit = seed_val > 30
                if lit:
                    blink = abs(math.sin(t * 0.3 + seed_val * 0.1))
                    # Janelas em cores neon (azul/roxo/rosa)
                    hue = (seed_val * 4 + int(t * 20)) % 360
                    wc  = self._rgb(hue)
                    wc  = tuple(min(255, int(c * (0.7 + blink * 0.3))) for c in wc)
                else:
                    wc = tuple(max(0, c - 40) for c in color)
                pygame.draw.rect(screen, wc, (wx, wy, ww, wh), border_radius=2)
                pygame.draw.rect(screen, dark, (wx, wy, ww, wh), 1, border_radius=2)

    def _draw_neon_lamppost(self, screen, x, y):
        t = self._anim
        pygame.draw.rect(screen, (30, 25, 50), (x-3, y-70, 6, 70))
        pygame.draw.rect(screen, (30, 25, 50), (x-3, y-70, 22, 5))
        hue = (int(t * 80) + x) % 360
        nc  = self._rgb(hue)
        pygame.draw.rect(screen, nc, (x+12, y-80, 16, 16), border_radius=3)
        glow = pygame.Surface((60, 60), pygame.SRCALPHA)
        for r in range(28, 0, -4):
            alpha = int((28 - r) / 28 * 60)
            pygame.draw.circle(glow, (*nc, alpha), (28, 8), r)
        screen.blit(glow, (x - 10, y - 82))

    def _draw_city2_building(self, screen, rect, name, color, roof_color):
        x, y, w, h = rect.x, rect.y, rect.w, rect.h
        dark  = tuple(max(0, c - 35) for c in color)
        light = tuple(min(255, c + 40) for c in color)
        t = self._anim

        # Sombra
        pygame.draw.rect(screen, (0, 0, 0), (x + 5, y + 5, w, h), border_radius=8)

        # Telhado piramidal
        pygame.draw.polygon(screen, roof_color,
                            [(x - 8, y), (x + w//2, y - 40), (x + w + 8, y)])
        pygame.draw.polygon(screen, light,
                            [(x - 4, y + 2), (x + w//2, y - 34), (x + w + 4, y + 2)])

        # Corpo
        pygame.draw.rect(screen, color, rect, border_radius=6)
        # Fachada de topo
        pygame.draw.rect(screen, light, (x, y, w, 20), border_radius=6)
        # Borda
        pygame.draw.rect(screen, dark, rect, 2, border_radius=6)

        # Borda neon pulsante
        neon_c = self._rgb((int(t * 60) + x) % 360)
        pygame.draw.rect(screen, neon_c, rect, 1, border_radius=6)

        # Janelas
        for wi in range(2):
            wx = x + 14 + wi * (w//2 - 8)
            wy = y + 24
            wc = tuple(min(255, c + 80) for c in color)
            pygame.draw.rect(screen, wc, (wx, wy, 32, 24), border_radius=3)
            pygame.draw.rect(screen, dark, (wx, wy, 32, 24), 1, border_radius=3)
            pygame.draw.line(screen, dark, (wx+16, wy), (wx+16, wy+24), 1)
            pygame.draw.line(screen, dark, (wx, wy+12), (wx+32, wy+12), 1)

        # Porta
        dw, dh = 26, 34
        dx2 = rect.centerx - dw//2
        dy2 = rect.bottom - dh
        pygame.draw.rect(screen, dark, (dx2, dy2, dw, dh), border_radius=4)
        pygame.draw.rect(screen, tuple(min(255, c + 40) for c in color),
                         (dx2 + 2, dy2 + 2, dw - 4, dh - 2), border_radius=3)
        pygame.draw.circle(screen, (220, 200, 80), (dx2 + dw - 6, dy2 + dh//2), 3)

        # Nome
        if self._font_s:
            lbl = self._font_s.render(name, True, WHITE)
            screen.blit(lbl, (rect.centerx - lbl.get_width()//2, y + 5))

    def _draw_portal(self, screen):
        t  = self._anim
        cx = PORTAL_RECT.centerx
        cy = PORTAL_RECT.centery
        # Anel externo pulsante
        for r in range(38, 20, -4):
            alpha = int((38 - r) / 18 * 180)
            hue   = (int(t * 80) + r * 10) % 360
            c     = self._rgb(hue)
            surf  = pygame.Surface((r * 2 + 4, r * 2 + 4), pygame.SRCALPHA)
            pygame.draw.circle(surf, (*c, alpha), (r + 2, r + 2), r, 4)
            screen.blit(surf, (cx - r - 2, cy - r - 2))

        # Centro do portal (buraco escuro com brilho)
        pygame.draw.circle(screen, (5, 3, 20), (cx, cy), 22)
        for r in range(20, 0, -4):
            hue = (int(t * 120)) % 360
            c   = self._rgb(hue)
            pygame.draw.circle(screen, c, (cx, cy), r, 1)

        # Rotacao de particulas ao redor
        for i in range(8):
            angle = math.radians(i * 45 + t * 90)
            px2   = cx + int(math.cos(angle) * 32)
            py2   = cy + int(math.sin(angle) * 32)
            hue2  = (int(t * 80) + i * 45) % 360
            pygame.draw.circle(screen, self._rgb(hue2), (px2, py2), 4)

        # Label
        if self._font_s:
            lbl = self._font_s.render(self.loc.get("city2_back"), True, (200, 180, 255))
            screen.blit(lbl, (cx - lbl.get_width()//2, cy + 44))

    def _draw_airport2(self, screen):
        t  = self._anim
        ax, ay, aw, ah = AIRPORT2_RECT.x, AIRPORT2_RECT.y, AIRPORT2_RECT.w, AIRPORT2_RECT.h

        # Pista de pouso (neon escuro)
        pygame.draw.rect(screen, (12, 8, 28), (ax, ay + 30, aw, ah - 30), border_radius=6)
        pygame.draw.rect(screen, (14, 10, 32), (ax, ay + 30, aw, ah - 30), 2, border_radius=6)

        # Marcacoes da pista neon
        neon_line = self._rgb((int(t * 60)) % 360)
        for i in range(ax + 20, ax + aw - 20, 30):
            pygame.draw.rect(screen, neon_line, (i, ay + ah // 2, 18, 4), border_radius=2)

        # Terminal futurista
        pygame.draw.rect(screen, (25, 15, 55), (ax, ay, aw, 38), border_radius=8)
        pygame.draw.rect(screen, (40, 20, 80), (ax, ay, aw, 38), 2, border_radius=8)

        # Janelas de vidro do terminal
        for wi in range(6):
            wx = ax + 16 + wi * 42
            wc = self._rgb((int(t * 40) + wi * 60) % 360)
            wc = tuple(min(200, c) for c in wc)
            pygame.draw.rect(screen, wc, (wx, ay + 8, 26, 20), border_radius=3)
            pygame.draw.rect(screen, (0, 0, 0), (wx, ay + 8, 26, 20), 1, border_radius=3)

        # Torre de controle neon
        tx = ax + aw - 30
        pygame.draw.rect(screen, (20, 10, 50), (tx, ay - 40, 20, 40))
        pygame.draw.rect(screen, (35, 18, 80), (tx - 8, ay - 50, 36, 16), border_radius=4)
        # Luz piscante no topo
        blink = abs(math.sin(t * 3))
        blink_c = (int(255 * blink), 0, int(80 * blink))
        pygame.draw.circle(screen, blink_c, (tx + 10, ay - 52), 5)
        pygame.draw.circle(screen, (255, 255, 255), (tx + 10, ay - 52), 5, 1)

        # Aviao animado na pista (neon)
        plane_x = ax + 10 + int((t * 40) % (aw - 40))
        plane_y = ay + 50
        # Fuselagem
        pygame.draw.ellipse(screen, (180, 220, 255), (plane_x, plane_y, 50, 12))
        pygame.draw.polygon(screen, (180, 220, 255),
                            [(plane_x + 48, plane_y + 3),
                             (plane_x + 48, plane_y + 9),
                             (plane_x + 60, plane_y + 6)])
        # Asa
        pygame.draw.polygon(screen, (120, 160, 220),
                            [(plane_x + 14, plane_y + 6),
                             (plane_x + 28, plane_y + 6),
                             (plane_x + 32, plane_y + 18),
                             (plane_x + 10, plane_y + 18)])
        # Luz neon no aviao
        lc = self._rgb((int(t * 80) + plane_x) % 360)
        pygame.draw.circle(screen, lc, (plane_x + 4, plane_y + 6), 3)

        # Label do aeroporto
        if self._font_s:
            lbl = self._font_s.render(self.loc.get("airport_label"), True,
                                      self._rgb(int(t * 50) % 360))
            screen.blit(lbl, (ax + aw // 2 - lbl.get_width() // 2, ay - 18))

        # Highlight amarelo quando perto
        if self._near_airport:
            pygame.draw.rect(screen, YELLOW, AIRPORT2_RECT, 3, border_radius=6)

    def _draw_player(self, screen, x, y):
        body_color = (60, 100, 180)
        legs_color = (40, 40, 80)
        skin_color = (255, 210, 170)
        hair_color = (60, 40, 20)
        offset = [0, 6, 0, -6][self._walk_frame] if self._moving else 0
        pygame.draw.ellipse(screen, (0, 0, 0), (x - 14, y + 20, 28, 8))
        pygame.draw.rect(screen, legs_color, (x - 10, y + 8, 8, 14 + offset), border_radius=3)
        pygame.draw.rect(screen, legs_color, (x + 2,  y + 8, 8, 14 - offset), border_radius=3)
        pygame.draw.rect(screen, body_color, (x - 12, y - 10, 24, 20), border_radius=4)
        pygame.draw.circle(screen, skin_color, (x, y - 18), 12)
        pygame.draw.rect(screen, hair_color,   (x - 12, y - 30, 24, 8), border_radius=4)
        ex = 4 if self._facing == "right" else (-4 if self._facing == "left" else 0)
        pygame.draw.circle(screen, (40, 40, 40), (x + ex - 3, y - 18), 2)
        pygame.draw.circle(screen, (40, 40, 40), (x + ex + 3, y - 18), 2)

    def _rgb(self, hue):
        hue = hue % 360
        if hue < 120:   r = int(255*(120-hue)/120); g = int(255*hue/120);     b = 0
        elif hue < 240: r = 0;  g = int(255*(240-hue)/120); b = int(255*(hue-120)/120)
        else:           r = int(255*(hue-240)/120); g = 0; b = int(255*(360-hue)/120)
        return (r, g, b)
