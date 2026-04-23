import pygame, math, random
from game.scenes.base_scene import BaseScene
from game.constants import *
from game.ui.hud import HUD
from game.ui.dialog import Dialog
from game.ui.followers_overlay import FollowersOverlay
from game.ui.ranks_overlay import RanksOverlay
from game.ui.inventory_overlay import InventoryOverlay
from game.minigames.arena_shooter import ArenaShooter

SPEED = 180

# Piso da arena onde o jogador caminha
WALKABLE_AR = [
    pygame.Rect(160, 430, 960, 240),
]

# Zona da estacao de competicao do jogador (estacao central)
COMP_ZONE = pygame.Rect(560, 435, 160, 75)

# Posicoes das estacoes dos NPCs competidores
COMPETITOR_POSITIONS = [
    (300, 468), (420, 468), (860, 468), (980, 468),
]

# NPCs externos perto da entrada (figurantes)
OUTSIDE_NPC_POSITIONS = [
    (190, 628), (245, 618), (305, 630), (365, 620),
    (915, 620), (975, 630), (1035, 618), (1090, 628),
]


class ArenaScene(BaseScene):
    def __init__(self, manager):
        super().__init__(manager)
        self.player.current_world = "arena"
        self.hud          = HUD(self.player, self.loc)
        self.dialog       = Dialog()
        self.followers_ov = FollowersOverlay(self.player, self.loc)
        self.ranks_ov     = RanksOverlay(self.player, self.loc)
        self.inventory_ov = InventoryOverlay(self.player, self.loc)

        self._font   = None
        self._font_s = None
        self._font_xs= None
        self._anim   = 0.0
        self._minigame = None

        self.px = 640.0
        self.py = 570.0
        self._walk_frame = 0
        self._walk_timer = 0.0
        self._moving     = False
        self._near_station = False

        # Paleta dos espectadores (deterministica)
        random.seed(99)
        self._spec_colors = [
            (random.randint(80, 255), random.randint(50, 200), random.randint(50, 220))
            for _ in range(900)
        ]

        # Obstaculos solidos: competidores nas estacoes + NPCs externos
        self._obstacles = []
        for cx, cy in COMPETITOR_POSITIONS:
            self._obstacles.append(pygame.Rect(cx - 15, cy - 38, 30, 54))
        for nx, ny in OUTSIDE_NPC_POSITIONS:
            self._obstacles.append(pygame.Rect(nx - 14, ny - 36, 28, 52))

    # ------------------------------------------------------------------
    def _ensure_fonts(self):
        if self._font is None:
            self._font   = pygame.font.SysFont("consolas", 20, bold=True)
            self._font_s = pygame.font.SysFont("consolas", 15)
            self._font_xs= pygame.font.SysFont("consolas", 13)

    # ------------------------------------------------------------------
    def handle_event(self, event):
        self.followers_ov.handle_event(event)
        self.ranks_ov.handle_event(event)
        self.inventory_ov.handle_event(event)

        if self._minigame:
            result = self._minigame.handle_event(event)
            if result == "complete":
                pygame.mouse.set_visible(True)
                gained = 500
                self.player.followers += gained
                self.player.save()
                self.dialog.show(self.loc.get("followers_gained", gained=gained))
                self._minigame = None
            elif result in ("quit", "failed"):
                pygame.mouse.set_visible(True)
                self._minigame = None
            return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.player.save()
                self.switch_to("city2")
            elif event.key in (pygame.K_e, pygame.K_RETURN) and self._near_station:
                self._minigame = ArenaShooter(self.loc)

    # ------------------------------------------------------------------
    def update(self, dt):
        self.followers_ov.update(dt)
        self.ranks_ov.update(dt)
        self.inventory_ov.update(dt)
        self.dialog.update(dt)
        self._anim += dt

        if self._minigame:
            self._minigame.update(dt)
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

        new_x = max(160, min(1120, self.px + dx * SPEED * dt))
        new_y = max(432, min(650, self.py + dy * SPEED * dt))

        pr_x = pygame.Rect(new_x - 12, self.py - 12, 24, 24)
        pr_y = pygame.Rect(self.px - 12, new_y - 12, 24, 24)

        if any(w.colliderect(pr_x) for w in WALKABLE_AR) and not any(obs.colliderect(pr_x) for obs in self._obstacles):
            self.px = new_x
        if any(w.colliderect(pr_y) for w in WALKABLE_AR) and not any(obs.colliderect(pr_y) for obs in self._obstacles):
            self.py = new_y

        pr = pygame.Rect(self.px - 16, self.py - 16, 32, 32)
        self._near_station = COMP_ZONE.inflate(40, 40).colliderect(pr)

    # ------------------------------------------------------------------
    def draw(self, screen):
        self._ensure_fonts()
        t = self._anim

        # === TETO ESCURO DA ARENA ===
        screen.fill((6, 4, 12))
        for i in range(100):
            frac = i / 100
            c = int(6 + frac * 10)
            pygame.draw.line(screen, (c, c - 1, c + 3), (0, i), (SCREEN_WIDTH, i))

        # === TRELICAS DO TETO ===
        self._draw_trusses(screen, t)

        # === ARQUIBANCADAS TRASEIRAS ===
        self._draw_back_stands(screen, t)

        # === TELOES LED GIGANTES (sobre as arquibancadas) ===
        self._draw_led_screens(screen, t)

        # === ARQUIBANCADAS LATERAIS ===
        self._draw_side_stands(screen, t, "left")
        self._draw_side_stands(screen, t, "right")

        # === BORDA SUPERIOR DO PISO (separador) ===
        pygame.draw.rect(screen, (50, 40, 70), (0, 424, SCREEN_WIDTH, 12))
        pygame.draw.rect(screen, (80, 60, 120), (0, 424, SCREEN_WIDTH, 3))

        # === PISO DA ARENA ===
        self._draw_arena_floor(screen, t)

        # === ESTACOES DE GAMING ===
        self._draw_all_stations(screen, t)

        # === NPCs COMPETIDORES (nas estacoes) ===
        for i, (cx, cy) in enumerate(COMPETITOR_POSITIONS):
            self._draw_competitor_npc(screen, cx, cy, i, t)

        # === NPCs EXTERNOS (figurantes perto da entrada) ===
        for i, (nx, ny) in enumerate(OUTSIDE_NPC_POSITIONS):
            self._draw_crowd_npc(screen, nx, ny, i, t)

        # === JOGADOR ===
        if not self._minigame:
            self._draw_player(screen, int(self.px), int(self.py))

        # === DESTAQUE E DICA DA ESTACAO ===
        if self._near_station and not self._minigame:
            pygame.draw.rect(screen, YELLOW, COMP_ZONE, 3, border_radius=6)
            hint = self._font.render(self.loc.get("arena_compete"), True, WHITE)
            hx   = SCREEN_WIDTH // 2 - hint.get_width() // 2
            bg   = pygame.Surface((hint.get_width() + 16, hint.get_height() + 8), pygame.SRCALPHA)
            bg.fill((0, 0, 0, 180))
            screen.blit(bg, (hx - 8, SCREEN_HEIGHT // 2 + 80))
            screen.blit(hint, (hx, SCREEN_HEIGHT // 2 + 84))

        # === MINIGAME ===
        if self._minigame:
            self._minigame.draw(screen)

        # === HUD / UI ===
        title = self._font.render(self.loc.get("arena_title"), True, self._rgb(int(t * 40) % 360))
        screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 6))
        back = self._font_s.render(self.loc.get("esc_back"), True, (80, 70, 110))
        screen.blit(back, (10, SCREEN_HEIGHT - 28))
        j_hint = self._font_s.render(self.loc.get("j_canal"), True, (80, 70, 110))
        screen.blit(j_hint, (SCREEN_WIDTH - j_hint.get_width() - 10, SCREEN_HEIGHT - 28))
        g_hint = self._font_s.render(self.loc.get("g_ranks"), True, (80, 70, 110))
        screen.blit(g_hint, (SCREEN_WIDTH - g_hint.get_width() - 10, SCREEN_HEIGHT - 48))

        self.followers_ov.draw(screen)
        self.ranks_ov.draw(screen)
        self.inventory_ov.draw(screen)
        self.hud.draw(screen)
        self.dialog.draw(screen)

    # ── DRAW HELPERS ──────────────────────────────────────────────────────────

    def _draw_trusses(self, screen, t):
        """Trelicas metalicas no teto com spots de luz coloridos."""
        # Barra de teto
        pygame.draw.rect(screen, (30, 28, 42), (0, 24, SCREEN_WIDTH, 14))
        pygame.draw.rect(screen, (45, 42, 60), (0, 36, SCREEN_WIDTH, 3))

        # Trilhos verticais + spots
        for i, tx in enumerate(range(80, SCREEN_WIDTH, 100)):
            pygame.draw.rect(screen, (32, 30, 46), (tx - 3, 24, 6, 70), border_radius=2)
            hue   = (tx // 3 + int(t * 35)) % 360
            c     = self._rgb(hue)
            bright= 0.4 + abs(math.sin(t * 1.8 + tx * 0.025)) * 0.6
            cc    = tuple(int(v * bright) for v in c)
            # Cone de luz
            cone = pygame.Surface((100, 360), pygame.SRCALPHA)
            for r in range(50, 0, -6):
                alpha = int((50 - r) / 50 * 55)
                pygame.draw.ellipse(cone, (*cc, alpha), (50 - r, 0, r * 2, 360))
            screen.blit(cone, (tx - 50, 38))
            pygame.draw.circle(screen, cc, (tx, 44), 7)

        # Barra diagonal de suporte (efeito de profundidade)
        for dx2 in range(160, 1120, 200):
            pygame.draw.line(screen, (28, 26, 40),
                             (dx2, 24), (dx2 + 60, 80), 2)

    def _draw_led_screens(self, screen, t):
        """3 teloes LED gigantes estilo Fortnite WC."""
        screens_def = [
            (108,  54, 270, 170),   # esquerdo
            (505,  30, 270, 195),   # central (maior)
            (902,  54, 270, 170),   # direito
        ]
        for idx, (sx, sy, sw, sh) in enumerate(screens_def):
            # Suporte metalico
            for sx2 in [sx + sw // 4, sx + 3 * sw // 4]:
                pygame.draw.rect(screen, (28, 26, 40), (sx2 - 3, sy - 20, 6, 24))
            # Moldura
            pygame.draw.rect(screen, (18, 16, 28), (sx - 10, sy - 8, sw + 20, sh + 16), border_radius=8)
            # Tela base
            pygame.draw.rect(screen, (8, 6, 18), (sx, sy, sw, sh))

            # Conteudo: ceu de fundo animado
            for row in range(sh // 12 + 1):
                frac = row / (sh // 12)
                hue_row = (int(t * 15) + row * 18 + idx * 120) % 360
                cr = self._rgb(hue_row)
                c_row = tuple(v // 8 for v in cr)
                pygame.draw.rect(screen, c_row, (sx, sy + row * 12, sw, 12))

            # "Jogadores" no telao (formas animadas)
            for j in range(8):
                px2 = sx + int((math.sin(t * 0.9 + j * 0.7) * 0.45 + 0.5) * (sw - 18)) + 9
                py2 = sy + int((abs(math.sin(t * 0.6 + j * 1.1))) * (sh - 30)) + 15
                hue2 = (j * 45 + int(t * 55)) % 360
                c2   = self._rgb(hue2)
                # Mini personagem
                pygame.draw.circle(screen, c2, (px2, py2), 5)
                pygame.draw.rect(screen, tuple(v // 2 for v in c2),
                                 (px2 - 3, py2 + 5, 6, 9), border_radius=1)

            # Telao central: placar e barra de tempo
            if idx == 1:
                pygame.draw.rect(screen, (0, 0, 0), (sx, sy, sw, 22))
                tit = self._font_xs.render("CAMPEONATO MUNDIAL DE GAMES", True, (255, 210, 40))
                screen.blit(tit, (sx + sw // 2 - tit.get_width() // 2, sy + 4))
                # Timer bar
                prog = (math.sin(t * 0.25) * 0.5 + 0.5)
                pygame.draw.rect(screen, (25, 22, 38), (sx + 6, sy + 24, sw - 12, 7), border_radius=3)
                bar_c = (255, int(120 + prog * 100), 30)
                pygame.draw.rect(screen, bar_c,
                                 (sx + 6, sy + 24, int((sw - 12) * prog), 7), border_radius=3)
                # Placar
                sc_txt = self._font_xs.render("1º  PLAYER_1  —  9820 pts", True, (180, 255, 180))
                screen.blit(sc_txt, (sx + 6, sy + 36))
                sc2_txt = self._font_xs.render("2º  PLAYER_2  —  8750 pts", True, (200, 200, 200))
                screen.blit(sc2_txt, (sx + 6, sy + 52))
                sc3_txt = self._font_xs.render("3º  PLAYER_3  —  7430 pts", True, (180, 140, 80))
                screen.blit(sc3_txt, (sx + 6, sy + 68))

            # Reflexo no topo da tela
            ref = pygame.Surface((sw, 6), pygame.SRCALPHA)
            ref.fill((255, 255, 255, 35))
            screen.blit(ref, (sx, sy))

            # Moldura animada neon
            hue_b = (int(t * 55) + idx * 120) % 360
            cb    = self._rgb(hue_b)
            pygame.draw.rect(screen, cb, (sx - 10, sy - 8, sw + 20, sh + 16), 3, border_radius=8)

    def _draw_back_stands(self, screen, t):
        """Arquibancadas traseiras lotadas de espectadores."""
        x1, x2   = 0, SCREEN_WIDTH
        y1, y2   = 90, 425
        rows      = 10
        row_h     = (y2 - y1) // rows

        for row in range(rows):
            ry  = y1 + row * row_h
            c   = (20, 16, 32) if row % 2 == 0 else (17, 13, 28)
            pygame.draw.rect(screen, c, (x1, ry, x2, row_h))
            pygame.draw.line(screen, (32, 27, 50), (x1, ry), (x2, ry), 1)

            # Espectadores na fileira
            base_idx    = row * 48
            n_specs     = 52 + row * 3
            spacing     = SCREEN_WIDTH / n_specs
            for col in range(n_specs):
                sx2   = int(col * spacing + spacing / 2)
                sy2   = ry + row_h // 2 - 3
                cidx  = (base_idx + col) % len(self._spec_colors)
                sc    = self._spec_colors[cidx]
                wave  = int(math.sin(t * 2.8 + col * 0.28 + row * 0.55) * 2)
                sz    = max(2, 4 - row // 4)  # menores nas fileiras mais altas
                pygame.draw.circle(screen, sc, (sx2, sy2 - 3 + wave), sz)
                pygame.draw.rect(screen, tuple(max(0, v - 35) for v in sc),
                                 (sx2 - sz + 1, sy2 + wave, sz * 2 - 1, sz + 4), border_radius=1)

    def _draw_side_stands(self, screen, t, side):
        """Arquibancadas laterais (esquerda ou direita)."""
        if side == "left":
            x1, x2 = 0, 165
        else:
            x1, x2 = 1115, SCREEN_WIDTH
        y1, y2 = 60, 425
        w       = x2 - x1
        rows    = 12
        row_h   = (y2 - y1) // rows
        offset_base = 200 if side == "right" else 500

        for row in range(rows):
            ry  = y1 + row * row_h
            c   = (22, 18, 35) if row % 2 == 0 else (18, 14, 30)
            pygame.draw.rect(screen, c, (x1, ry, w, row_h))
            pygame.draw.line(screen, (35, 28, 52), (x1, ry + row_h), (x2, ry + row_h), 1)
            n_specs = max(2, w // 18)
            spacing = w / n_specs
            for col in range(n_specs):
                sx2  = int(x1 + col * spacing + spacing / 2)
                sy2  = ry + row_h // 2
                cidx = (offset_base + row * 12 + col) % len(self._spec_colors)
                sc   = self._spec_colors[cidx]
                wave = int(math.sin(t * 2.5 + col * 0.6 + row * 0.9 +
                                    (0.4 if side == "right" else 0)) * 2)
                pygame.draw.circle(screen, sc, (sx2, sy2 - 3 + wave), 3)
                pygame.draw.rect(screen, tuple(max(0, v - 40) for v in sc),
                                 (sx2 - 2, sy2 + wave, 5, 5), border_radius=1)

    def _draw_arena_floor(self, screen, t):
        """Piso da arena — grama verde eletronica estilo eSports."""
        # Base
        pygame.draw.rect(screen, (12, 38, 18), (160, 430, 960, 240))

        # Hexagonos no piso
        for row in range(9):
            for col in range(18):
                fx = 160 + col * 54 + (27 if row % 2 else 0)
                fy = 430 + row * 28
                c  = (14, 42, 20) if (row + col) % 2 == 0 else (16, 46, 22)
                pygame.draw.rect(screen, c, (fx, fy, 52, 26), border_radius=4)

        # Linhas de campo
        cx = SCREEN_WIDTH // 2
        pygame.draw.line(screen, (25, 160, 55), (cx, 430), (cx, 670), 2)
        pygame.draw.circle(screen, (25, 160, 55), (cx, 545), 90, 2)
        pygame.draw.rect(screen, (25, 160, 55), (160, 430, 960, 240), 3)

        # Glow da zona de competicao
        gz = pygame.Surface((200, 90), pygame.SRCALPHA)
        bright = int(abs(math.sin(t * 1.6)) * 35)
        pygame.draw.rect(gz, (0, 210, 80, 22 + bright), (0, 0, 200, 90), border_radius=8)
        screen.blit(gz, (540, 432))

        lbl = self._font_xs.render("ZONA DE COMPETICAO", True, (35, 200, 70))
        screen.blit(lbl, (cx - lbl.get_width() // 2, 436))

        # Entrada (baixo)
        pygame.draw.rect(screen, (16, 55, 24), (490, 655, 300, 55))
        pygame.draw.rect(screen, (30, 110, 50), (490, 655, 300, 55), 2)
        e_lbl = self._font_xs.render("ENTRADA / SAIDA", True, (50, 190, 70))
        screen.blit(e_lbl, (cx - e_lbl.get_width() // 2, 676))

    def _draw_all_stations(self, screen, t):
        """5 estacoes de gaming no piso (2 NPCs esq, jogador centro, 2 NPCs dir)."""
        station_defs = [
            (300, 468, (80,  45, 140), False),
            (420, 468, (40,  90, 160), False),
            (640, 468, (30, 150,  70), True),   # estacao do jogador
            (860, 468, (150, 70,  35), False),
            (980, 468, (130, 40, 130), False),
        ]
        for sx, sy, color, is_player in station_defs:
            self._draw_station(screen, sx, sy, color, is_player, t)

    def _draw_station(self, screen, x, y, color, is_player, t):
        """Mesa de gaming + monitor + teclado + PC tower."""
        # Pes da mesa
        for px2 in [-30, 30]:
            pygame.draw.rect(screen, (18, 16, 28), (x + px2 - 3, y + 26, 6, 16), border_radius=2)
        # Mesa
        pygame.draw.rect(screen, (28, 24, 38), (x - 38, y + 8, 76, 20), border_radius=4)
        pygame.draw.rect(screen, tuple(min(255, c + 18) for c in color),
                         (x - 38, y + 8, 76, 4), border_radius=4)
        # Monitor
        pygame.draw.rect(screen, (16, 14, 26), (x - 26, y - 24, 52, 36), border_radius=4)
        hue_s = (int(t * 65) + x) % 360
        cs    = self._rgb(hue_s)
        pygame.draw.rect(screen, tuple(v // 5 for v in cs), (x - 24, y - 22, 48, 32), border_radius=3)
        # Conteudo animado na tela
        for j in range(4):
            px3 = x - 18 + j * 11 + int(math.sin(t * 2.2 + j) * 3)
            py3 = y - 10 + int(math.cos(t * 1.7 + j) * 5)
            pygame.draw.circle(screen, cs, (px3, py3), 3)
        # Suporte do monitor
        pygame.draw.rect(screen, (22, 20, 34), (x - 4, y + 12, 8, 10), border_radius=2)
        # Teclado
        pygame.draw.rect(screen, (32, 30, 46), (x - 20, y + 12, 40, 10), border_radius=2)
        for ki in range(4):
            pygame.draw.rect(screen, (44, 42, 58), (x - 16 + ki * 9, y + 14, 7, 6), border_radius=1)
        # Mouse
        pygame.draw.ellipse(screen, (32, 30, 46), (x + 24, y + 12, 10, 14))
        # PC Tower
        pygame.draw.rect(screen, (20, 18, 30), (x + 36, y - 12, 14, 32), border_radius=3)
        pc_led = self._rgb((int(t * 90) + x * 2) % 360)
        pygame.draw.circle(screen, pc_led, (x + 43, y - 6), 3)

        # Destaque no slot do jogador
        if is_player:
            pulse = int(abs(math.sin(t * 3)) * 8)
            hue_p = int(t * 55) % 360
            cp    = self._rgb(hue_p)
            pygame.draw.rect(screen, cp,
                             (x - 42 - pulse // 2, y - 28 - pulse // 2,
                              84 + pulse, 70 + pulse), 2, border_radius=6)
            lbl = self._font_xs.render("SEU LUGAR", True, cp)
            screen.blit(lbl, (x - lbl.get_width() // 2, y - 40))

    def _draw_competitor_npc(self, screen, x, y, idx, t):
        """NPC competidor profissional sentado na estacao (com headset)."""
        color_sets = [
            ((255, 185, 125), (75,  35, 135), (45, 20,  80)),
            ((240, 205, 155), (35,  95, 175), (18, 55, 115)),
            ((220, 170, 110), (155, 55,  35), (95, 28,  18)),
            ((255, 195, 135), (35, 135,  55), (18, 78,  28)),
        ]
        skin, body, dark = color_sets[idx % 4]
        bob = int(math.sin(t * 3.5 + idx * 1.1) * 2)

        pygame.draw.ellipse(screen, (0, 0, 0), (x - 16, y + 32, 32, 8))
        # Pernas (sentado)
        pygame.draw.rect(screen, dark, (x - 14, y + 10, 12, 15), border_radius=3)
        pygame.draw.rect(screen, dark, (x +  2, y + 10, 12, 15), border_radius=3)
        # Corpo
        pygame.draw.rect(screen, body, (x - 16, y - 16, 32, 28), border_radius=5)
        pygame.draw.rect(screen, tuple(min(255, c + 28) for c in body),
                         (x - 16, y - 16, 32, 6), border_radius=5)
        # Bracos (digitando com animacao)
        pygame.draw.rect(screen, body, (x - 24, y - 12, 10, 20 + bob), border_radius=3)
        pygame.draw.rect(screen, body, (x + 14, y - 12, 10, 20 - bob), border_radius=3)
        pygame.draw.ellipse(screen, skin, (x - 28, y + 6 + bob, 10, 7))
        pygame.draw.ellipse(screen, skin, (x + 18, y + 6 - bob, 10, 7))
        # Cabeca
        pygame.draw.circle(screen, skin, (x, y - 28), 14)
        # Cabelo
        hair_c = [(35, 18, 8), (15, 45, 110), (25, 15, 55), (8, 70, 25)][idx % 4]
        pygame.draw.rect(screen, hair_c, (x - 14, y - 42, 28, 10), border_radius=5)
        # Headset (fones profissionais)
        pygame.draw.arc(screen, (48, 46, 64),
                        pygame.Rect(x - 17, y - 46, 34, 20), 0, math.pi, 3)
        pygame.draw.circle(screen, (58, 55, 76), (x - 17, y - 37), 7)
        pygame.draw.circle(screen, (58, 55, 76), (x + 17, y - 37), 7)
        # Microfone
        pygame.draw.line(screen, (50, 48, 65), (x + 17, y - 37), (x + 22, y - 28), 2)
        pygame.draw.circle(screen, (30, 28, 45), (x + 22, y - 27), 3)
        # Olhos focados
        pygame.draw.circle(screen, (30, 25, 40), (x - 5, y - 28), 3)
        pygame.draw.circle(screen, (30, 25, 40), (x + 5, y - 28), 3)
        pygame.draw.circle(screen, WHITE, (x - 4, y - 29), 1)
        pygame.draw.circle(screen, WHITE, (x + 6, y - 29), 1)
        # Tag de nome
        tag = self._font_xs.render(f"P{idx+1}", True, (180, 160, 220))
        screen.blit(tag, (x - tag.get_width() // 2, y - 58))

    def _draw_crowd_npc(self, screen, x, y, idx, t):
        """NPC figurante externo (torcedor perto da entrada)."""
        skin_opts = [(255, 210, 170), (200, 155, 110), (140, 100, 70), (90, 60, 40)]
        skin  = skin_opts[idx % 4]
        cidx  = (idx * 43) % len(self._spec_colors)
        body_c = self._spec_colors[cidx]
        wave  = int(math.sin(t * 2.2 + idx * 0.9) * 3)

        pygame.draw.ellipse(screen, (0, 0, 0), (x - 14, y + 28, 28, 7))
        # Pernas
        dark_b = tuple(max(0, v - 50) for v in body_c)
        pygame.draw.rect(screen, dark_b, (x - 10, y +  8, 9, 20), border_radius=3)
        pygame.draw.rect(screen, dark_b, (x +  1, y +  8, 9, 20), border_radius=3)
        # Corpo
        pygame.draw.rect(screen, body_c, (x - 14, y - 14, 28, 24), border_radius=5)
        # Bracos levantados (torcendo!)
        arm_up = max(0, wave + 2)
        pygame.draw.rect(screen, body_c, (x - 22, y - 18 - arm_up, 9, 16 + arm_up), border_radius=3)
        pygame.draw.rect(screen, body_c, (x + 13, y - 18 - arm_up, 9, 16 + arm_up), border_radius=3)
        # Cabeca
        pygame.draw.circle(screen, skin, (x, y - 26), 14)
        hair_opts = [(40, 28, 8), (12, 10, 6), (75, 45, 18), (18, 18, 18)]
        pygame.draw.rect(screen, hair_opts[idx % 4], (x - 14, y - 40, 28, 10), border_radius=5)
        # Boca aberta (gritando)
        pygame.draw.ellipse(screen, (80, 20, 20), (x - 4, y - 19, 8, 7))

    def _draw_player(self, screen, x, y):
        offset = [0, 8, 0, -8][self._walk_frame] if self._moving else 0
        skin = (255, 210, 170); body = (60, 100, 180)
        legs = (40, 40, 80);    hair = (60, 40, 20)
        shoe = (25, 25, 45)
        pygame.draw.ellipse(screen, (0, 0, 0), (x - 22, y + 30, 44, 12))
        pygame.draw.rect(screen, legs, (x - 16, y + 12, 13, 20 + offset), border_radius=4)
        pygame.draw.rect(screen, legs, (x +  3, y + 12, 13, 20 - offset), border_radius=4)
        pygame.draw.rect(screen, shoe, (x - 18, y + 30 + offset, 15, 8), border_radius=3)
        pygame.draw.rect(screen, shoe, (x +  1, y + 30 - offset, 15, 8), border_radius=3)
        pygame.draw.rect(screen, body, (x - 18, y - 16, 36, 30), border_radius=6)
        pygame.draw.rect(screen, tuple(max(0, c - 20) for c in body),
                         (x - 18, y - 16, 36, 5), border_radius=6)
        pygame.draw.rect(screen, body, (x - 26, y - 14, 10, 22), border_radius=4)
        pygame.draw.rect(screen, body, (x + 16, y - 14, 10, 22), border_radius=4)
        pygame.draw.circle(screen, skin, (x, y - 28), 18)
        pygame.draw.rect(screen, hair, (x - 18, y - 46, 36, 14), border_radius=6)
        pygame.draw.rect(screen, hair, (x - 18, y - 46, 10, 22), border_radius=4)
        pygame.draw.circle(screen, (40, 40, 40), (x - 6, y - 28), 3)
        pygame.draw.circle(screen, (40, 40, 40), (x + 6, y - 28), 3)
        pygame.draw.circle(screen, WHITE, (x - 5, y - 29), 1)
        pygame.draw.circle(screen, WHITE, (x + 7, y - 29), 1)
        pygame.draw.arc(screen, (180, 100, 100),
                        pygame.Rect(x - 5, y - 22, 10, 6), 3.14, 6.28, 2)

    def _rgb(self, hue):
        hue = hue % 360
        if hue < 120:   r = int(255*(120-hue)/120); g = int(255*hue/120);     b = 0
        elif hue < 240: r = 0;  g = int(255*(240-hue)/120); b = int(255*(hue-120)/120)
        else:           r = int(255*(hue-240)/120); g = 0; b = int(255*(360-hue)/120)
        return (r, g, b)
