import pygame, math, random
from game.scenes.base_scene import BaseScene
from game.constants import *
from game.ui.followers_overlay import get_title

SPEED_CLOUD = 28

# Definicao base dos mundos (scene sera ajustado dinamicamente)
WORLDS_DEF = [
    {
        "key":      "home",
        "scene":    "game_world",
        "name_key": "world_home",
        "desc_key": "world_home_desc",
        "color":    (50, 110, 60),
        "roof":     (35, 80, 45),
        "icon_c":   (80, 160, 80),
    },
    {
        "key":      "city2",
        "scene":    "city2",
        "name_key": "world_city2",
        "desc_key": "world_city2_desc",
        "color":    (60, 30, 120),
        "roof":     (40, 15, 90),
        "icon_c":   (160, 80, 255),
    },
    {
        "key":      "arena",
        "scene":    "arena",
        "name_key": "world_arena",
        "desc_key": "world_arena_desc",
        "color":    (120, 40, 20),
        "roof":     (80, 20, 8),
        "icon_c":   (255, 120, 40),
    },
]


class TravelScene(BaseScene):
    def __init__(self, manager):
        super().__init__(manager)
        self._font_big  = None
        self._font_med  = None
        self._font_s    = None
        self._font_xs   = None
        self._anim      = 0.0

        # Monta lista de mundos: mundo atual tem scene=None, os outros tem scene real
        current = self.player.current_world
        self._worlds = []
        for w in WORLDS_DEF:
            entry = dict(w)
            if entry["key"] == current:
                entry["scene"] = None   # mundo atual — nao viaja
            self._worlds.append(entry)

        # Seleciona automaticamente o primeiro mundo diferente do atual
        self._sel = next(
            (i for i, w in enumerate(self._worlds) if w["scene"] is not None), 0
        )

        # Nuvens: (x, y, largura, velocidade, alpha)
        random.seed(77)
        self._clouds = [
            {
                "x":     random.randint(0, SCREEN_WIDTH),
                "y":     random.randint(40, 320),
                "w":     random.randint(120, 260),
                "speed": random.uniform(14, 40),
                "alpha": random.randint(140, 220),
            }
            for _ in range(12)
        ]

    def _ensure_fonts(self):
        if self._font_big is None:
            self._font_big = pygame.font.SysFont("consolas", 30, bold=True)
            self._font_med = pygame.font.SysFont("consolas", 20, bold=True)
            self._font_s   = pygame.font.SysFont("consolas", 15)
            self._font_xs  = pygame.font.SysFont("consolas", 13)

    # ------------------------------------------------------------------
    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                # Volta para o mundo atual do jogador
                current = self.player.current_world
                if current == "home":
                    self.switch_to("game_world")
                else:
                    self.switch_to(current)
            elif event.key in (pygame.K_LEFT, pygame.K_a):
                self._sel = max(0, self._sel - 1)
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                self._sel = min(len(self._worlds) - 1, self._sel + 1)
            elif event.key in (pygame.K_e, pygame.K_RETURN):
                world = self._worlds[self._sel]
                if world["scene"] is not None:
                    self.player.save()
                    self.switch_to(world["scene"])

    def update(self, dt):
        self._anim += dt
        for c in self._clouds:
            c["x"] += c["speed"] * dt
            if c["x"] > SCREEN_WIDTH + c["w"] // 2:
                c["x"] = -c["w"] // 2
                c["y"] = random.randint(40, 320)

    # ------------------------------------------------------------------
    def draw(self, screen):
        self._ensure_fonts()
        t = self._anim

        # === CEU GRADIENTE (dia → entardecer) ===
        for i in range(SCREEN_HEIGHT):
            frac = i / SCREEN_HEIGHT
            r = int(80  + frac * 120)
            g = int(130 + frac * 60)
            b = int(200 - frac * 80)
            pygame.draw.line(screen, (r, g, b), (0, i), (SCREEN_WIDTH, i))

        # === SOL GRANDE NO HORIZONTE ===
        sun_x = SCREEN_WIDTH // 2
        sun_y = 430
        # Glow
        for r in range(90, 0, -10):
            alpha = int((90 - r) / 90 * 60)
            glow = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            pygame.draw.circle(glow, (255, 200, 80, alpha), (r, r), r)
            screen.blit(glow, (sun_x - r, sun_y - r))
        pygame.draw.circle(screen, (255, 220, 100), (sun_x, sun_y), 55)
        pygame.draw.circle(screen, (255, 240, 160), (sun_x, sun_y), 38)

        # Raios
        for i in range(12):
            ang = math.radians(i * 30 + t * 8)
            x1  = sun_x + int(math.cos(ang) * 60)
            y1  = sun_y + int(math.sin(ang) * 60)
            x2  = sun_x + int(math.cos(ang) * 80)
            y2  = sun_y + int(math.sin(ang) * 80)
            pygame.draw.line(screen, (255, 200, 60), (x1, y1), (x2, y2), 2)

        # === OCEANO / MAR ===
        pygame.draw.rect(screen, (40, 100, 170), (0, 420, SCREEN_WIDTH, SCREEN_HEIGHT - 420))
        # Ondas animadas
        for i in range(6):
            wy = 430 + i * 40
            for wx in range(0, SCREEN_WIDTH, 80):
                offset = math.sin(t * 1.5 + wx * 0.03 + i * 0.7) * 6
                pygame.draw.arc(screen, (80, 160, 210),
                                pygame.Rect(wx, wy + offset, 80, 14),
                                0, math.pi, 2)

        # Reflexo do sol no mar
        for i in range(20):
            rx = sun_x + int(math.sin(t * 2 + i) * (i * 8))
            ry = 435 + i * 12
            rw = max(4, 30 - i * 2)
            pygame.draw.rect(screen, (255, 230, 120), (rx - rw // 2, ry, rw, 3),
                             border_radius=2)

        # === NUVENS ===
        for c in self._clouds:
            self._draw_cloud(screen, int(c["x"]), int(c["y"]), c["w"], c["alpha"])

        # === AVIAO VOANDO (fundo) ===
        plane_x = int((t * 60) % (SCREEN_WIDTH + 200)) - 100
        plane_y = 110 + int(math.sin(t * 0.4) * 12)
        self._draw_plane(screen, plane_x, plane_y)

        # === PAINEL DE SELECAO (centro) ===
        self._draw_selection_panel(screen)

        # Dica ESC
        esc = self._font_s.render(self.loc.get("esc_back"), True, (220, 210, 180))
        screen.blit(esc, (16, SCREEN_HEIGHT - 28))

    # ------------------------------------------------------------------ DRAWS

    def _draw_cloud(self, screen, x, y, w, alpha):
        surf = pygame.Surface((w + 40, 80), pygame.SRCALPHA)
        parts = [
            (w // 2, 40, w // 3),
            (w // 2 - w // 5, 46, w // 5),
            (w // 2 + w // 5, 48, w // 5),
            (w // 2 - w // 3, 50, w // 6),
            (w // 2 + w // 3, 52, w // 6),
        ]
        for px, py, pr in parts:
            pygame.draw.circle(surf, (255, 255, 255, alpha), (px + 20, py), pr)
        screen.blit(surf, (x - w // 2, y - 50))

    def _draw_plane(self, screen, x, y):
        # Fuselagem
        pygame.draw.ellipse(screen, (230, 235, 245), (x, y + 4, 90, 20))
        # Nariz
        pygame.draw.polygon(screen, (230, 235, 245),
                            [(x + 88, y + 8), (x + 88, y + 18), (x + 106, y + 13)])
        # Asa principal
        pygame.draw.polygon(screen, (200, 210, 225),
                            [(x + 28, y + 12), (x + 48, y + 12),
                             (x + 55, y + 34), (x + 20, y + 34)])
        # Asa traseira
        pygame.draw.polygon(screen, (200, 210, 225),
                            [(x + 6, y + 6), (x + 16, y + 6), (x + 16, y - 2)])
        # Janelas
        for wi in range(5):
            pygame.draw.circle(screen, (160, 210, 240), (x + 35 + wi * 10, y + 11), 3)
        # Motores
        pygame.draw.ellipse(screen, (140, 150, 160), (x + 32, y + 30, 18, 8))
        # Rastro de fumaça
        for fi in range(8):
            fx = x - 12 - fi * 14
            fy = y + 13 + int(math.sin(fi * 0.8) * 3)
            fa = max(0, 120 - fi * 16)
            fsurf = pygame.Surface((14, 14), pygame.SRCALPHA)
            pygame.draw.circle(fsurf, (230, 230, 230, fa), (7, 7), 6 + fi // 2)
            screen.blit(fsurf, (fx, fy))

    def _draw_selection_panel(self, screen):
        t = self._anim

        # Fundo semitransparente (ajustado para ate 3 mundos)
        panel_w = min(1200, 280 * len(self._worlds) + 60)
        panel_h = 360
        px = (SCREEN_WIDTH  - panel_w) // 2
        py = (SCREEN_HEIGHT - panel_h) // 2 - 20

        bg = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        bg.fill((10, 8, 30, 200))
        screen.blit(bg, (px, py))

        # Borda RGB animada
        for side in range(4):
            hue = (int(t * 55) + side * 90) % 360
            c   = self._rgb(hue)
            if side == 0: pygame.draw.line(screen, c, (px, py),            (px+panel_w, py),            2)
            elif side==1: pygame.draw.line(screen, c, (px+panel_w, py),    (px+panel_w, py+panel_h),    2)
            elif side==2: pygame.draw.line(screen, c, (px+panel_w, py+panel_h), (px, py+panel_h),       2)
            else:         pygame.draw.line(screen, c, (px, py+panel_h),    (px, py),                    2)

        # Titulo
        title = self._font_big.render(self.loc.get("travel_title"), True, WHITE)
        screen.blit(title, (px + panel_w//2 - title.get_width()//2, py + 14))
        pygame.draw.line(screen, (60, 55, 90),
                         (px + 20, py + 54), (px + panel_w - 20, py + 54), 1)

        # Cartoes dos mundos
        card_w = (panel_w - 60) // len(self._worlds)
        card_h = 250
        card_y = py + 64

        for i, world in enumerate(self._worlds):
            cx2 = px + 20 + i * (card_w + 20)
            self._draw_world_card(screen, cx2, card_y, card_w, card_h, world, i)

        # Dica de controles
        hint = self._font_xs.render(self.loc.get("travel_hint"), True, (80, 75, 110))
        screen.blit(hint, (px + panel_w//2 - hint.get_width()//2, py + panel_h - 20))

    def _draw_world_card(self, screen, x, y, w, h, world, idx):
        t        = self._anim
        selected = (idx == self._sel)
        is_current = (world["scene"] is None)
        color    = world["color"]
        roof_c   = world["roof"]
        icon_c   = world["icon_c"]

        # Fundo do cartao
        if selected:
            pulse = int(abs(math.sin(t * 2.5)) * 15)
            bg_c  = tuple(min(255, c + 20 + pulse) for c in color)
        else:
            bg_c = tuple(max(0, c - 10) for c in color)
        pygame.draw.rect(screen, bg_c, (x, y, w, h), border_radius=10)

        # Borda (selecionado = neon, atual = dourado, outro = suave)
        if selected:
            border_c = self._rgb(int(t * 60) % 360)
        elif is_current:
            border_c = (200, 170, 50)
        else:
            border_c = tuple(min(255, c + 40) for c in color)
        pygame.draw.rect(screen, border_c, (x, y, w, h), 2, border_radius=10)

        # Badge "AQUI" ou seta
        if is_current:
            badge_c   = (200, 170, 50)
            badge_txt = self.loc.get("travel_badge_here")
        else:
            badge_c   = (80, 200, 100)
            badge_txt = self.loc.get("travel_badge_go")
        pygame.draw.rect(screen, badge_c, (x + w - 70, y + 10, 62, 20), border_radius=4)
        bs = self._font_xs.render(badge_txt, True, (10, 8, 20))
        screen.blit(bs, (x + w - 70 + 31 - bs.get_width()//2, y + 14))

        # Mini ilustracao do mundo (predios + sol/lua)
        ilu_y = y + 38
        ilu_h = 110
        ilu_rect = pygame.Rect(x + 10, ilu_y, w - 20, ilu_h)

        # Fundo da ilustracao
        if is_current:
            # Ceu de dia
            for i in range(ilu_h):
                frac = i / ilu_h
                r = int(100 + frac * 60)
                g = int(160 + frac * 40)
                b = int(220 - frac * 40)
                pygame.draw.line(screen, (r, g, b),
                                 (x + 10, ilu_y + i), (x + w - 10, ilu_y + i))
            # Sol
            pygame.draw.circle(screen, (255, 220, 80),
                               (x + w - 28, ilu_y + 22), 14)
            # Nuvens mini
            for cx3, cy3, cr in [(x+25,ilu_y+20,12),(x+55,ilu_y+15,16),(x+80,ilu_y+22,10)]:
                pygame.draw.circle(screen, (240, 245, 255), (cx3, cy3), cr)
            # Grama
            pygame.draw.rect(screen, (35, 100, 40),
                             (x + 10, ilu_y + ilu_h - 22, w - 20, 22))
        else:
            # Ceu noturno roxo
            pygame.draw.rect(screen, (8, 5, 30), ilu_rect)
            # Estrelas mini
            random.seed(42)
            for _ in range(20):
                sx = x + 10 + random.randint(0, w - 20)
                sy = ilu_y + random.randint(0, ilu_h - 30)
                sc = int(100 + abs(math.sin(t * 2 + sx * 0.1)) * 155)
                pygame.draw.circle(screen, (sc, sc, sc), (sx, sy), 1)
            # Lua
            pygame.draw.circle(screen, (220, 215, 180),
                               (x + w - 26, ilu_y + 20), 12)
            pygame.draw.circle(screen, (8, 5, 30),
                               (x + w - 21, ilu_y + 16), 9)
            # Chao roxo
            pygame.draw.rect(screen, (18, 12, 38),
                             (x + 10, ilu_y + ilu_h - 22, w - 20, 22))

        # Predios mini na ilustracao
        building_defs = [
            (x + 18,  ilu_y + ilu_h - 22 - 45, 22, 45),
            (x + 44,  ilu_y + ilu_h - 22 - 60, 18, 60),
            (x + 66,  ilu_y + ilu_h - 22 - 38, 20, 38),
            (x + 90,  ilu_y + ilu_h - 22 - 52, 16, 52),
            (x + 110, ilu_y + ilu_h - 22 - 30, 18, 30),
        ]
        for bx, by, bw, bh in building_defs:
            if bx + bw > x + w - 10:
                continue
            bc = tuple(min(255, c + 20) for c in color)
            pygame.draw.rect(screen, bc, (bx, by, bw, bh))
            # Janelinha
            if bh > 20:
                wc = (255, 220, 80) if is_current else icon_c
                pygame.draw.rect(screen, wc, (bx + 4, by + 6, 6, 6))
                if bw > 14:
                    pygame.draw.rect(screen, wc, (bx + bw - 10, by + 6, 6, 6))

        # Borda da ilustracao
        pygame.draw.rect(screen, border_c, ilu_rect, 1, border_radius=3)

        # Nome do mundo
        name_txt = self.loc.get(world["name_key"])
        ns = self._font_med.render(name_txt, True,
                                   self._rgb(int(t*55)%360) if selected else WHITE)
        screen.blit(ns, (x + w//2 - ns.get_width()//2, y + ilu_h + 50))

        # Descricao
        desc_txt = self.loc.get(world["desc_key"])
        words, line, desc_y = desc_txt.split(), "", y + ilu_h + 76
        max_chars = (w - 20) // 7
        for word in words:
            test = line + (" " if line else "") + word
            if len(test) > max_chars:
                ds = self._font_xs.render(line, True, (180, 170, 200))
                screen.blit(ds, (x + w//2 - ds.get_width()//2, desc_y))
                desc_y += 16; line = word
            else:
                line = test
        if line:
            ds = self._font_xs.render(line, True, (180, 170, 200))
            screen.blit(ds, (x + w//2 - ds.get_width()//2, desc_y))

        # Botao confirmar (só no selecionado e não-atual)
        if selected and not is_current:
            btn_c = self._rgb(int(t * 60) % 360)
            pygame.draw.rect(screen, btn_c,
                             (x + w//2 - 55, y + h - 36, 110, 26), border_radius=6)
            btn_s = self._font_s.render(self.loc.get("travel_confirm"), True, (10, 8, 20))
            screen.blit(btn_s, (x + w//2 - btn_s.get_width()//2, y + h - 30))
        elif is_current:
            here_s = self._font_xs.render(self.loc.get("travel_you_are_here"),
                                          True, (200, 170, 50))
            screen.blit(here_s, (x + w//2 - here_s.get_width()//2, y + h - 26))

    def _rgb(self, hue):
        hue = hue % 360
        if hue < 120:   r = int(255*(120-hue)/120); g = int(255*hue/120);     b = 0
        elif hue < 240: r = 0;  g = int(255*(240-hue)/120); b = int(255*(hue-120)/120)
        else:           r = int(255*(hue-240)/120); g = 0; b = int(255*(360-hue)/120)
        return (r, g, b)
