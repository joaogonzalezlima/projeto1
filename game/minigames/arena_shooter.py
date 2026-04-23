import pygame, math, random
from game.constants import *

TARGETS_TO_WIN  = 10
TIME_LIMIT      = 35.0   # segundos

TARGET_COLORS = [
    (220,  80,  80),
    ( 80, 200,  80),
    ( 80, 130, 230),
    (230, 190,  40),
    (190,  80, 230),
    (230, 130,  40),
]


class ArenaShooter:
    """Minigame de tiro: mire com o MOUSE, clique com o BOTAO ESQUERDO nos NPCs."""

    def __init__(self, loc):
        self.loc          = loc
        self._font        = None
        self._font_big    = None
        self._font_s      = None
        self._font_xs     = None
        self._anim        = 0.0

        self.hits         = 0
        self._time_left   = TIME_LIMIT
        self._state       = "playing"   # "playing" | "won" | "failed"

        # Mira segue o mouse
        mx, my = pygame.mouse.get_pos()
        self.cx = float(mx)
        self.cy = float(my)
        pygame.mouse.set_visible(False)   # esconde o cursor padrao

        # Alvos ativos: lista de dicts
        self._targets       = []
        self._spawn_timer   = 0.0
        self._spawn_interval= 1.1

        # Particulas de impacto
        self._particles = []

        # Flash ao acertar/errar
        self._flash     = 0.0
        self._flash_hit = True

        # Inicia com alguns alvos
        for _ in range(3):
            self._spawn_target()

    # ------------------------------------------------------------------
    def _ensure_fonts(self):
        if self._font is None:
            self._font     = pygame.font.SysFont("consolas", 20, bold=True)
            self._font_big = pygame.font.SysFont("consolas", 46, bold=True)
            self._font_s   = pygame.font.SysFont("consolas", 15)
            self._font_xs  = pygame.font.SysFont("consolas", 13)

    def _spawn_target(self):
        # Apenas na quadra (piso verde), nao nas arquibancadas
        FLOOR_Y = 415
        self._targets.append({
            "x":           random.randint(60, SCREEN_WIDTH  - 60),
            "y":           random.randint(FLOOR_Y, SCREEN_HEIGHT - 80),
            "life":        2.6 + random.uniform(0, 1.2),
            "max_life":    2.6 + random.uniform(0, 1.2),
            "color":       random.choice(TARGET_COLORS),
            "appear":      0.0,   # 0→1 animacao de surgimento
            "hit":         False,
            "hit_timer":   0.0,
        })

    # ------------------------------------------------------------------
    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            pygame.mouse.set_visible(True)
            if self._state == "playing":
                return "quit"
            elif self._state == "won":
                return "complete"
            else:
                return "failed"
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self._state == "playing":
            self._shoot()
        return None

    def _shoot(self):
        hit_any = False
        for tgt in self._targets:
            if tgt["hit"]:
                continue
            dist = math.hypot(self.cx - tgt["x"], self.cy - tgt["y"])
            if dist < 38:
                tgt["hit"]       = True
                tgt["hit_timer"] = 0.45
                self.hits       += 1
                self._flash      = 0.18
                self._flash_hit  = True
                # Particulas coloridas
                for _ in range(14):
                    ang   = random.uniform(0, math.pi * 2)
                    speed = random.uniform(90, 220)
                    self._particles.append({
                        "x": tgt["x"], "y": tgt["y"],
                        "vx": math.cos(ang) * speed,
                        "vy": math.sin(ang) * speed,
                        "life": 0.55, "max_life": 0.55,
                        "color": tgt["color"],
                        "size":  random.randint(4, 11),
                    })
                hit_any = True
                break

        if not hit_any:
            self._flash     = 0.10
            self._flash_hit = False
            # Partícula de erro
            self._particles.append({
                "x": self.cx, "y": self.cy,
                "vx": random.uniform(-30, 30), "vy": -50,
                "life": 0.28, "max_life": 0.28,
                "color": (200, 200, 200), "size": 5,
            })

        if self.hits >= TARGETS_TO_WIN:
            self._state = "won"

    # ------------------------------------------------------------------
    def update(self, dt):
        self._anim += dt

        if self._state != "playing":
            return

        # Timer
        self._time_left -= dt
        if self._time_left <= 0:
            self._time_left = 0
            self._state = "failed"
            return

        # Mira segue o mouse diretamente
        mx, my = pygame.mouse.get_pos()
        self.cx = float(mx)
        self.cy = float(my)

        # Spawn alvos
        self._spawn_timer += dt
        if self._spawn_timer >= self._spawn_interval and len(self._targets) < 6:
            self._spawn_target()
            self._spawn_timer    = 0.0
            self._spawn_interval = max(0.55, self._spawn_interval - 0.04)

        # Atualiza alvos
        for tgt in self._targets[:]:
            tgt["appear"] = min(1.0, tgt["appear"] + dt * 5)
            if tgt["hit"]:
                tgt["hit_timer"] -= dt
                if tgt["hit_timer"] <= 0:
                    self._targets.remove(tgt)
            else:
                tgt["life"] -= dt
                if tgt["life"] <= 0:
                    self._targets.remove(tgt)

        # Particulas
        for p in self._particles[:]:
            p["life"] -= dt
            p["x"]    += p["vx"] * dt
            p["y"]    += p["vy"] * dt
            p["vy"]   += 260 * dt  # gravidade
            if p["life"] <= 0:
                self._particles.remove(p)

        # Flash decay
        self._flash = max(0.0, self._flash - dt * 4)

    # ------------------------------------------------------------------
    def draw(self, screen):
        self._ensure_fonts()
        t = self._anim

        # ══════════════════════════════════════════════════════════════
        # FUNDO TEMATICO — ARENA DE ESPORTS
        # ══════════════════════════════════════════════════════════════
        self._draw_bg(screen, t)

        # Flash
        if self._flash > 0:
            fa = int(self._flash / 0.18 * 90)
            fc = (0, 255, 80) if self._flash_hit else (255, 50, 50)
            fs = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            fs.fill((*fc, min(90, fa)))
            screen.blit(fs, (0, 0))

        # Alvos
        for tgt in self._targets:
            ax, ay = int(tgt["x"]), int(tgt["y"])
            ap     = tgt["appear"]
            col    = tgt["color"]

            if tgt["hit"]:
                # Anel de explosao
                ratio = 1.0 - tgt["hit_timer"] / 0.45
                r_exp = int(35 + ratio * 30)
                al_exp = int(tgt["hit_timer"] / 0.45 * 220)
                exp_s = pygame.Surface((r_exp*2+4, r_exp*2+4), pygame.SRCALPHA)
                pygame.draw.circle(exp_s, (*col, al_exp), (r_exp+2, r_exp+2), r_exp, 4)
                screen.blit(exp_s, (ax - r_exp - 2, ay - r_exp - 2))
                # X de acerto
                pygame.draw.line(screen, WHITE, (ax-10, ay-10), (ax+10, ay+10), 3)
                pygame.draw.line(screen, WHITE, (ax+10, ay-10), (ax-10, ay+10), 3)
            else:
                # Alvo surgindo (scale)
                scale  = ap
                r_out  = max(1, int(36 * scale))
                r_mid  = max(1, int(20 * scale))
                r_in   = max(1, int(8  * scale))
                pulse  = math.sin(t * 5 + ax * 0.05) * 3
                r_out  = max(1, r_out + int(pulse * scale))

                # Anel externo (pisca quando prestes a desaparecer)
                life_frac = tgt["life"] / tgt["max_life"]
                if life_frac < 0.3:
                    blink = int(t * 8) % 2 == 0
                    col   = col if blink else (255, 255, 255)

                pygame.draw.circle(screen, col, (ax, ay), r_out, 3)
                pygame.draw.circle(screen, WHITE, (ax, ay), r_mid, 2)
                pygame.draw.circle(screen, col, (ax, ay), r_in)

                # Silhueta do NPC dentro do alvo
                if scale > 0.7:
                    sc = tuple(min(255, v + 60) for v in col)
                    pygame.draw.circle(screen, sc, (ax, ay - 12), 8)   # cabeca
                    pygame.draw.rect(screen, sc, (ax - 6, ay - 3, 12, 14), border_radius=3)  # corpo

                # Barra de tempo do alvo (arco)
                if scale > 0.5:
                    arc_angle = life_frac * math.pi * 2
                    arc_rect  = pygame.Rect(ax - r_out - 6, ay - r_out - 6,
                                           (r_out + 6) * 2, (r_out + 6) * 2)
                    try:
                        pygame.draw.arc(screen, (255, 200, 40),
                                        arc_rect, -math.pi / 2,
                                        -math.pi / 2 + arc_angle, 3)
                    except Exception:
                        pass

        # Particulas
        for p in self._particles:
            ratio = p["life"] / p["max_life"]
            al    = int(ratio * 255)
            sz    = max(1, int(p["size"] * ratio))
            ps    = pygame.Surface((sz * 2, sz * 2), pygame.SRCALPHA)
            pygame.draw.circle(ps, (*p["color"], al), (sz, sz), sz)
            screen.blit(ps, (int(p["x"]) - sz, int(p["y"]) - sz))

        # ── MIRA ──────────────────────────────────────────────────────
        cx, cy    = int(self.cx), int(self.cy)
        cross_c   = (255, 60, 60) if (self._flash > 0 and not self._flash_hit) else (80, 255, 100)
        # Linhas da mira
        pygame.draw.line(screen, cross_c, (cx - 22, cy), (cx - 7,  cy), 2)
        pygame.draw.line(screen, cross_c, (cx +  7, cy), (cx + 22, cy), 2)
        pygame.draw.line(screen, cross_c, (cx, cy - 22), (cx, cy -  7), 2)
        pygame.draw.line(screen, cross_c, (cx, cy +  7), (cx, cy + 22), 2)
        # Circulo da mira
        pygame.draw.circle(screen, cross_c, (cx, cy),  9, 2)
        pygame.draw.circle(screen, cross_c, (cx, cy),  2)
        # Ponto de pulsacao
        pulse_r = int(abs(math.sin(t * 6)) * 3)
        if pulse_r > 0:
            pygame.draw.circle(screen, (*cross_c, 120),
                               (cx, cy), 9 + pulse_r, 1)

        # ── HUD ───────────────────────────────────────────────────────
        # Titulo
        ttl = self._font.render("CAMPEONATO — ABATA OS NPCS", True, (200, 200, 255))
        screen.blit(ttl, (SCREEN_WIDTH // 2 - ttl.get_width() // 2, 18))

        # Barra de tempo
        tf   = self._time_left / TIME_LIMIT
        tc   = (255, 55, 55) if tf < 0.3 else (255, 200, 40) if tf < 0.6 else (55, 220, 80)
        pygame.draw.rect(screen, (25, 22, 40), (20, 50, SCREEN_WIDTH - 40, 12), border_radius=5)
        pygame.draw.rect(screen, tc,
                         (20, 50, int((SCREEN_WIDTH - 40) * tf), 12), border_radius=5)
        t_lbl = self._font_s.render(f"{self._time_left:.1f}s", True, tc)
        screen.blit(t_lbl, (SCREEN_WIDTH - t_lbl.get_width() - 22, 48))

        # Barra de progresso (acertos)
        pf   = self.hits / TARGETS_TO_WIN
        pygame.draw.rect(screen, (25, 22, 40), (20, 68, SCREEN_WIDTH - 40, 10), border_radius=4)
        pygame.draw.rect(screen, (80, 200, 80),
                         (20, 68, int((SCREEN_WIDTH - 40) * pf), 10), border_radius=4)
        h_lbl = self._font_s.render(f"Acertos: {self.hits}/{TARGETS_TO_WIN}", True, WHITE)
        screen.blit(h_lbl, (22, 82))

        # Dica de controles
        hint = self._font_xs.render(
            "[MOUSE] Mirar   [CLIQUE ESQUERDO] Atirar   [ESC] Sair", True, (110, 100, 150))
        screen.blit(hint, (SCREEN_WIDTH // 2 - hint.get_width() // 2, SCREEN_HEIGHT - 26))

        # Tela de resultado
        if self._state == "won":
            self._draw_result(screen, True)
        elif self._state == "failed":
            self._draw_result(screen, False)

    # ------------------------------------------------------------------
    def _rgb(self, hue):
        hue = hue % 360
        if hue < 120:   r = int(255*(120-hue)/120); g = int(255*hue/120);     b = 0
        elif hue < 240: r = 0;  g = int(255*(240-hue)/120); b = int(255*(hue-120)/120)
        else:           r = int(255*(hue-240)/120); g = 0; b = int(255*(360-hue)/120)
        return (r, g, b)

    def _draw_bg(self, screen, t):
        """Fundo tematico: arena de eSports com arquibancadas, telao e luzes."""

        # ── CEU / TETO ESCURO ─────────────────────────────────────────
        screen.fill((4, 2, 10))
        for i in range(SCREEN_HEIGHT):
            frac = i / SCREEN_HEIGHT
            r = int(4  + frac * 10)
            g = int(2  + frac *  6)
            b = int(10 + frac * 20)
            pygame.draw.line(screen, (r, g, b), (0, i), (SCREEN_WIDTH, i))

        # ── TRELICAS DO TETO ──────────────────────────────────────────
        pygame.draw.rect(screen, (28, 24, 42), (0, 0, SCREEN_WIDTH, 18))
        for tx in range(60, SCREEN_WIDTH, 110):
            pygame.draw.rect(screen, (32, 28, 48), (tx - 3, 0, 6, 60), border_radius=2)
            hue  = (tx // 3 + int(t * 40)) % 360
            c    = self._rgb(hue)
            bright = 0.4 + abs(math.sin(t * 1.8 + tx * 0.03)) * 0.6
            cc   = tuple(int(v * bright) for v in c)
            # Cone de luz
            cone = pygame.Surface((120, SCREEN_HEIGHT), pygame.SRCALPHA)
            for r2 in range(60, 0, -8):
                alpha = int((60 - r2) / 60 * 50)
                pygame.draw.ellipse(cone, (*cc, alpha), (60 - r2, 0, r2 * 2, SCREEN_HEIGHT))
            screen.blit(cone, (tx - 60, 18))
            pygame.draw.circle(screen, cc, (tx, 22), 7)

        # ── ARQUIBANCADAS TRASEIRAS ───────────────────────────────────
        # Parede de fundo
        pygame.draw.rect(screen, (14, 10, 24), (0, 60, SCREEN_WIDTH, 340))
        # Fileiras de degraus
        random.seed(77)
        spec_colors = [(random.randint(80,255), random.randint(50,200), random.randint(50,220))
                       for _ in range(600)]
        rows = 8
        row_h = 38
        for row in range(rows):
            ry  = 65 + row * row_h
            c   = (18, 14, 30) if row % 2 == 0 else (15, 11, 26)
            pygame.draw.rect(screen, c, (0, ry, SCREEN_WIDTH, row_h))
            pygame.draw.line(screen, (30, 24, 48), (0, ry), (SCREEN_WIDTH, ry), 1)
            n   = 50 + row * 2
            sp  = SCREEN_WIDTH / n
            for col in range(n):
                sx2  = int(col * sp + sp / 2)
                sy2  = ry + row_h // 2 - 2
                cidx = (row * 52 + col) % len(spec_colors)
                sc   = spec_colors[cidx]
                wave = int(math.sin(t * 2.5 + col * 0.28 + row * 0.6) * 2)
                sz   = max(2, 4 - row // 3)
                pygame.draw.circle(screen, sc, (sx2, sy2 - 3 + wave), sz)
                pygame.draw.rect(screen, tuple(max(0,v-35) for v in sc),
                                 (sx2 - sz + 1, sy2 + wave, sz*2-1, sz+4), border_radius=1)

        # ── TELAO LED CENTRAL ─────────────────────────────────────────
        sw, sh = 420, 180
        sx = SCREEN_WIDTH // 2 - sw // 2
        sy = 68
        # Suportes
        for spx in [sx + sw//4, sx + 3*sw//4]:
            pygame.draw.rect(screen, (22, 18, 35), (spx - 3, sy - 22, 6, 26))
        # Moldura
        pygame.draw.rect(screen, (16, 12, 28), (sx - 10, sy - 8, sw + 20, sh + 14), border_radius=8)
        # Tela
        pygame.draw.rect(screen, (6, 4, 16), (sx, sy, sw, sh))
        # Conteudo: ceu animado
        for row2 in range(sh // 10 + 1):
            hue2 = (int(t * 18) + row2 * 22) % 360
            cr2  = self._rgb(hue2)
            pygame.draw.rect(screen, tuple(v//7 for v in cr2), (sx, sy + row2*10, sw, 10))
        # Silhuetas de jogadores no telao
        for j in range(6):
            px3 = sx + int((math.sin(t*0.9+j*0.7)*0.44+0.5)*(sw-20))+10
            py3 = sy + int(abs(math.sin(t*0.6+j*1.1))*(sh-35))+18
            hue3= (j*60 + int(t*55)) % 360
            c3  = self._rgb(hue3)
            pygame.draw.circle(screen, c3, (px3, py3), 5)
            pygame.draw.rect(screen, tuple(v//2 for v in c3), (px3-3, py3+5, 6, 9), border_radius=1)
        # Placar no telao
        pygame.draw.rect(screen, (0,0,0), (sx, sy, sw, 22))
        lbl_t = self._font_xs.render("CAMPEONATO MUNDIAL DE GAMES  —  AO VIVO", True, (255,200,40))
        screen.blit(lbl_t, (sx + sw//2 - lbl_t.get_width()//2, sy + 4))
        # Moldura neon animada
        hb = int(t*55) % 360
        pygame.draw.rect(screen, self._rgb(hb),
                         (sx-10, sy-8, sw+20, sh+14), 3, border_radius=8)
        # Reflexo
        ref = pygame.Surface((sw, 5), pygame.SRCALPHA)
        ref.fill((255,255,255,30))
        screen.blit(ref, (sx, sy))

        # ── ARQUIBANCADAS LATERAIS ────────────────────────────────────
        for side in ("left", "right"):
            x1, x2 = (0, 155) if side == "left" else (1125, SCREEN_WIDTH)
            w2 = x2 - x1
            pygame.draw.rect(screen, (12, 8, 22), (x1, 60, w2, 340))
            for row in range(9):
                ry2 = 65 + row * 35
                c2  = (16, 12, 28) if row%2==0 else (13, 9, 23)
                pygame.draw.rect(screen, c2, (x1, ry2, w2, 35))
                pygame.draw.line(screen, (28, 22, 44), (x1, ry2+35), (x2, ry2+35), 1)
                n2 = max(2, w2//18)
                sp2= w2 / n2
                for col in range(n2):
                    sx3  = int(x1 + col*sp2 + sp2/2)
                    sy3  = ry2 + 17
                    cidx2= (200 + row*10 + col + (300 if side=="right" else 0)) % len(spec_colors)
                    sc2  = spec_colors[cidx2]
                    wv2  = int(math.sin(t*2.5+col*0.6+row*0.9)*2)
                    pygame.draw.circle(screen, sc2, (sx3, sy3-2+wv2), 3)
                    pygame.draw.rect(screen, tuple(max(0,v-40) for v in sc2),
                                     (sx3-2, sy3+wv2, 5, 5), border_radius=1)

        # ── PISO DA ARENA ─────────────────────────────────────────────
        floor_y = 400
        pygame.draw.rect(screen, (10, 32, 14), (0, floor_y, SCREEN_WIDTH, SCREEN_HEIGHT - floor_y))
        # Hexagonos
        for row in range(10):
            for col in range(22):
                fx = col * 60 + (30 if row%2 else 0) - 10
                fy = floor_y + row * 26
                c2  = (12, 36, 16) if (row+col)%2==0 else (14, 40, 18)
                pygame.draw.rect(screen, c2, (fx, fy, 58, 24), border_radius=3)
        # Linhas de campo
        cx2 = SCREEN_WIDTH // 2
        pygame.draw.line(screen, (20, 130, 45), (cx2, floor_y), (cx2, SCREEN_HEIGHT), 2)
        pygame.draw.circle(screen, (20, 130, 45), (cx2, floor_y + 160), 90, 2)
        pygame.draw.rect(screen, (20, 130, 45), (0, floor_y, SCREEN_WIDTH, SCREEN_HEIGHT-floor_y), 3)

        # ── SEPARADOR PISO / ARQUIBANCADA ─────────────────────────────
        pygame.draw.rect(screen, (40, 32, 65), (0, floor_y - 10, SCREEN_WIDTH, 12))
        hue_sep = int(t * 50) % 360
        pygame.draw.rect(screen, self._rgb(hue_sep), (0, floor_y - 10, SCREEN_WIDTH, 3))

        # ── LETREIRO "SHOOT ZONE" ─────────────────────────────────────
        zone_lbl = self._font.render("★  ZONA DE TIRO  ★", True,
                                     self._rgb((int(t*60))%360))
        screen.blit(zone_lbl, (cx2 - zone_lbl.get_width()//2, floor_y - 32))

        # ── LUZES DECORATIVAS NAS LATERAIS (substituindo alvos confusos) ──
        for i, wx in enumerate([60, 200, 1080, 1220]):
            wy   = 200 + i * 40
            hue4 = (i * 90 + int(t * 30)) % 360
            c4   = self._rgb(hue4)
            # Apenas um ponto de luz pequeno, sem parecer alvo
            glow = pygame.Surface((20, 20), pygame.SRCALPHA)
            pygame.draw.circle(glow, (*c4, 120), (10, 10), 8)
            screen.blit(glow, (wx - 10, wy - 10))
            pygame.draw.circle(screen, c4, (wx, wy), 4)

    def _draw_result(self, screen, won):
        ov = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 170))
        screen.blit(ov, (0, 0))

        if won:
            msg = self._font_big.render("CAMPEONATO VENCIDO!", True, (60, 255, 80))
            sub = self._font.render("+500 seguidores ganhos!", True, (180, 255, 180))
        else:
            msg = self._font_big.render("TEMPO ESGOTADO!", True, (255, 60, 60))
            sub = self._font.render(f"Acertos: {self.hits} / {TARGETS_TO_WIN}", True, (255, 180, 180))

        mx = SCREEN_WIDTH  // 2 - msg.get_width() // 2
        my = SCREEN_HEIGHT // 2 - 55
        screen.blit(msg, (mx, my))
        screen.blit(sub, (SCREEN_WIDTH // 2 - sub.get_width() // 2, my + 62))

        esc_hint = self._font_s.render("[ESC] Fechar", True, (160, 150, 200))
        screen.blit(esc_hint, (SCREEN_WIDTH // 2 - esc_hint.get_width() // 2, my + 110))
