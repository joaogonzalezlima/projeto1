import pygame, math, random
from game.scenes.base_scene import BaseScene
from game.constants import *
from game.ui.hud import HUD
from game.ui.dialog import Dialog
from game.ui.followers_overlay import FollowersOverlay
from game.ui.ranks_overlay import RanksOverlay
from game.ui.inventory_overlay import InventoryOverlay

SPEED = 180

# ── Minigame de frases de palco ──────────────────────────────────────────────
# Frases usando apenas letras que NAO conflitam com controles do jogo
# Letras evitadas: J (canal), G (ranks), L (inventario), M (mapa), E (interagir)
# W A S D (movimento) sao ok pois o update() retorna cedo quando minigame esta ativo
STAGE_PHRASES = [
    "OLA MEUS FAS",
    "COMO VCS ESTAO",
    "VOCES SAO OS TOP",
    "VALEU TURMA",
    "BORA CURTIR SHOW",
    "VCS SAO INCRIVEIS",
    "OBRIGADO A TODOS",
    "VCS SAO NOSSA FORCA",
    "BORA CANTAR JUNTO",
    "FORCA TORCIDA",
]

PHRASES_TO_WIN = 5   # quantas frases completar para ganhar

# Mapa de tecla -> letra (letras e espaco)
def _key_to_char(event):
    """Retorna a letra maiuscula da tecla pressionada, ou ' ' para espaco."""
    if event.key == pygame.K_SPACE:
        return ' '
    name = pygame.key.name(event.key)
    if len(name) == 1 and name.isalpha():
        return name.upper()
    return None


class PhraseGame:
    def __init__(self, loc):
        self.loc          = loc
        self._font_big    = None
        self._font_med    = None
        self._font_s      = None
        self._font_xs     = None
        self._anim        = 0.0
        self._shake       = 0.0
        self._flash       = 0.0
        self._flash_ok    = True
        self.phrases_done = 0
        self._typed       = []     # chars digitados corretamente
        self._phrase      = ""
        self._particles   = []
        self._used        = []
        self._new_phrase()

    def _new_phrase(self):
        pool = [p for p in STAGE_PHRASES if p not in self._used]
        if not pool:
            self._used = []
            pool = STAGE_PHRASES[:]
        self._phrase = random.choice(pool)
        self._used.append(self._phrase)
        self._typed  = []

    def _ensure_fonts(self):
        if self._font_big is None:
            self._font_big = pygame.font.SysFont("consolas", 38, bold=True)
            self._font_med = pygame.font.SysFont("consolas", 22, bold=True)
            self._font_s   = pygame.font.SysFont("consolas", 16)
            self._font_xs  = pygame.font.SysFont("consolas", 13)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return "quit"
            ch = _key_to_char(event)
            if ch is not None:
                expected = self._phrase[len(self._typed)]
                if ch == expected:
                    self._typed.append(ch)
                    self._flash    = 0.18
                    self._flash_ok = True
                    self._spawn_particles((60, 200, 100))
                    if len(self._typed) == len(self._phrase):
                        self.phrases_done += 1
                        if self.phrases_done >= PHRASES_TO_WIN:
                            return "complete"
                        self._new_phrase()
                else:
                    self._typed    = []
                    self._flash    = 0.35
                    self._flash_ok = False
                    self._shake    = 0.25
                    self._spawn_particles((220, 50, 50))
        return None

    def _spawn_particles(self, color):
        cx, cy = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2
        for _ in range(14):
            ang = random.uniform(0, math.pi * 2)
            sp  = random.uniform(100, 300)
            self._particles.append({
                "x": cx, "y": cy,
                "vx": math.cos(ang) * sp,
                "vy": math.sin(ang) * sp - 100,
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
        sx = int(random.uniform(-5, 5)) if self._shake > 0 else 0
        sy = int(random.uniform(-3, 3)) if self._shake > 0 else 0

        # Overlay escuro
        ov = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 200))
        screen.blit(ov, (0, 0))

        # Flash de feedback
        if self._flash > 0:
            fc     = (0, 220, 80) if self._flash_ok else (220, 30, 30)
            falpha = int(self._flash / 0.35 * 90)
            fs     = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            fs.fill((*fc, falpha))
            screen.blit(fs, (0, 0))

        # Painel central
        pw, ph = 860, 420
        px = (SCREEN_WIDTH  - pw) // 2 + sx
        py = (SCREEN_HEIGHT - ph) // 2 + sy

        pygame.draw.rect(screen, (8, 6, 18), (px, py, pw, ph), border_radius=16)

        # Borda neon animada
        for side in range(4):
            c = self._rgb((int(t * 60) + side * 90) % 360)
            if side == 0: pygame.draw.line(screen, c, (px, py),         (px+pw, py),         2)
            elif side==1: pygame.draw.line(screen, c, (px+pw, py),      (px+pw, py+ph),      2)
            elif side==2: pygame.draw.line(screen, c, (px+pw, py+ph),   (px, py+ph),         2)
            else:         pygame.draw.line(screen, c, (px, py+ph),      (px, py),            2)

        # Titulo
        title = self._font_med.render("FALE COM O PUBLICO!", True, WHITE)
        screen.blit(title, (px + pw//2 - title.get_width()//2, py + 14))
        pygame.draw.line(screen, (50, 45, 70), (px+20, py+46), (px+pw-20, py+46), 1)

        # Instrucao
        instr = self._font_s.render(
            f"Digite a frase {PHRASES_TO_WIN}x para completar o show!", True, (130, 120, 160))
        screen.blit(instr, (px + pw//2 - instr.get_width()//2, py + 54))

        # Progresso (bolinhas)
        for i in range(PHRASES_TO_WIN):
            cx2 = px + pw//2 - (PHRASES_TO_WIN * 30)//2 + i * 30 + 15
            cy2 = py + 88
            done = i < self.phrases_done
            c    = (60, 220, 100) if done else (30, 28, 45)
            pygame.draw.circle(screen, c, (cx2, cy2), 10)
            pygame.draw.circle(screen, tuple(min(255,v+50) for v in c), (cx2, cy2), 10, 2)
            if done:
                ck = self._font_xs.render("v", True, WHITE)
                screen.blit(ck, (cx2 - ck.get_width()//2, cy2 - ck.get_height()//2))

        # === FRASE: uma letra por caixa ===
        phrase = self._phrase
        letter_w = min(52, (pw - 40) // max(1, len(phrase)))
        total_w  = len(phrase) * letter_w
        lx_start = px + pw//2 - total_w//2
        word_y   = py + 122

        for i, ch in enumerate(phrase):
            lx     = lx_start + i * letter_w
            typed  = i < len(self._typed)
            active = i == len(self._typed)
            is_spc = (ch == ' ')

            if is_spc:
                # Espaco: apenas uma linha discreta
                if not typed:
                    pygame.draw.rect(screen, (40, 36, 58),
                                     (lx + 4, word_y + 54, letter_w - 8, 3), border_radius=2)
                continue

            pulse = int(abs(math.sin(t * 6)) * 3) if active else 0
            rect  = pygame.Rect(lx + 2 - pulse, word_y - pulse,
                                letter_w - 4 + pulse*2, 58 + pulse*2)

            if typed:
                bg_c = (15, 55, 25); border_c = (50, 200, 80)
            elif active:
                bg_c = (22, 18, 40); border_c = self._rgb(int(t*80)%360)
            else:
                bg_c = (12, 10, 22); border_c = (38, 34, 55)

            pygame.draw.rect(screen, bg_c,     rect, border_radius=8)
            pygame.draw.rect(screen, border_c, rect, 2, border_radius=8)

            # Letra
            lc = (60, 200, 80) if typed else (WHITE if active else (100, 90, 130))
            ls = self._font_big.render(ch, True, lc)
            screen.blit(ls, (rect.centerx - ls.get_width()//2,
                              rect.centery - ls.get_height()//2))

            if typed:
                ck = self._font_xs.render("v", True, (60, 200, 80))
                screen.blit(ck, (rect.right - 12, rect.top + 3))

        # Dica: proxima letra
        if len(self._typed) < len(phrase):
            next_ch = phrase[len(self._typed)]
            if next_ch == ' ':
                hint_txt = "Pressione ESPACO"
            else:
                hint_txt = f"Pressione  [ {next_ch} ]"
            ht = self._font_s.render(hint_txt, True, self._rgb(int(t*60)%360))
            screen.blit(ht, (px + pw//2 - ht.get_width()//2, py + 200))

        # Barra de progresso da frase atual
        prog_txt = f"{len(self._typed)}/{len(phrase)} letras"
        ps = self._font_s.render(prog_txt, True, (100, 90, 130))
        screen.blit(ps, (px + pw//2 - ps.get_width()//2, py + 232))

        bar_w2 = 500
        bx2    = px + pw//2 - bar_w2//2
        by2    = py + 255
        pygame.draw.rect(screen, (20, 18, 35), (bx2, by2, bar_w2, 12), border_radius=5)
        if phrase:
            prog = len(self._typed) / len(phrase)
            hue  = int(prog * 120)
            pygame.draw.rect(screen, self._rgb(hue),
                             (bx2, by2, int(bar_w2 * prog), 12), border_radius=5)
        pygame.draw.rect(screen, (50, 46, 70), (bx2, by2, bar_w2, 12), 1, border_radius=5)

        # Progresso de frases
        rnd = self._font_med.render(
            f"Frases: {self.phrases_done}/{PHRASES_TO_WIN}", True, WHITE)
        screen.blit(rnd, (px + pw//2 - rnd.get_width()//2, py + 282))

        # Microfone decorativo
        mic_x = px + 50
        mic_y = py + 200
        pygame.draw.rect(screen, (80, 76, 100), (mic_x - 3, mic_y, 6, 40))
        pygame.draw.ellipse(screen, (100, 96, 120), (mic_x - 14, mic_y - 18, 28, 22))
        pygame.draw.ellipse(screen, (130, 126, 155), (mic_x - 11, mic_y - 15, 22, 16))

        # Particulas
        for p in self._particles:
            alpha = max(0, min(255, int(p["life"] / 0.7 * 255)))
            s = pygame.Surface((p["size"]*2, p["size"]*2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*p["color"], alpha), (p["size"], p["size"]), p["size"])
            screen.blit(s, (int(p["x"])-p["size"], int(p["y"])-p["size"]))

        # ESC
        esc = self._font_xs.render("[ESC] Sair", True, (60, 55, 80))
        screen.blit(esc, (px + pw//2 - esc.get_width()//2, py + ph - 22))

    def _rgb(self, hue):
        hue=hue%360
        if hue<120:   r=int(255*(120-hue)/120);g=int(255*hue/120);b=0
        elif hue<240: r=0;g=int(255*(240-hue)/120);b=int(255*(hue-120)/120)
        else:         r=int(255*(hue-240)/120);g=0;b=int(255*(360-hue)/120)
        return (r,g,b)


# Tapete vermelho e zonas caminhaveisno evento
CARPET_X     = 590          # borda esquerda do tapete
CARPET_W     = 100          # largura do tapete
CARPET_Y     = 375          # começa na base do palco
CARPET_RECT  = pygame.Rect(CARPET_X, CARPET_Y, CARPET_W, SCREEN_HEIGHT - CARPET_Y)

# Jogador so pode andar pelo tapete vermelho e frente do palco
WALKABLE_EV = [
    CARPET_RECT,                          # tapete vermelho
    pygame.Rect(380, 340, 520, 60),       # frente do palco (para interagir)
]

# Zona de exclusao dos fas (tapete + margem lateral)
CROWD_EXCLUDE = pygame.Rect(CARPET_X - 20, CARPET_Y, CARPET_W + 40, SCREEN_HEIGHT)


# ── Cena do Evento ───────────────────────────────────────────────────────────
class EventScene(BaseScene):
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
        self._anim   = 0.0
        self._minigame = None

        self.px = 640.0
        self.py = 620.0          # começa na entrada do tapete (base)
        self._walk_frame = 0
        self._walk_timer = 0.0
        self._moving     = False

        self.stage_rect  = pygame.Rect(380, 260, 520, 120)
        self._near_stage = False

        # Gera fãs fora do tapete vermelho
        random.seed(33)
        self._crowd = []
        attempts = 0
        while len(self._crowd) < 80 and attempts < 2000:
            attempts += 1
            cx2 = random.randint(60, SCREEN_WIDTH - 60)
            cy2 = random.randint(400, SCREEN_HEIGHT - 40)
            if not CROWD_EXCLUDE.collidepoint(cx2, cy2):
                self._crowd.append((cx2, cy2))
        self._spot_phases = [random.uniform(0, math.pi*2) for _ in range(8)]

    def _ensure_fonts(self):
        if self._font is None:
            self._font   = pygame.font.SysFont("consolas", 20, bold=True)
            self._font_s = pygame.font.SysFont("consolas", 15)
            self._font_xs= pygame.font.SysFont("consolas", 13)

    def handle_event(self, event):
        # Minigame bloqueia TODOS os outros inputs
        if self._minigame:
            result = self._minigame.handle_event(event)
            if result == "complete":
                gained = 300
                self.player.followers += gained
                self.player.save()
                self.dialog.show(self.loc.get("followers_gained", gained=gained))
                self._minigame = None
            elif result == "quit":
                self._minigame = None
            return

        self.followers_ov.handle_event(event)
        self.ranks_ov.handle_event(event)
        self.inventory_ov.handle_event(event)

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.player.save()
                self.switch_to("city2")
            elif event.key in (pygame.K_e, pygame.K_RETURN) and self._near_stage:
                self._minigame = PhraseGame(self.loc)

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

        new_x = max(40, min(SCREEN_WIDTH  - 40, self.px + dx * SPEED * dt))
        new_y = max(300, min(SCREEN_HEIGHT - 40, self.py + dy * SPEED * dt))

        # Restringe ao tapete vermelho e frente do palco
        pr_x = pygame.Rect(new_x - 12, self.py - 12, 24, 24)
        pr_y = pygame.Rect(self.px - 12, new_y - 12, 24, 24)
        if any(w.colliderect(pr_x) for w in WALKABLE_EV):
            self.px = new_x
        if any(w.colliderect(pr_y) for w in WALKABLE_EV):
            self.py = new_y

        pr = pygame.Rect(self.px - 16, self.py - 16, 32, 32)
        self._near_stage = self.stage_rect.inflate(60, 60).colliderect(pr)

    def draw(self, screen):
        self._ensure_fonts()
        t = self._anim

        # === FUNDO: venue escuro ===
        screen.fill((6, 4, 14))

        # Teto (vigas de palco)
        pygame.draw.rect(screen, (18, 15, 28), (0, 0, SCREEN_WIDTH, 80))
        for i in range(0, SCREEN_WIDTH, 120):
            pygame.draw.rect(screen, (28, 24, 42), (i, 0, 10, 80))

        # Trilhos de luz no teto
        pygame.draw.rect(screen, (35, 32, 50), (60, 18, 1160, 12), border_radius=4)

        # === SPOTS COLORIDOS DO TETO ===
        spot_xs = [120, 240, 380, 520, 640, 760, 900, 1040, 1160]
        for i, sx in enumerate(spot_xs):
            phase  = self._spot_phases[i % len(self._spot_phases)]
            hue    = (int(t * 45) + i * 40) % 360
            c      = self._rgb(hue)
            bright = 0.5 + abs(math.sin(t * 1.5 + phase)) * 0.5
            c      = tuple(int(v * bright) for v in c)
            # Cone
            cone_h = 500
            target_x = sx + int(math.sin(t * 0.8 + phase) * 80)
            cone = pygame.Surface((200, cone_h), pygame.SRCALPHA)
            for r in range(80, 0, -8):
                alpha = int((80 - r) / 80 * 45)
                pygame.draw.ellipse(cone, (*c, alpha), (100 - r, 0, r * 2, cone_h))
            screen.blit(cone, (target_x - 100, 30))
            # Bolinha do spot
            pygame.draw.circle(screen, c, (sx, 24), 6)
            # Linha de cabo
            pygame.draw.line(screen, (40, 38, 55), (sx, 0), (sx, 18), 2)

        # === CHAO ===
        pygame.draw.rect(screen, (14, 12, 24), (0, SCREEN_HEIGHT - 200, SCREEN_WIDTH, 200))
        for i in range(0, SCREEN_WIDTH, 80):
            pygame.draw.line(screen, (20, 18, 32),
                             (i, SCREEN_HEIGHT-200), (i, SCREEN_HEIGHT), 1)

        # Reflexo de luz no chao
        for i, sx in enumerate(spot_xs[::2]):
            hue = (int(t*45)+i*80)%360
            c   = self._rgb(hue)
            ref = pygame.Surface((160, 60), pygame.SRCALPHA)
            for r in range(40,0,-6):
                a = int((40-r)/40*30)
                pygame.draw.ellipse(ref,(*c,a),(80-r,30-r//2,r*2,r))
            screen.blit(ref,(sx-80, SCREEN_HEIGHT-100))

        # === PLATEIA (crowd) ===
        self._draw_crowd(screen)

        # === TAPETE VERMELHO ===
        self._draw_red_carpet(screen)

        # === PALCO ===
        self._draw_stage(screen)

        # === CAIXAS DE SOM ===
        for spx in [100, 220, 1060, 1180]:
            self._draw_speaker(screen, spx, 190)

        # === TELOES LATERAIS ===
        self._draw_screen(screen, 40,  120, 200, 130)
        self._draw_screen(screen, 1040,120, 200, 130)

        # Destaque palco
        if self._near_stage and not self._minigame:
            pygame.draw.rect(screen, YELLOW, self.stage_rect, 3, border_radius=6)
            hint = self._font.render(self.loc.get("event_prompt"), True, WHITE)
            hx   = SCREEN_WIDTH//2 - hint.get_width()//2
            bg   = pygame.Surface((hint.get_width()+16, hint.get_height()+8), pygame.SRCALPHA)
            bg.fill((0,0,0,160))
            screen.blit(bg, (hx-8, SCREEN_HEIGHT//2 + 80))
            screen.blit(hint, (hx, SCREEN_HEIGHT//2 + 84))

        if not self._minigame:
            self._draw_player(screen, int(self.px), int(self.py))

        # Titulo e hints
        title = self._font.render(self.loc.get("city2_event"), True, self._rgb(int(t*40)%360))
        screen.blit(title, (SCREEN_WIDTH//2 - title.get_width()//2, 88))
        back = self._font_s.render(self.loc.get("esc_back"), True, (80,75,110))
        screen.blit(back, (10, SCREEN_HEIGHT-28))
        q_hint = self._font_s.render(self.loc.get("j_canal"), True, (80,75,110))
        screen.blit(q_hint, (SCREEN_WIDTH-q_hint.get_width()-10, SCREEN_HEIGHT-28))
        g_hint = self._font_s.render(self.loc.get("g_ranks"), True, (80,75,110))
        screen.blit(g_hint, (SCREEN_WIDTH-g_hint.get_width()-10, SCREEN_HEIGHT-48))

        if self._minigame:
            self._minigame.draw(screen)

        self.followers_ov.draw(screen)
        self.ranks_ov.draw(screen)
        self.inventory_ov.draw(screen)
        self.hud.draw(screen)
        self.dialog.draw(screen)

    # ----------------------------------------------------------------

    def _draw_red_carpet(self, screen):
        t  = self._anim
        cx = CARPET_X
        cw = CARPET_W
        cy = CARPET_Y
        ch = SCREEN_HEIGHT - cy

        # Sombra lateral do tapete
        shadow = pygame.Surface((cw + 20, ch), pygame.SRCALPHA)
        shadow.fill((0, 0, 0, 60))
        screen.blit(shadow, (cx - 10, cy))

        # Corpo do tapete vermelho
        pygame.draw.rect(screen, (160, 10, 20), (cx, cy, cw, ch))

        # Gradiente de brilho no centro
        for i in range(cw // 2):
            alpha = int((1 - i / (cw // 2)) * 40)
            s = pygame.Surface((2, ch), pygame.SRCALPHA)
            s.fill((255, 80, 80, alpha))
            screen.blit(s, (cx + cw // 2 - i, cy))
            screen.blit(s, (cx + cw // 2 + i, cy))

        # Bordas douradas
        border_c = (200, 165, 30)
        pygame.draw.rect(screen, border_c, (cx - 4, cy, 4, ch))
        pygame.draw.rect(screen, border_c, (cx + cw, cy, 4, ch))

        # Detalhes: linhas horizontais decorativas
        for row in range(cy, SCREEN_HEIGHT, 40):
            pygame.draw.line(screen, (140, 8, 16),
                             (cx + 8, row), (cx + cw - 8, row), 1)

        # Postes com cordas de isolamento (esquerda e direita)
        for side in [cx - 18, cx + cw + 14]:
            for py2 in range(cy + 30, SCREEN_HEIGHT, 80):
                # Poste
                pygame.draw.rect(screen, (180, 150, 20), (side - 3, py2 - 30, 6, 36))
                pygame.draw.circle(screen, (220, 190, 50), (side, py2 - 30), 6)
                # Corda dourada entre postes
                if py2 + 80 < SCREEN_HEIGHT:
                    wave = int(math.sin(t * 2 + py2 * 0.05) * 3)
                    pygame.draw.arc(screen, (180, 150, 20),
                                    pygame.Rect(side - 4, py2 + wave, 8, 44),
                                    math.pi, 2 * math.pi, 2)

        # Reflexo animado de luz no tapete
        ref_x = cx + cw // 2 + int(math.sin(t * 1.5) * 20)
        ref_s = pygame.Surface((30, ch), pygame.SRCALPHA)
        for i in range(15):
            alpha = max(0, 18 - i)
            pygame.draw.rect(ref_s, (255, 200, 200, alpha), (i, 0, 1, ch))
        screen.blit(ref_s, (ref_x - 15, cy))

    def _draw_stage(self, screen):
        t = self._anim
        r = self.stage_rect
        # Sombra
        pygame.draw.rect(screen, (0,0,0), (r.x+6, r.y+6, r.w, r.h), border_radius=8)
        # Corpo do palco
        pygame.draw.rect(screen, (30, 24, 45), r, border_radius=8)
        pygame.draw.rect(screen, (45, 36, 65), (r.x, r.y, r.w, 18), border_radius=8)
        pygame.draw.rect(screen, (25, 20, 38), r, 2, border_radius=8)
        # Borda de luz neon no palco
        neon = self._rgb(int(t*60)%360)
        pygame.draw.rect(screen, neon, r, 1, border_radius=8)
        # Microfone central no palco
        cx = r.centerx
        cy = r.centery
        pygame.draw.rect(screen, (60, 56, 75), (cx-3, cy-28, 6, 50))
        pygame.draw.ellipse(screen, (80, 76, 96), (cx-14, cy-42, 28, 22))
        pygame.draw.ellipse(screen, (100, 96, 120),(cx-11, cy-39, 22, 16))
        # Letras no palco
        label = self._font_s.render("STAGE", True, (80, 70, 110))
        screen.blit(label, (cx - label.get_width()//2, cy + 6))

    def _draw_speaker(self, screen, x, y):
        # Caixa de som grande
        pygame.draw.rect(screen, (20, 18, 28), (x-40, y, 80, 140), border_radius=6)
        pygame.draw.rect(screen, (35, 32, 48), (x-40, y, 80, 140), 2, border_radius=6)
        # Cone do alto-falante (animado)
        pulse = int(abs(math.sin(self._anim * 8)) * 3)
        pygame.draw.circle(screen, (45, 42, 60), (x, y+50), 28+pulse)
        pygame.draw.circle(screen, (55, 52, 72), (x, y+50), 20+pulse)
        pygame.draw.circle(screen, (30, 28, 42), (x, y+50), 10)
        # Tweeter
        pygame.draw.circle(screen, (50, 48, 65), (x, y+100), 14)
        pygame.draw.circle(screen, (35, 32, 48), (x, y+100), 8)
        # Logo
        pygame.draw.rect(screen, (55, 50, 72), (x-25, y+120, 50, 12), border_radius=3)

    def _draw_screen(self, screen, x, y, w, h):
        t = self._anim
        # Moldura
        pygame.draw.rect(screen, (25, 22, 38), (x-4, y-4, w+8, h+8), border_radius=6)
        # Tela com conteúdo (ondas de equalizer)
        pygame.draw.rect(screen, (8, 6, 18), (x, y, w, h))
        # Barras do equalizer
        for bi in range(12):
            bx  = x + 6 + bi * 16
            bh2 = int(abs(math.sin(t * 3 + bi * 0.5)) * (h - 20)) + 8
            hue = (int(t * 40) + bi * 30) % 360
            c   = self._rgb(hue)
            pygame.draw.rect(screen, c, (bx, y + h - bh2 - 4, 10, bh2), border_radius=2)
        pygame.draw.rect(screen, (50, 46, 68), (x-4, y-4, w+8, h+8), 2, border_radius=6)

    def _draw_crowd(self, screen):
        t = self._anim
        for i, (cx2, cy2) in enumerate(self._crowd):
            # Pessoas simples (silhuetas)
            bob = int(math.sin(t * 3 + i * 0.7) * 4)
            # Corpo
            hue  = (i * 47) % 360
            c    = self._rgb(hue)
            c    = tuple(max(20, min(120, v)) for v in c)  # escurecer para silhueta
            pygame.draw.rect(screen, c, (cx2-8, cy2-10+bob, 16, 20), border_radius=4)
            # Cabeca
            pygame.draw.circle(screen, tuple(min(255, v+20) for v in c), (cx2, cy2-18+bob), 8)
            # Bracos levantados (animado)
            arm_up = int(abs(math.sin(t * 2 + i)) * 12)
            pygame.draw.line(screen, c, (cx2-8, cy2-4+bob), (cx2-18, cy2-14-arm_up+bob), 3)
            pygame.draw.line(screen, c, (cx2+8, cy2-4+bob), (cx2+18, cy2-14-arm_up+bob), 3)

    def _draw_player(self, screen, x, y):
        offset = [0, 8, 0, -8][self._walk_frame] if self._moving else 0
        skin=(255,210,170); body=(60,100,180); legs=(40,40,80); hair=(60,40,20); shoe=(25,25,45)
        pygame.draw.ellipse(screen,(0,0,0),(x-22,y+30,44,12))
        pygame.draw.rect(screen,legs,(x-16,y+12,13,20+offset),border_radius=4)
        pygame.draw.rect(screen,legs,(x+3, y+12,13,20-offset),border_radius=4)
        pygame.draw.rect(screen,shoe,(x-18,y+30+offset,15,8),border_radius=3)
        pygame.draw.rect(screen,shoe,(x+1, y+30-offset,15,8),border_radius=3)
        pygame.draw.rect(screen,body,(x-18,y-16,36,30),border_radius=6)
        pygame.draw.rect(screen,tuple(max(0,c-20) for c in body),(x-18,y-16,36,5),border_radius=6)
        pygame.draw.rect(screen,body,(x-26,y-14,10,22),border_radius=4)
        pygame.draw.rect(screen,body,(x+16,y-14,10,22),border_radius=4)
        pygame.draw.circle(screen,skin,(x,y-28),18)
        pygame.draw.rect(screen,hair,(x-18,y-46,36,14),border_radius=6)
        pygame.draw.circle(screen,(40,40,40),(x-6,y-28),3)
        pygame.draw.circle(screen,(40,40,40),(x+6,y-28),3)
        pygame.draw.arc(screen,(180,100,100),pygame.Rect(x-5,y-22,10,6),3.14,6.28,2)

    def _rgb(self, hue):
        hue=hue%360
        if hue<120:   r=int(255*(120-hue)/120);g=int(255*hue/120);b=0
        elif hue<240: r=0;g=int(255*(240-hue)/120);b=int(255*(hue-120)/120)
        else:         r=int(255*(hue-240)/120);g=0;b=int(255*(360-hue)/120)
        return (r,g,b)
