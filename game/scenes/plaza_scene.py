import pygame, math, random
from game.scenes.base_scene import BaseScene
from game.constants import *
from game.ui.hud import HUD
from game.ui.dialog import Dialog
from game.ui.followers_overlay import FollowersOverlay
from game.ui.ranks_overlay import RanksOverlay
from game.ui.inventory_overlay import InventoryOverlay
from game.ui.missions_overlay import MissionsOverlay

# Predios decorativos nas laterais da praca
# (x, y, w, h, cor_principal, num_janelas_cols, num_janelas_rows, seed)
SIDE_BUILDINGS = [
    # === Lateral esquerda (fora da praca, na grama) ===
    {"x": 0,   "y": 0,   "w": 95,  "h": 310, "color": (65,  75, 110), "cols": 2, "rows": 5, "seed": 1},
    {"x": 95,  "y": 0,   "w": 70,  "h": 220, "color": (85,  60,  80), "cols": 1, "rows": 4, "seed": 7},
    # === Lateral direita (fora da praca, na grama) ===
    {"x": 1185,"y": 0,   "w": 95,  "h": 300, "color": (70,  90,  80), "cols": 2, "rows": 5, "seed": 3},
    {"x": 1115,"y": 0,   "w": 70,  "h": 210, "color": (90,  70,  55), "cols": 1, "rows": 4, "seed": 9},
    # === Fundo esquerdo (acima da praca) ===
    {"x": 120, "y": 0,   "w": 95,  "h": 145, "color": (55,  70, 100), "cols": 2, "rows": 2, "seed": 2},
    {"x": 215, "y": 0,   "w": 80,  "h": 125, "color": (80,  55,  75), "cols": 2, "rows": 2, "seed": 5},
    # === Fundo centro-esquerdo (BURACO que usuario indicou) ===
    {"x": 300, "y": 0,   "w": 90,  "h": 138, "color": (60,  95,  85), "cols": 2, "rows": 2, "seed": 13},
    {"x": 390, "y": 0,   "w": 80,  "h": 115, "color": (75,  65, 100), "cols": 2, "rows": 2, "seed": 14},
    {"x": 470, "y": 0,   "w": 70,  "h": 130, "color": (55,  80,  60), "cols": 1, "rows": 2, "seed": 15},
    # === Fundo centro ===
    {"x": 545, "y": 0,   "w": 85,  "h": 135, "color": (60,  85,  70), "cols": 2, "rows": 2, "seed": 4},
    {"x": 660, "y": 0,   "w": 90,  "h": 115, "color": (95,  65,  55), "cols": 2, "rows": 2, "seed": 6},
    # === Fundo centro-direito (BURACO que usuario indicou) ===
    {"x": 755, "y": 0,   "w": 85,  "h": 140, "color": (65,  75, 100), "cols": 2, "rows": 2, "seed": 16},
    {"x": 840, "y": 0,   "w": 80,  "h": 120, "color": (90,  55,  70), "cols": 2, "rows": 2, "seed": 17},
    {"x": 920, "y": 0,   "w": 75,  "h": 105, "color": (50,  85,  80), "cols": 1, "rows": 2, "seed": 18},
    # === Fundo direito ===
    {"x": 1000,"y": 0,   "w": 85,  "h": 138, "color": (65,  80,  95), "cols": 2, "rows": 2, "seed": 8},
    {"x": 1085,"y": 0,   "w": 80,  "h": 118, "color": (75,  60,  90), "cols": 2, "rows": 2, "seed": 11},
]

SPEED = 180

PATH_COLOR = (180, 160, 120)
PATH_EDGE  = (150, 130, 95)

# Caminhos caminhaveis dentro da praca
WALKABLE = [
    # Entrada (baixo ao centro)
    pygame.Rect(580, 480, 120, 240),
    # Caminho horizontal central
    pygame.Rect(120, 420, 1040, 100),
    # Caminho vertical esquerdo (loja tech)
    pygame.Rect(200, 270, 100, 200),
    # Caminho vertical direito (loja comida)
    pygame.Rect(960, 270, 100, 200),
    # Caminho horizontal superior (liga as duas lojas pelo chafariz)
    pygame.Rect(200, 270, 860, 90),
    # Area em frente ao chafariz
    pygame.Rect(490, 330, 300, 150),
]

class PlazaScene(BaseScene):
    def __init__(self, manager):
        super().__init__(manager)
        self.hud    = HUD(self.player, self.loc)
        self.dialog = Dialog()
        self.followers_ov = FollowersOverlay(self.player, self.loc)
        self.ranks_ov = RanksOverlay(self.player, self.loc)
        self.inventory_ov = InventoryOverlay(self.player, self.loc)
        self.missions_ov = MissionsOverlay(self.player, self.loc)
        self._font  = None
        self._font_s= None

        # Spawn na entrada
        self.px = 640.0
        self.py = 530.0
        self._near     = None
        self._near_npc = False
        self._anim    = 0.0
        self._walk_frame = 0
        self._walk_timer = 0.0
        self._moving     = False

        # NPC de missoes (posicao e zona de interacao)
        self.npc_x = 640
        self.npc_y = 460
        self.npc_zone = pygame.Rect(self.npc_x - 50, self.npc_y - 60, 100, 90)

        self.zones = {
            "shop_tech": pygame.Rect(120,  150, 200, 140),
            "shop_food": pygame.Rect(960,  150, 200, 140),
            "fountain":  pygame.Rect(490,  250, 300, 160),
        }

    def _ensure_fonts(self):
        if self._font is None:
            self._font  = pygame.font.SysFont("consolas", 20, bold=True)
            self._font_s= pygame.font.SysFont("consolas", 15)

    def _on_walkable(self, x, y):
        pr = pygame.Rect(x - 10, y - 10, 20, 20)
        return any(w.colliderect(pr) for w in WALKABLE)

    # ------------------------------------------------------------------
    def handle_event(self, event):
        self.missions_ov.handle_event(event)
        if self.missions_ov.visible:
            return
        self.followers_ov.handle_event(event)
        self.ranks_ov.handle_event(event)
        self.inventory_ov.handle_event(event)
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.player.save()
                self.switch_to("game_world")
            if event.key in (pygame.K_e, pygame.K_RETURN):
                if self._near_npc:
                    self.missions_ov.open()
                elif self._near == "fountain":
                    self.dialog.show(self.loc.get("fountain_splash"))
                    self.player.eat(5)
                elif self._near in ("shop_tech", "shop_food"):
                    self.player.save()
                    self.switch_to("shop", shop_type=self._near)

    # ------------------------------------------------------------------
    def update(self, dt):
        self.missions_ov.update(dt)
        self.followers_ov.update(dt)
        self.ranks_ov.update(dt)
        self.inventory_ov.update(dt)
        self.dialog.update(dt)
        self._anim += dt

        if self.missions_ov.visible:
            return

        keys = pygame.key.get_pressed()
        dx = dy = 0
        if keys[pygame.K_LEFT]  or keys[pygame.K_a]: dx -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]: dx += 1
        if keys[pygame.K_UP]    or keys[pygame.K_w]: dy -= 1
        if keys[pygame.K_DOWN]  or keys[pygame.K_s]: dy += 1

        self._moving = (dx != 0 or dy != 0)
        if self._moving:
            self._walk_timer += dt
            if self._walk_timer >= 0.15:
                self._walk_frame = (self._walk_frame + 1) % 4
                self._walk_timer = 0.0
        if dx != 0 and dy != 0:
            dx *= 0.707; dy *= 0.707

        new_x = self.px + dx * SPEED * dt
        new_y = self.py + dy * SPEED * dt

        # Rect de colisao do NPC (impede o jogador de passar por cima)
        npc_obs = pygame.Rect(self.npc_x - 16, self.npc_y - 36, 32, 52)
        pr_nx = pygame.Rect(new_x - 10, self.py - 10, 20, 20)
        pr_ny = pygame.Rect(self.px - 10, new_y - 10, 20, 20)

        if self._on_walkable(new_x, self.py) and not npc_obs.colliderect(pr_nx):
            self.px = max(20, min(SCREEN_WIDTH - 20, new_x))
        if self._on_walkable(self.px, new_y) and not npc_obs.colliderect(pr_ny):
            self.py = max(60, min(SCREEN_HEIGHT - 20, new_y))

        pr = pygame.Rect(self.px-16, self.py-16, 32, 32)
        self._near = None
        for key, rect in self.zones.items():
            if rect.inflate(60, 60).colliderect(pr):
                self._near = key
                break

        self._near_npc = self.npc_zone.inflate(20, 20).colliderect(pr)

    # ------------------------------------------------------------------
    def draw(self, screen):
        self._ensure_fonts()

        # Fundo (grama / terra fora da praca)
        screen.fill((50, 90, 45))
        tile = 48
        for row in range(SCREEN_HEIGHT // tile + 1):
            for col in range(SCREEN_WIDTH // tile + 1):
                c = (46, 84, 42) if (row+col)%2==0 else (52, 94, 48)
                pygame.draw.rect(screen, c, (col*tile, row*tile, tile, tile))

        # Predios decorativos nas laterais (desenhados antes do piso)
        self._draw_side_buildings(screen)

        # Piso de pedra da praca (area interna)
        praca_rect = pygame.Rect(100, 140, SCREEN_WIDTH - 200, SCREEN_HEIGHT - 200)
        for row in range(praca_rect.h // 40 + 1):
            for col in range(praca_rect.w // 56 + 1):
                c = (155, 145, 125) if (row+col)%2==0 else (168, 158, 138)
                rx = praca_rect.x + col * 56
                ry = praca_rect.y + row * 40
                pygame.draw.rect(screen, c, (rx, ry, 56, 40))
                pygame.draw.rect(screen, (130, 120, 100), (rx, ry, 56, 40), 1)

        # Caminhos de pedra mais clara (destacados)
        for w in WALKABLE:
            pygame.draw.rect(screen, PATH_EDGE,  w.inflate(4, 4), border_radius=3)
            pygame.draw.rect(screen, PATH_COLOR, w, border_radius=3)
            # Linhas de bloco
            for px2 in range(w.x + 28, w.right, 56):
                pygame.draw.line(screen, PATH_EDGE, (px2, w.y+2), (px2, w.bottom-2), 1)
            for py2 in range(w.y + 20, w.bottom, 40):
                pygame.draw.line(screen, PATH_EDGE, (w.x+2, py2), (w.right-2, py2), 1)

        # Borda da praca (mureta)
        pygame.draw.rect(screen, (110, 90, 65), praca_rect, 10, border_radius=8)

        # Lampioes decorativos
        for lx in [160, 560, 720, 1120]:
            self._draw_lamppost(screen, lx, 400)

        # Arbustos nos cantos
        for bx, by in [(130,170),(1100,170),(130,550),(1100,550)]:
            pygame.draw.circle(screen, (30, 110, 40), (bx, by), 28)
            pygame.draw.circle(screen, (40, 140, 50), (bx, by), 22)
            pygame.draw.circle(screen, (50, 160, 60), (bx-6, by-6), 12)

        # Lojas
        self._draw_shop(screen, self.zones["shop_tech"], self.loc.get("shop_tech"), (60, 100, 200))
        self._draw_shop(screen, self.zones["shop_food"], self.loc.get("shop_food"), (60, 170, 80))

        # Chafariz
        self._draw_fountain(screen)

        # NPC de missoes
        self._draw_npc(screen, self.npc_x, self.npc_y)

        # Destaque zona proxima
        hint_txt = None
        if self._near_npc:
            hint_txt = self.loc.get("npc_talk")
        elif self._near:
            zone_r = self.zones[self._near]
            pygame.draw.rect(screen, YELLOW, zone_r, 3, border_radius=6)
            hint_txt = self.loc.get("press_e_interact")

        if hint_txt:
            hs   = self._font.render(hint_txt, True, WHITE)
            hx   = SCREEN_WIDTH//2 - hs.get_width()//2
            bg   = pygame.Surface((hs.get_width()+16, hs.get_height()+8), pygame.SRCALPHA)
            bg.fill((0,0,0,160))
            screen.blit(bg, (hx-8, SCREEN_HEIGHT - 120))
            screen.blit(hs, (hx,   SCREEN_HEIGHT - 116))

        self._draw_player(screen, int(self.px), int(self.py))

        title = self._font.render(self.loc.get("scene_plaza"), True, (220, 200, 140))
        screen.blit(title, (SCREEN_WIDTH//2 - title.get_width()//2, 12))
        back = self._font_s.render(self.loc.get("esc_back"), True, GRAY)
        screen.blit(back, (10, SCREEN_HEIGHT - 28))
        q_hint = self._font_s.render(self.loc.get("j_canal"), True, LIGHT_GRAY)
        screen.blit(q_hint, (SCREEN_WIDTH - q_hint.get_width() - 10, SCREEN_HEIGHT - 28))
        l_hint = self._font_s.render(self.loc.get("l_inventory"), True, LIGHT_GRAY)
        screen.blit(l_hint, (SCREEN_WIDTH - l_hint.get_width() - 10, SCREEN_HEIGHT - 68))
        g_hint = self._font_s.render(self.loc.get("g_ranks"), True, LIGHT_GRAY)
        screen.blit(g_hint, (SCREEN_WIDTH - g_hint.get_width() - 10, SCREEN_HEIGHT - 48))

        self.followers_ov.draw(screen)
        self.ranks_ov.draw(screen)
        self.inventory_ov.draw(screen)
        self.missions_ov.draw(screen)
        self.hud.draw(screen)
        self.dialog.draw(screen)

    def _draw_side_buildings(self, screen):
        t = self._anim
        for b in SIDE_BUILDINGS:
            x, y, w, h = b["x"], b["y"], b["w"], b["h"]
            color = b["color"]
            cols, rows, seed = b["cols"], b["rows"], b["seed"]
            dark  = tuple(max(0, c - 35) for c in color)
            light = tuple(min(255, c + 30) for c in color)

            # Corpo do predio
            pygame.draw.rect(screen, color, (x, y, w, h))
            # Faixa escura no topo
            pygame.draw.rect(screen, dark,  (x, y, w, 18))
            # Detalhes de pilastras verticais
            for px2 in range(x + w//3, x + w, w//3):
                pygame.draw.rect(screen, dark, (px2 - 3, y, 6, h))

            # Janelas animadas
            win_w, win_h = 16, 14
            pad_x = (w - cols * win_w - (cols - 1) * 8) // 2
            pad_y = 26
            gap_x, gap_y = 8, 12
            for row in range(rows):
                for col in range(cols):
                    wx2 = x + pad_x + col * (win_w + gap_x)
                    wy2 = y + pad_y + row * (win_h + gap_y)
                    # Janela acesa ou apagada (deterministica com base no seed + posicao + tempo)
                    phase = seed * 137 + row * 31 + col * 17
                    lit   = math.sin(t * 0.4 + phase) > -0.3
                    if lit:
                        pygame.draw.rect(screen, (240, 220, 140), (wx2, wy2, win_w, win_h), border_radius=2)
                        # Brilho interno
                        pygame.draw.rect(screen, (255, 245, 180), (wx2+2, wy2+2, win_w-4, win_h//2), border_radius=1)
                    else:
                        pygame.draw.rect(screen, (20, 22, 35), (wx2, wy2, win_w, win_h), border_radius=2)
                    # Moldura da janela
                    pygame.draw.rect(screen, light, (wx2, wy2, win_w, win_h), 1, border_radius=2)

            # Telhado (borda elevada)
            pygame.draw.rect(screen, dark, (x - 4, y - 6, w + 8, 10), border_radius=2)
            # Borda do predio
            pygame.draw.rect(screen, dark, (x, y, w, h), 2)

    def _draw_lamppost(self, screen, x, y):
        t = self._anim
        # Poste
        pygame.draw.rect(screen, (60, 50, 35), (x-3, y-80, 6, 80))
        # Braço
        pygame.draw.rect(screen, (60, 50, 35), (x-3, y-80, 24, 5))
        # Luminaria
        pygame.draw.rect(screen, (50, 46, 30), (x+14, y-90, 18, 18), border_radius=3)
        # Glow
        bright = int(220 + math.sin(t + x) * 20)
        glow = pygame.Surface((60, 60), pygame.SRCALPHA)
        for r in range(30, 0, -5):
            alpha = int((30-r)/30 * 40)
            pygame.draw.circle(glow, (bright, bright-30, 0, alpha), (30, 10), r)
        screen.blit(glow, (x+3, y-90))
        pygame.draw.circle(screen, (bright, bright-20, 50), (x+23, y-82), 5)

    def _draw_shop(self, screen, rect, name, color):
        dark = tuple(max(0, c-40) for c in color)
        light= tuple(min(255, c+40) for c in color)
        # Telhado triangular
        pygame.draw.polygon(screen, dark,
                            [(rect.x-12, rect.y),
                             (rect.centerx, rect.y - 50),
                             (rect.right+12, rect.y)])
        pygame.draw.polygon(screen, tuple(max(0,c-20) for c in color),
                            [(rect.x-8, rect.y+2),
                             (rect.centerx, rect.y - 44),
                             (rect.right+8, rect.y+2)])
        # Corpo
        pygame.draw.rect(screen, color, rect, border_radius=6)
        # Faixa do topo
        pygame.draw.rect(screen, dark, (rect.x, rect.y, rect.w, 22), border_radius=6)
        # Janelas (vitrines)
        for wx in [rect.x+12, rect.right-62]:
            pygame.draw.rect(screen, (180, 220, 255), (wx, rect.y+28, 50, 45), border_radius=4)
            pygame.draw.rect(screen, light,           (wx, rect.y+28, 50, 45), 2, border_radius=4)
            pygame.draw.line(screen, light, (wx+25, rect.y+28), (wx+25, rect.y+73), 1)
            pygame.draw.line(screen, light, (wx,    rect.y+50), (wx+50, rect.y+50), 1)
        # Porta
        dw, dh = 26, 40
        dx = rect.centerx - dw//2
        dy = rect.bottom  - dh
        pygame.draw.rect(screen, DARK_BROWN, (dx, dy, dw, dh), border_radius=4)
        pygame.draw.circle(screen, (200,170,80), (dx+dw-7, dy+dh//2), 4)
        # Nome
        lbl = self._font_s.render(name, True, WHITE)
        screen.blit(lbl, (rect.centerx - lbl.get_width()//2, rect.y + 5))

    def _draw_fountain(self, screen):
        r  = self.zones["fountain"]
        cx = r.centerx
        cy = r.centery - 10
        t  = self._anim

        # Base circular (piso)
        pygame.draw.ellipse(screen, (130, 115, 95), (cx-95, cy+30, 190, 55))
        # Bacia grande
        pygame.draw.ellipse(screen, (110, 130, 160), (cx-85, cy+18, 170, 40))
        pygame.draw.ellipse(screen, (90,  110, 145), (cx-80, cy+22, 160, 30))
        # Agua na bacia
        pygame.draw.ellipse(screen, (70, 150, 200), (cx-72, cy+26, 144, 22))
        # Pilar
        pygame.draw.rect(screen, (130, 140, 160), (cx-12, cy-50, 24, 72), border_radius=5)
        pygame.draw.rect(screen, (110, 120, 140), (cx-18, cy-52, 36, 10), border_radius=4)
        # Tigela superior
        pygame.draw.ellipse(screen, (110, 130, 160), (cx-50, cy-55, 100, 30))
        pygame.draw.ellipse(screen, (90,  110, 145), (cx-50, cy-55, 100, 30), 2)
        pygame.draw.ellipse(screen, (70, 150, 200),  (cx-42, cy-50, 84,  18))

        # Jatos de agua
        for i in range(8):
            angle = math.radians(i * 45 + t * 50)
            dist  = 28 + math.sin(t * 2 + i) * 6
            drop  = 12 + abs(math.sin(t * 3 + i)) * 20
            wx    = cx + math.cos(angle) * dist
            wy    = cy - 50 - drop
            # Arco da agua
            for step in range(5):
                sx = cx + math.cos(angle) * (dist * step / 5)
                sy = cy - 50 - drop * math.sin(step / 5 * math.pi)
                alpha = int(200 - step * 30)
                pygame.draw.circle(screen, (100, 190, 230), (int(sx), int(sy)), max(1, 3-step//2))

        # Jato central
        jet_h = 35 + math.sin(t * 4) * 10
        for step in range(int(jet_h)):
            c_val = int(150 + step * 2)
            pygame.draw.circle(screen, (80, min(255, c_val), 220),
                               (cx, int(cy - 50 - step)), max(1, 4 - step // 12))

        # Label
        lbl = self._font_s.render(self.loc.get("fountain"), True, (200, 230, 255))
        screen.blit(lbl, (cx - lbl.get_width()//2, cy + 52))

    def _draw_npc(self, screen, x, y):
        """NPC de missoes — personagem com roupa roxa e estrela no chapeu."""
        t = self._anim
        skin = (255, 200, 140)
        hair = (60, 30, 120)
        body = (100, 60, 180)
        dark_body = (70, 35, 130)

        # Sombra
        pygame.draw.ellipse(screen, (0, 0, 0), (x-20, y+28, 40, 10))

        # Pernas
        pygame.draw.rect(screen, dark_body, (x-12, y+10, 10, 20), border_radius=4)
        pygame.draw.rect(screen, dark_body, (x+2,  y+10, 10, 20), border_radius=4)
        # Sapatos
        pygame.draw.rect(screen, (30, 20, 60), (x-14, y+28, 13, 7), border_radius=3)
        pygame.draw.rect(screen, (30, 20, 60), (x+1,  y+28, 13, 7), border_radius=3)

        # Corpo
        pygame.draw.rect(screen, body, (x-16, y-14, 32, 26), border_radius=6)
        pygame.draw.rect(screen, dark_body, (x-16, y-14, 32, 5), border_radius=6)

        # Bracos
        pygame.draw.rect(screen, body, (x-24, y-12, 9, 20), border_radius=4)
        pygame.draw.rect(screen, body, (x+15, y-12, 9, 20), border_radius=4)

        # Cabeca
        pygame.draw.circle(screen, skin, (x, y-26), 16)

        # Cabelo / chapeu
        pygame.draw.rect(screen, hair, (x-18, y-42, 36, 12), border_radius=6)
        pygame.draw.rect(screen, hair, (x-18, y-42, 8,  20), border_radius=4)
        # Aba do chapeu
        pygame.draw.rect(screen, hair, (x-22, y-32, 44, 6), border_radius=3)

        # Olhos
        pygame.draw.circle(screen, (40, 30, 50), (x-5, y-28), 3)
        pygame.draw.circle(screen, (40, 30, 50), (x+5, y-28), 3)
        pygame.draw.circle(screen, WHITE, (x-4, y-29), 1)
        pygame.draw.circle(screen, WHITE, (x+6, y-29), 1)
        # Sorriso
        pygame.draw.arc(screen, (180, 80, 80),
                        pygame.Rect(x-5, y-22, 10, 7), math.pi, 2*math.pi, 2)

        # Estrela no chapeu (animada)
        star_pulse = int(200 + math.sin(t * 3) * 55)
        pygame.draw.circle(screen, (star_pulse, star_pulse, 0), (x+8, y-44), 5)
        pygame.draw.circle(screen, (255, 255, 180), (x+8, y-44), 2)

        # Bolha de notificacao se houver missao completa
        if self.missions_ov._has_notification():
            bub_x, bub_y = x + 14, y - 58
            pygame.draw.circle(screen, (255, 220, 30), (bub_x, bub_y), 12)
            pygame.draw.circle(screen, (200, 160, 0),  (bub_x, bub_y), 12, 2)
            ns = self._font_s.render("!", True, (80, 50, 0))
            screen.blit(ns, (bub_x - ns.get_width()//2, bub_y - ns.get_height()//2))

    def _draw_player(self, screen, x, y):
        offset = [0, 8, 0, -8][self._walk_frame] if self._moving else 0
        skin = (255, 210, 170); body = (60, 100, 180)
        legs = (40, 40, 80);    hair = (60, 40, 20)
        shoe = (25, 25, 45)
        # Sombra
        pygame.draw.ellipse(screen, (0, 0, 0), (x-22, y+30, 44, 12))
        # Pernas
        pygame.draw.rect(screen, legs, (x-16, y+12, 13, 20+offset), border_radius=4)
        pygame.draw.rect(screen, legs, (x+3,  y+12, 13, 20-offset), border_radius=4)
        # Sapatos
        pygame.draw.rect(screen, shoe, (x-18, y+30+offset, 15, 8), border_radius=3)
        pygame.draw.rect(screen, shoe, (x+1,  y+30-offset, 15, 8), border_radius=3)
        # Corpo
        pygame.draw.rect(screen, body, (x-18, y-16, 36, 30), border_radius=6)
        pygame.draw.rect(screen, tuple(max(0,c-20) for c in body),
                         (x-18, y-16, 36, 5), border_radius=6)
        # Bolso
        pygame.draw.rect(screen, tuple(max(0,c-15) for c in body),
                         (x+4, y-5, 10, 8), border_radius=2)
        # Bracos
        pygame.draw.rect(screen, body, (x-26, y-14, 10, 22), border_radius=4)
        pygame.draw.rect(screen, body, (x+16, y-14, 10, 22), border_radius=4)
        # Cabeca
        pygame.draw.circle(screen, skin, (x, y-28), 18)
        # Cabelo
        pygame.draw.rect(screen, hair, (x-18, y-46, 36, 14), border_radius=6)
        pygame.draw.rect(screen, hair, (x-18, y-46, 10, 22), border_radius=4)
        # Olhos
        pygame.draw.circle(screen, (40, 40, 40), (x-6, y-28), 3)
        pygame.draw.circle(screen, (40, 40, 40), (x+6, y-28), 3)
        pygame.draw.circle(screen, WHITE,         (x-5, y-29), 1)
        pygame.draw.circle(screen, WHITE,         (x+7, y-29), 1)
        # Boca
        pygame.draw.arc(screen, (180, 100, 100),
                        pygame.Rect(x-5, y-22, 10, 6), 3.14, 6.28, 2)
