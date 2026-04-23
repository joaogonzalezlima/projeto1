import pygame, math, random
from game.scenes.base_scene import BaseScene
from game.constants import *
from game.ui.hud import HUD
from game.ui.dialog import Dialog
from game.ui.followers_overlay import FollowersOverlay
from game.ui.ranks_overlay import RanksOverlay
from game.ui.inventory_overlay import InventoryOverlay

SPEED = 180

# Zonas onde o jogador pode andar na agencia
WALKABLE_AG = [
    pygame.Rect(64,   460, 220, 130),   # sofa esquerdo
    pygame.Rect(1036, 460, 224, 130),   # sofa direito
    pygame.Rect(280,  460, 760, 130),   # corredor central
    pygame.Rect(380,  350, 500, 120),   # frente da mesa de contrato
]

# Zonas de sentar (dentro dos sofas)
SOFA_LEFT_ZONE  = pygame.Rect(80,  475, 180, 100)
SOFA_RIGHT_ZONE = pygame.Rect(1040, 475, 180, 100)

# Palavras formadas APENAS com as teclas Q W E R T
# Verificadas letra por letra: Q=Q, W=W, E=E, R=R, T=T
WORD_POOL = [
    "TWEET",   # T-W-E-E-T
    "TREE",    # T-R-E-E
    "WERE",    # W-E-R-E
    "EWER",    # E-W-E-R
    "TREW",    # T-R-E-W
    "TWEE",    # T-W-E-E
    "WEET",    # W-E-E-T
    "REET",    # R-E-E-T
    "TEER",    # T-E-E-R
    "RETE",    # R-E-T-E
    "WERT",    # W-E-R-T
    "TREET",   # T-R-E-E-T
    "EWER",    # E-W-E-R
    "TWEET",   # T-W-E-E-T
    "REEW",    # R-E-E-W
    "TRET",    # T-R-E-T
    "EWER",    # E-W-E-R
    "TREE",    # T-R-E-E
    "WERT",    # W-E-R-T
    "TWEE",    # T-W-E-E
]

KEY_MAP = {
    pygame.K_q: "Q", pygame.K_w: "W", pygame.K_e: "E",
    pygame.K_r: "R", pygame.K_t: "T",
}
KEY_COLORS_AG = {
    "Q": (220, 80,  80),
    "W": (80,  200, 80),
    "E": (80,  140, 255),
    "R": (240, 200, 40),
    "T": (200, 80,  240),
}

ROUNDS_TO_SIGN = 5   # vezes que tem que escrever a palavra


class ContractMinigame:
    """Minigame: escrever uma palavra com as teclas QWERT 5 vezes."""

    def __init__(self, loc, contract_color):
        self.loc            = loc
        self.contract_color = contract_color
        self._font_big  = None
        self._font_word = None
        self._font_med  = None
        self._font_s    = None
        self._anim      = 0.0
        self._shake     = 0.0
        self._flash     = 0.0
        self._flash_ok  = True
        self.rounds_done = 0
        self._typed      = []   # letras ja digitadas corretamente
        self._word       = ""
        self._particles  = []
        self._new_word()

    def _new_word(self):
        self._word  = random.choice(WORD_POOL)
        self._typed = []

    def _ensure_fonts(self):
        if self._font_big is None:
            self._font_big  = pygame.font.SysFont("consolas", 52, bold=True)
            self._font_word = pygame.font.SysFont("consolas", 36, bold=True)
            self._font_med  = pygame.font.SysFont("consolas", 22, bold=True)
            self._font_s    = pygame.font.SysFont("consolas", 16)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return "quit"
            if event.key in KEY_MAP:
                letter = KEY_MAP[event.key]
                expected = self._word[len(self._typed)]
                if letter == expected:
                    self._typed.append(letter)
                    self._flash    = 0.2
                    self._flash_ok = True
                    self._spawn_particles(KEY_COLORS_AG[letter])
                    if len(self._typed) == len(self._word):
                        self.rounds_done += 1
                        if self.rounds_done >= ROUNDS_TO_SIGN:
                            return "complete"
                        self._new_word()
                else:
                    self._typed    = []
                    self._flash    = 0.35
                    self._flash_ok = False
                    self._shake    = 0.3
                    self._spawn_particles((200, 50, 50))
        return None

    def _spawn_particles(self, color):
        cx, cy = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 20
        for _ in range(12):
            ang = random.uniform(0, math.pi * 2)
            sp  = random.uniform(100, 280)
            self._particles.append({
                "x": cx, "y": cy,
                "vx": math.cos(ang) * sp,
                "vy": math.sin(ang) * sp - 80,
                "color": color,
                "life": random.uniform(0.3, 0.7),
                "size": random.randint(4, 10),
            })

    def update(self, dt):
        self._anim  += dt
        self._shake  = max(0.0, self._shake - dt)
        self._flash  = max(0.0, self._flash  - dt)
        for p in self._particles:
            p["x"]   += p["vx"] * dt
            p["y"]   += p["vy"] * dt
            p["vy"]  += 280 * dt
            p["life"] -= dt
        self._particles = [p for p in self._particles if p["life"] > 0]

    def draw(self, screen):
        self._ensure_fonts()
        t  = self._anim
        sx = int(random.uniform(-6, 6)) if self._shake > 0 else 0
        sy = int(random.uniform(-4, 4)) if self._shake > 0 else 0

        # Overlay escuro
        ov = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 210))
        screen.blit(ov, (0, 0))

        # Flash de feedback
        if self._flash > 0:
            fc     = (0, 200, 60) if self._flash_ok else (200, 30, 30)
            falpha = int(self._flash / 0.35 * 100)
            fs     = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            fs.fill((*fc, falpha))
            screen.blit(fs, (0, 0))

        # Painel central
        pw, ph = 760, 440
        px = (SCREEN_WIDTH  - pw) // 2 + sx
        py = (SCREEN_HEIGHT - ph) // 2 + sy

        pygame.draw.rect(screen, (10, 8, 20), (px, py, pw, ph), border_radius=14)

        # Borda com a cor do contrato
        for side in range(4):
            c = self._rgb((int(t * 55) + side * 90) % 360)
            if side == 0: pygame.draw.line(screen, c, (px, py),         (px+pw, py),         2)
            elif side==1: pygame.draw.line(screen, c, (px+pw, py),      (px+pw, py+ph),      2)
            elif side==2: pygame.draw.line(screen, c, (px+pw, py+ph),   (px, py+ph),         2)
            else:         pygame.draw.line(screen, c, (px, py+ph),      (px, py),            2)

        # Titulo
        title = self._font_med.render("ASSINAR CONTRATO", True, WHITE)
        screen.blit(title, (px + pw//2 - title.get_width()//2, py + 16))
        pygame.draw.line(screen, (50, 45, 70),
                         (px + 20, py + 48), (px + pw - 20, py + 48), 1)

        # Instrucao
        instr = self._font_s.render(
            f"Digite a palavra {ROUNDS_TO_SIGN}x para assinar!", True, (140, 130, 170))
        screen.blit(instr, (px + pw//2 - instr.get_width()//2, py + 56))

        # Progresso (bolinhas)
        for i in range(ROUNDS_TO_SIGN):
            cx2 = px + pw//2 - (ROUNDS_TO_SIGN * 28)//2 + i * 28 + 14
            cy2 = py + 90
            c   = self.contract_color if i < self.rounds_done else (35, 32, 48)
            pygame.draw.circle(screen, c, (cx2, cy2), 10)
            pygame.draw.circle(screen, tuple(min(255,v+40) for v in c), (cx2, cy2), 10, 2)
            if i < self.rounds_done:
                ck = self._font_s.render("✓", True, WHITE)
                screen.blit(ck, (cx2 - ck.get_width()//2, cy2 - ck.get_height()//2))

        # Palavra alvo (letras separadas)
        letter_w = 64
        total_w  = len(self._word) * letter_w
        lx_start = px + pw//2 - total_w//2
        word_y   = py + 130

        for i, letter in enumerate(self._word):
            lx    = lx_start + i * letter_w
            typed = i < len(self._typed)
            active= i == len(self._typed)
            pulse = int(abs(math.sin(t * 6)) * 4) if active else 0

            # Caixa da letra
            rect = pygame.Rect(lx + 4 - pulse, word_y - pulse, 56 + pulse*2, 64 + pulse*2)
            if typed:
                bg_c     = (20, 60, 20)
                border_c = (60, 200, 80)
            elif active:
                bg_c     = (25, 20, 42)
                border_c = YELLOW
            else:
                bg_c     = (15, 12, 26)
                border_c = (40, 36, 58)

            pygame.draw.rect(screen, bg_c,     rect, border_radius=10)
            pygame.draw.rect(screen, border_c, rect, 3, border_radius=10)

            # Letra
            c    = KEY_COLORS_AG.get(letter, WHITE) if not typed else (60, 200, 80)
            ls   = self._font_big.render(letter, True, c)
            screen.blit(ls, (rect.centerx - ls.get_width()//2,
                              rect.centery - ls.get_height()//2))

            # Check no completado
            if typed:
                ck = self._font_s.render("✓", True, (60, 200, 80))
                screen.blit(ck, (rect.right - 16, rect.top + 4))

        # Teclas disponiveis (referencia)
        ref_y = py + 230
        ref_lbl = self._font_s.render("Teclas:", True, (100, 90, 130))
        screen.blit(ref_lbl, (px + pw//2 - 130, ref_y))
        for i, (k, lbl) in enumerate(KEY_MAP.items()):
            kc = KEY_COLORS_AG[lbl]
            ks = self._font_word.render(lbl, True, kc)
            screen.blit(ks, (px + pw//2 - 80 + i * 44, ref_y - 4))

        # Progresso de letras na palavra atual
        prog_txt = f"{len(self._typed)}/{len(self._word)} letras"
        ps = self._font_s.render(prog_txt, True, (120, 110, 150))
        screen.blit(ps, (px + pw//2 - ps.get_width()//2, py + 290))

        # Barra de letras
        bar_w = 400
        bx2   = px + pw//2 - bar_w//2
        by2   = py + 312
        pygame.draw.rect(screen, (25, 22, 40), (bx2, by2, bar_w, 14), border_radius=6)
        if self._word:
            prog = len(self._typed) / len(self._word)
            pygame.draw.rect(screen, self.contract_color,
                             (bx2, by2, int(bar_w * prog), 14), border_radius=6)
        pygame.draw.rect(screen, (55, 50, 78), (bx2, by2, bar_w, 14), 1, border_radius=6)

        # Progresso de rounds
        rnd_txt = self._font_med.render(
            f"Progresso: {self.rounds_done}/{ROUNDS_TO_SIGN}", True, WHITE)
        screen.blit(rnd_txt, (px + pw//2 - rnd_txt.get_width()//2, py + 340))

        # Partículas
        for p in self._particles:
            alpha = max(0, min(255, int(p["life"] / 0.7 * 255)))
            s = pygame.Surface((p["size"]*2, p["size"]*2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*p["color"], alpha), (p["size"], p["size"]), p["size"])
            screen.blit(s, (int(p["x"])-p["size"], int(p["y"])-p["size"]))

        # ESC
        esc = self._font_s.render("[ESC] Cancelar", True, (70, 65, 95))
        screen.blit(esc, (px + pw//2 - esc.get_width()//2, py + ph - 24))

    def _rgb(self, hue):
        hue = hue % 360
        if hue < 120:   r=int(255*(120-hue)/120); g=int(255*hue/120);     b=0
        elif hue < 240: r=0;  g=int(255*(240-hue)/120); b=int(255*(hue-120)/120)
        else:           r=int(255*(hue-240)/120); g=0; b=int(255*(360-hue)/120)
        return (r, g, b)


CONTRACTS = [
    {"name_key": "agency_deal_small", "reward": 100,  "req": 0,      "color": (60, 160, 80)},
    {"name_key": "agency_deal_med",   "reward": 300,  "req": 50000,  "color": (60, 120, 220)},
    {"name_key": "agency_deal_big",   "reward": 500,  "req": 100000, "color": (200, 140, 20)},
]

class AgencyScene(BaseScene):
    def __init__(self, manager):
        super().__init__(manager)
        self.hud          = HUD(self.player, self.loc)
        self.dialog       = Dialog()
        self.followers_ov = FollowersOverlay(self.player, self.loc)
        self.ranks_ov     = RanksOverlay(self.player, self.loc)
        self.inventory_ov = InventoryOverlay(self.player, self.loc)

        self._font   = None
        self._font_s = None
        self._font_xs= None
        self._font_med=None
        self._anim   = 0.0

        self.px = 640.0
        self.py = 500.0
        self._walk_frame = 0
        self._walk_timer = 0.0
        self._moving     = False
        self._sitting    = False   # jogador sentado no sofa

        # Estado do menu de contratos
        self._menu_open = False
        self._sel       = 0
        self.desk_rect  = pygame.Rect(460, 280, 360, 100)
        self._near_desk = False
        self._minigame  = None   # ContractMinigame ativo

        random.seed(88)
        self._window_lights = [random.random() > 0.3 for _ in range(30)]

    def _ensure_fonts(self):
        if self._font is None:
            self._font   = pygame.font.SysFont("consolas", 20, bold=True)
            self._font_s = pygame.font.SysFont("consolas", 15)
            self._font_xs= pygame.font.SysFont("consolas", 13)
            self._font_med=pygame.font.SysFont("consolas", 18, bold=True)

    def handle_event(self, event):
        # Minigame de assinatura tem prioridade
        if self._minigame:
            result = self._minigame.handle_event(event)
            if result == "complete":
                c = CONTRACTS[self._sel]
                self.player.earn(c["reward"])
                self.player.save()
                self.dialog.show(self.loc.get("agency_signed", reward=c["reward"]))
                self._minigame = None
            elif result == "quit":
                self._minigame = None
            return

        if self._menu_open:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self._menu_open = False
                elif event.key in (pygame.K_UP,):
                    self._sel = max(0, self._sel - 1)
                elif event.key in (pygame.K_DOWN,):
                    self._sel = min(len(CONTRACTS)-1, self._sel + 1)
                elif event.key in (pygame.K_e, pygame.K_RETURN):
                    self._try_start_minigame()
            return

        self.followers_ov.handle_event(event)
        self.ranks_ov.handle_event(event)
        self.inventory_ov.handle_event(event)

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.player.save()
                self.switch_to("city2")
            elif event.key in (pygame.K_e, pygame.K_RETURN) and self._near_desk:
                self._menu_open = True
                self._sel = 0

    def _try_start_minigame(self):
        c = CONTRACTS[self._sel]
        if self.player.followers < c["req"]:
            self.dialog.show(self.loc.get("agency_locked"))
            self._menu_open = False
            return
        self._menu_open = False
        self._minigame  = ContractMinigame(self.loc, c["color"])

    def update(self, dt):
        if self._minigame:
            self._minigame.update(dt)
            self.dialog.update(dt)
            self._anim += dt
            return

        if not self._menu_open:
            self.followers_ov.update(dt)
            self.ranks_ov.update(dt)
            self.inventory_ov.update(dt)
        self.dialog.update(dt)
        self._anim += dt

        if self._menu_open:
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

        new_x = max(80, min(SCREEN_WIDTH - 80,  self.px + dx * SPEED * dt))
        new_y = max(300, min(SCREEN_HEIGHT - 40, self.py + dy * SPEED * dt))

        # So move se a nova posicao estiver numa zona valida
        pr_x = pygame.Rect(new_x - 12, self.py - 12, 24, 24)
        pr_y = pygame.Rect(self.px - 12, new_y - 12, 24, 24)
        if any(w.colliderect(pr_x) for w in WALKABLE_AG):
            self.px = new_x
        if any(w.colliderect(pr_y) for w in WALKABLE_AG):
            self.py = new_y

        pr = pygame.Rect(self.px - 16, self.py - 16, 32, 32)
        self._near_desk = self.desk_rect.inflate(60, 60).colliderect(pr)

        # Detecta se esta sentado num sofa (parado dentro da zona do sofa)
        in_sofa = (SOFA_LEFT_ZONE.collidepoint(self.px, self.py) or
                   SOFA_RIGHT_ZONE.collidepoint(self.px, self.py))
        self._sitting = in_sofa and not self._moving

    def draw(self, screen):
        self._ensure_fonts()
        t = self._anim

        # === FUNDO: escritório moderno ===
        # Gradiente de parede
        for i in range(SCREEN_HEIGHT):
            frac = i / SCREEN_HEIGHT
            r = int(18 + frac * 10)
            g = int(22 + frac * 12)
            b = int(38 + frac * 20)
            pygame.draw.line(screen, (r, g, b), (0, i), (SCREEN_WIDTH, i))

        # Parede de vidro (janelas com vista da cidade)
        self._draw_city_view(screen)

        # Piso de marmor
        pygame.draw.rect(screen, (30, 28, 42), (0, SCREEN_HEIGHT - 180, SCREEN_WIDTH, 180))
        for i in range(0, SCREEN_WIDTH, 120):
            pygame.draw.line(screen, (40, 38, 55), (i, SCREEN_HEIGHT-180), (i, SCREEN_HEIGHT), 1)
        for j in range(SCREEN_HEIGHT-180, SCREEN_HEIGHT, 60):
            pygame.draw.line(screen, (40, 38, 55), (0, j), (SCREEN_WIDTH, j), 1)

        # Rodapé
        pygame.draw.rect(screen, (50, 46, 68), (0, SCREEN_HEIGHT-182, SCREEN_WIDTH, 4))

        # === QUADRO NA PAREDE ===
        self._draw_award_wall(screen)

        # === MESA DO AGENTE ===
        self._draw_agent_desk(screen)

        # === AGENTE NPC ===
        self._draw_agent(screen, 640, 320)

        # === PLANTAS DECORATIVAS ===
        for px2, py2 in [(120, 400), (1140, 400)]:
            self._draw_plant(screen, px2, py2)

        # === SOFA DE ESPERA ===
        self._draw_sofa(screen, 80, 480)
        self._draw_sofa(screen, 1040, 480)

        # Highlight mesa
        if self._near_desk and not self._menu_open:
            pygame.draw.rect(screen, YELLOW, self.desk_rect, 3, border_radius=6)
            hint = self._font.render(self.loc.get("agency_prompt"), True, WHITE)
            hx   = SCREEN_WIDTH//2 - hint.get_width()//2
            bg   = pygame.Surface((hint.get_width()+16, hint.get_height()+8), pygame.SRCALPHA)
            bg.fill((0,0,0,160))
            screen.blit(bg, (hx-8, SCREEN_HEIGHT//2 + 80))
            screen.blit(hint, (hx, SCREEN_HEIGHT//2 + 84))

        # Jogador
        self._draw_player(screen, int(self.px), int(self.py))

        # Titulo e hints
        title = self._font.render(self.loc.get("city2_agency"), True, (180, 160, 220))
        screen.blit(title, (SCREEN_WIDTH//2 - title.get_width()//2, 14))
        back = self._font_s.render(self.loc.get("esc_back"), True, (80, 75, 110))
        screen.blit(back, (10, SCREEN_HEIGHT - 28))
        q_hint = self._font_s.render(self.loc.get("j_canal"), True, (80, 75, 110))
        screen.blit(q_hint, (SCREEN_WIDTH - q_hint.get_width() - 10, SCREEN_HEIGHT - 28))
        g_hint = self._font_s.render(self.loc.get("g_ranks"), True, (80, 75, 110))
        screen.blit(g_hint, (SCREEN_WIDTH - g_hint.get_width() - 10, SCREEN_HEIGHT - 48))

        # Menu de contratos
        if self._menu_open:
            self._draw_contract_menu(screen)

        # Minigame de assinatura
        if self._minigame:
            self._minigame.draw(screen)

        self.followers_ov.draw(screen)
        self.ranks_ov.draw(screen)
        self.inventory_ov.draw(screen)
        self.hud.draw(screen)
        self.dialog.draw(screen)

    # ----------------------------------------------------------------

    def _draw_city_view(self, screen):
        t = self._anim
        PANEL_Y  = 40
        PANEL_H  = 240
        PANEL_Y2 = PANEL_Y + PANEL_H   # y=280 — limite inferior do painel

        # Fundo do painel de vidro
        pygame.draw.rect(screen, (15, 20, 40), (0, PANEL_Y, SCREEN_WIDTH, PANEL_H))

        # Clippa tudo dentro do painel para as janelas nao vazarem
        screen.set_clip(pygame.Rect(0, PANEL_Y, SCREEN_WIDTH, PANEL_H))

        # Predios na vista
        buildings = [
            (50,  60, 55, 180), (110, 20, 45, 220), (160, 80, 60, 160),
            (225, 40, 50, 200), (280, 70, 40, 170), (325, 30, 55, 210),
            (385, 55, 45, 185), (435, 15, 60, 225), (500, 65, 50, 175),
            (555, 45, 40, 195), (600, 25, 55, 215), (660, 60, 45, 180),
            (710, 35, 50, 205), (765, 70, 40, 170), (810, 20, 60, 220),
            (875, 50, 45, 190), (925, 40, 55, 200), (985, 65, 40, 175),
            (1030,30, 50, 210), (1085,55, 45, 185), (1135,45, 55, 195),
            (1195,25, 60, 215),
        ]
        for bx, boff, bw, bh in buildings:
            by = PANEL_Y + PANEL_H - bh + boff
            # Clipa a altura do predio ao painel
            draw_by = max(by, PANEL_Y)
            draw_bh = min(by + bh, PANEL_Y2) - draw_by
            if draw_bh <= 0:
                continue
            pygame.draw.rect(screen, (20, 25, 50), (bx, draw_by, bw, draw_bh))
            # Janelas iluminadas — somente dentro do painel
            for wy in range(by + 6, min(by + bh - 10, PANEL_Y2 - 2), 14):
                if wy < PANEL_Y:
                    continue
                for wx in range(bx + 4, bx + bw - 4, 12):
                    seed = (wx * 7 + wy * 13 + int(t * 0.3)) % 10
                    if seed > 3:
                        hue = (wx * 5 + wy * 3) % 360
                        wc  = self._rgb(hue)
                        wc  = tuple(max(50, min(200, c)) for c in wc)
                        pygame.draw.rect(screen, wc, (wx, wy, 6, 8))

        # Lua
        pygame.draw.circle(screen, (220, 215, 180), (1050, 80), 30)
        pygame.draw.circle(screen, (15, 20, 40),    (1065, 70), 23)

        # Reflexo do vidro
        ref = pygame.Surface((SCREEN_WIDTH, PANEL_H), pygame.SRCALPHA)
        ref.fill((80, 100, 160, 18))
        screen.blit(ref, (0, PANEL_Y))

        # Remove o clip antes das divisoes e moldura
        screen.set_clip(None)

        # Divisoes do vidro
        for xi in range(0, SCREEN_WIDTH, 160):
            pygame.draw.line(screen, (50, 46, 70), (xi, PANEL_Y), (xi, PANEL_Y2), 2)

        # Moldura do painel (por cima de tudo, sem clip)
        pygame.draw.rect(screen, (50, 46, 70), (0, PANEL_Y, SCREEN_WIDTH, PANEL_H), 3)

    def _draw_agent_desk(self, screen):
        x, y, w, h = self.desk_rect.x, self.desk_rect.y, self.desk_rect.w, self.desk_rect.h
        # Tampo da mesa
        pygame.draw.rect(screen, (35, 28, 55), (x, y, w, h), border_radius=6)
        pygame.draw.rect(screen, (50, 40, 75), (x, y, w, 14), border_radius=6)
        pygame.draw.rect(screen, (25, 20, 40), (x, y, w, h), 2, border_radius=6)
        # Pernas da mesa
        pygame.draw.rect(screen, (28, 22, 42), (x + 12, y + h, 18, 50))
        pygame.draw.rect(screen, (28, 22, 42), (x + w - 30, y + h, 18, 50))
        # Itens na mesa
        # Notebook
        pygame.draw.rect(screen, (20, 20, 28), (x + 20, y + 20, 100, 65), border_radius=4)
        pygame.draw.rect(screen, (8, 12, 30),  (x + 22, y + 22, 96, 55))
        # Tela do notebook
        for li in range(4):
            lc = (0, int(100 + li * 30), int(50 + li * 20))
            pygame.draw.rect(screen, lc, (x + 24, y + 25 + li * 12, 80, 8), border_radius=2)
        # Papéis / contratos
        pygame.draw.rect(screen, (235, 230, 210), (x + 140, y + 18, 70, 58), border_radius=2)
        pygame.draw.rect(screen, (200, 195, 175), (x + 145, y + 24, 60, 44), border_radius=1)
        for li in range(5):
            pygame.draw.line(screen, (160, 150, 130),
                             (x + 148, y + 30 + li * 8), (x + 202, y + 30 + li * 8), 1)
        # Caneta
        pygame.draw.rect(screen, (20, 80, 160), (x + 220, y + 50, 60, 6), border_radius=3)
        pygame.draw.circle(screen, (180, 160, 40), (x + 278, y + 53), 4)
        # Telefone
        pygame.draw.rect(screen, (30, 28, 40), (x + 300, y + 20, 44, 55), border_radius=4)
        pygame.draw.rect(screen, (20, 18, 30), (x + 304, y + 24, 36, 28))
        for bi in range(9):
            pygame.draw.rect(screen, (50, 48, 65),
                             (x + 306 + (bi%3)*11, y + 56 + (bi//3)*6, 8, 4), border_radius=1)

    def _draw_agent(self, screen, x, y):
        """NPC agente sentado atrás da mesa."""
        skin = (220, 175, 120)
        suit = (40, 30, 60)
        shirt= (220, 215, 230)
        hair = (80, 50, 20)
        # Corpo (sentado, atrás da mesa — parcialmente visível)
        pygame.draw.rect(screen, suit,  (x-28, y-30, 56, 38), border_radius=6)
        pygame.draw.rect(screen, shirt, (x-10, y-28, 20, 34))
        # Gravata
        pygame.draw.polygon(screen, (180, 30, 50),
                            [(x-4, y-26), (x+4, y-26), (x+2, y+4), (x, y+8), (x-2, y+4)])
        # Bracos
        pygame.draw.rect(screen, suit, (x-42, y-28, 16, 30), border_radius=4)
        pygame.draw.rect(screen, suit, (x+26, y-28, 16, 30), border_radius=4)
        # Maos
        pygame.draw.ellipse(screen, skin, (x-48, y-2, 16, 10))
        pygame.draw.ellipse(screen, skin, (x+32, y-2, 16, 10))
        # Cabeca
        pygame.draw.circle(screen, skin, (x, y-52), 22)
        # Cabelo
        pygame.draw.rect(screen, hair, (x-22, y-74, 44, 16), border_radius=8)
        pygame.draw.rect(screen, hair, (x-22, y-74, 12, 24), border_radius=4)
        # Olhos
        pygame.draw.circle(screen, (40, 30, 20), (x-8, y-52), 3)
        pygame.draw.circle(screen, (40, 30, 20), (x+8, y-52), 3)
        pygame.draw.circle(screen, WHITE, (x-7, y-53), 1)
        pygame.draw.circle(screen, WHITE, (x+9, y-53), 1)
        # Sorriso
        pygame.draw.arc(screen, (160, 80, 80),
                        pygame.Rect(x-6, y-44, 12, 8), math.pi, 2*math.pi, 2)
        # Oculos
        pygame.draw.rect(screen, (60, 50, 80), (x-16, y-56, 14, 9), border_radius=3)
        pygame.draw.rect(screen, (60, 50, 80), (x+2,  y-56, 14, 9), border_radius=3)
        pygame.draw.line(screen, (60, 50, 80), (x-2, y-52), (x+2, y-52), 2)

    def _draw_award_wall(self, screen):
        t = self._anim
        # Apenas dois quadros — o terceiro ficava escondido atrás da mesa
        awards = [
            (160, 305, "TOP CREATOR\n2023", (180, 150, 40)),
            (290, 295, "1M VIEWS\nAWARD",   (180, 180, 180)),
        ]
        for ax, ay, text, c in awards:
            pygame.draw.rect(screen, (25, 22, 35), (ax, ay, 100, 70), border_radius=4)
            pygame.draw.rect(screen, c, (ax, ay, 100, 70), 2, border_radius=4)
            # Placa dourada
            pygame.draw.rect(screen, tuple(max(0,v-30) for v in c), (ax+8, ay+8, 84, 54), border_radius=3)
            lines = text.split("\n")
            for li, ln in enumerate(lines):
                s = self._font_xs.render(ln, True, c)
                screen.blit(s, (ax + 50 - s.get_width()//2, ay + 22 + li * 16))
        # Logo da agencia
        pygame.draw.rect(screen, (30, 25, 50), (820, 290, 180, 80), border_radius=6)
        pygame.draw.rect(screen, self._rgb(int(t*50)%360), (820, 290, 180, 80), 2, border_radius=6)
        logo = self._font_med.render("CREATOR", True, self._rgb(int(t*50)%360))
        logo2= self._font_xs.render("AGENCY", True, (180, 160, 220))
        screen.blit(logo,  (910 - logo.get_width()//2,  305))
        screen.blit(logo2, (910 - logo2.get_width()//2, 330))

    def _draw_plant(self, screen, x, y):
        # Vaso
        pygame.draw.polygon(screen, (80, 55, 35),
                            [(x-20, y+60), (x+20, y+60), (x+15, y+30), (x-15, y+30)])
        pygame.draw.rect(screen, (100, 70, 45), (x-22, y+28, 44, 8), border_radius=2)
        # Folhas
        for i in range(7):
            ang = math.radians(i * 51 + self._anim * 8)
            lx  = x + int(math.cos(ang) * 22)
            ly  = y + 10 + int(math.sin(ang) * 14)
            pygame.draw.line(screen, (30, 120, 50), (x, y+28), (lx, ly), 4)
            pygame.draw.circle(screen, (40, 150, 60), (lx, ly), 8)

    def _draw_sofa(self, screen, x, y):
        # Sofa moderno 2 lugares
        pygame.draw.rect(screen, (50, 40, 70), (x, y, 180, 60), border_radius=8)
        pygame.draw.rect(screen, (65, 52, 88), (x, y, 180, 16), border_radius=8)
        # Encosto
        pygame.draw.rect(screen, (55, 44, 76), (x, y-40, 180, 44), border_radius=8)
        pygame.draw.rect(screen, (70, 58, 92), (x, y-40, 180, 10), border_radius=8)
        # Braccos
        pygame.draw.rect(screen, (60, 48, 80), (x-16, y-36, 20, 92), border_radius=6)
        pygame.draw.rect(screen, (60, 48, 80), (x+176, y-36, 20, 92), border_radius=6)
        # Almofadas
        for ai in range(2):
            ax = x + 16 + ai * 84
            pygame.draw.rect(screen, (80, 62, 105), (ax, y+4, 70, 50), border_radius=6)
            pygame.draw.rect(screen, (90, 70, 118), (ax+4, y+4, 62, 14), border_radius=6)

    def _draw_contract_menu(self, screen):
        t = self._anim
        # Overlay
        ov = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 200))
        screen.blit(ov, (0, 0))

        pw, ph = 720, 380
        px = (SCREEN_WIDTH  - pw) // 2
        py = (SCREEN_HEIGHT - ph) // 2

        pygame.draw.rect(screen, (12, 10, 22), (px, py, pw, ph), border_radius=14)
        # Borda animada
        for side in range(4):
            c = self._rgb((int(t*55)+side*90)%360)
            if side==0: pygame.draw.line(screen,c,(px,py),(px+pw,py),2)
            elif side==1: pygame.draw.line(screen,c,(px+pw,py),(px+pw,py+ph),2)
            elif side==2: pygame.draw.line(screen,c,(px+pw,py+ph),(px,py+ph),2)
            else: pygame.draw.line(screen,c,(px,py+ph),(px,py),2)

        title = self._font_med.render(self.loc.get("agency_menu_title"), True, WHITE)
        screen.blit(title, (px + pw//2 - title.get_width()//2, py + 14))
        pygame.draw.line(screen, (50,45,70), (px+20,py+44), (px+pw-20,py+44), 1)

        for i, c in enumerate(CONTRACTS):
            ry     = py + 54 + i * 96
            sel    = (i == self._sel)
            locked = self.player.followers < c["req"]

            # Fundo da linha
            bg_c = (22, 18, 38) if sel else (14, 12, 24)
            pygame.draw.rect(screen, bg_c, (px+20, ry, pw-40, 82), border_radius=8)
            bc   = (self._rgb(int(t*60)%360) if sel
                    else ((80,80,80) if locked else c["color"]))
            pygame.draw.rect(screen, bc, (px+20, ry, pw-40, 82), 2, border_radius=8)

            # Seta seletor
            if sel:
                arrow = self._font_med.render("▶", True, self._rgb(int(t*60)%360))
                screen.blit(arrow, (px + 28, ry + 28))

            # Nome do contrato
            name = self.loc.get(c["name_key"])
            nc   = (80,80,90) if locked else (c["color"] if sel else WHITE)
            ns   = self._font_med.render(name, True, nc)
            screen.blit(ns, (px + 58, ry + 14))

            # Recompensa
            rs = self._font_s.render(f"$ {c['reward']}", True, (200, 200, 60) if not locked else (80,80,80))
            screen.blit(rs, (px + 58, ry + 40))

            # Requisito
            if c["req"] > 0:
                req_txt = f"{c['req']//1000}k seguidores"
                rc2 = (80,80,90) if locked else (130,120,160)
                req_s = self._font_xs.render(req_txt, True, rc2)
                screen.blit(req_s, (px + 58, ry + 60))

            # Cadeado se bloqueado
            if locked:
                lock_s = self._font_s.render("🔒", True, (120,100,40))
                screen.blit(lock_s, (px + pw - 80, ry + 30))
            else:
                ok_s = self._font_s.render("✓", True, (60, 200, 80))
                screen.blit(ok_s, (px + pw - 60, ry + 30))

        hint = self._font_xs.render("[↑↓] Navegar   [E] Assinar   [ESC] Fechar", True, (70,65,95))
        screen.blit(hint, (px + pw//2 - hint.get_width()//2, py + ph - 22))

    def _draw_player(self, screen, x, y):
        skin=(255,210,170); body=(60,100,180); legs=(40,40,80); hair=(60,40,20); shoe=(25,25,45)

        if self._sitting:
            # Jogador sentado no sofa
            # Sombra
            pygame.draw.ellipse(screen, (0,0,0), (x-20, y+14, 40, 10))
            # Pernas horizontais (esticadas pra frente)
            pygame.draw.rect(screen, legs, (x-16, y+4,  14, 12), border_radius=4)
            pygame.draw.rect(screen, legs, (x+2,  y+4,  14, 12), border_radius=4)
            pygame.draw.rect(screen, shoe, (x-18, y+10, 14,  8), border_radius=3)
            pygame.draw.rect(screen, shoe, (x+4,  y+10, 14,  8), border_radius=3)
            # Torso (mais curto, inclinado)
            pygame.draw.rect(screen, body, (x-16, y-18, 32, 24), border_radius=6)
            pygame.draw.rect(screen, tuple(max(0,c-20) for c in body),(x-16,y-18,32,5),border_radius=6)
            # Bracos descansando nos lados
            pygame.draw.rect(screen, body, (x-26, y-16, 12, 18), border_radius=4)
            pygame.draw.rect(screen, body, (x+14, y-16, 12, 18), border_radius=4)
            # Cabeca
            pygame.draw.circle(screen, skin, (x, y-32), 18)
            pygame.draw.rect(screen, hair, (x-18, y-50, 36, 14), border_radius=6)
            pygame.draw.circle(screen, (40,40,40), (x-6, y-32), 3)
            pygame.draw.circle(screen, (40,40,40), (x+6, y-32), 3)
            pygame.draw.arc(screen,(180,100,100),pygame.Rect(x-5,y-26,10,6),3.14,6.28,2)
        else:
            # Jogador em pe / andando
            offset = [0, 8, 0, -8][self._walk_frame] if self._moving else 0
            pygame.draw.ellipse(screen, (0,0,0), (x-22, y+30, 44, 12))
            pygame.draw.rect(screen, legs, (x-16, y+12, 13, 20+offset), border_radius=4)
            pygame.draw.rect(screen, legs, (x+3,  y+12, 13, 20-offset), border_radius=4)
            pygame.draw.rect(screen, shoe, (x-18, y+30+offset, 15, 8), border_radius=3)
            pygame.draw.rect(screen, shoe, (x+1,  y+30-offset, 15, 8), border_radius=3)
            pygame.draw.rect(screen, body, (x-18, y-16, 36, 30), border_radius=6)
            pygame.draw.rect(screen, tuple(max(0,c-20) for c in body),(x-18,y-16,36,5),border_radius=6)
            pygame.draw.rect(screen, body, (x-26, y-14, 10, 22), border_radius=4)
            pygame.draw.rect(screen, body, (x+16, y-14, 10, 22), border_radius=4)
            pygame.draw.circle(screen, skin, (x, y-28), 18)
            pygame.draw.rect(screen, hair, (x-18, y-46, 36, 14), border_radius=6)
            pygame.draw.circle(screen, (40,40,40), (x-6, y-28), 3)
            pygame.draw.circle(screen, (40,40,40), (x+6, y-28), 3)
            pygame.draw.arc(screen,(180,100,100),pygame.Rect(x-5,y-22,10,6),3.14,6.28,2)

    def _rgb(self, hue):
        hue=hue%360
        if hue<120:   r=int(255*(120-hue)/120);g=int(255*hue/120);b=0
        elif hue<240: r=0;g=int(255*(240-hue)/120);b=int(255*(hue-120)/120)
        else:         r=int(255*(hue-240)/120);g=0;b=int(255*(360-hue)/120)
        return (r,g,b)
