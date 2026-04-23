import pygame, random, math
from game.constants import *

KEYS_POOL  = [pygame.K_q, pygame.K_w, pygame.K_e, pygame.K_r, pygame.K_t]
KEY_LABELS = {pygame.K_q:"Q", pygame.K_w:"W", pygame.K_e:"E",
              pygame.K_r:"R", pygame.K_t:"T"}
KEY_COLORS = {
    pygame.K_q: (220, 80,  80),
    pygame.K_w: (80,  200, 80),
    pygame.K_e: (80,  140, 255),
    pygame.K_r: (240, 200, 40),
    pygame.K_t: (200, 80,  240),
}

class HomeGaming:
    """Minigame de jogar em casa: teclas aparecem grandes acima do personagem."""

    ROUNDS_TO_WIN = 4   # sequencias para terminar a sessao

    def __init__(self, player, loc):
        self.player  = player
        self.loc     = loc
        self._font_key  = None
        self._font_big  = None
        self._font_med  = None
        self._font_s    = None
        self._anim      = 0.0
        self._shake     = 0.0
        self._flash     = 0.0
        self._flash_ok  = True
        self.rounds_done = 0
        seq_len = min(3 + player.days // 3, 6)
        self._generate_sequence(seq_len)

        # Particulas de sucesso
        self._particles = []

    def _ensure_fonts(self):
        if self._font_key is None:
            self._font_key = pygame.font.SysFont("consolas", 72, bold=True)
            self._font_big = pygame.font.SysFont("consolas", 36, bold=True)
            self._font_med = pygame.font.SysFont("consolas", 22, bold=True)
            self._font_s   = pygame.font.SysFont("consolas", 17)

    def _generate_sequence(self, length=None):
        if length is None:
            length = min(3 + self.player.days // 3, 6)
        self.sequence = [random.choice(KEYS_POOL) for _ in range(length)]
        self.current  = 0

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return "quit"
            if event.key in KEYS_POOL:
                if event.key == self.sequence[self.current]:
                    self.current += 1
                    self._flash    = 0.25
                    self._flash_ok = True
                    # Particula
                    self._spawn_particles(GREEN)
                    if self.current >= len(self.sequence):
                        self.rounds_done += 1
                        if self.rounds_done >= self.ROUNDS_TO_WIN:
                            return "complete"
                        self._generate_sequence()
                else:
                    self._flash    = 0.35
                    self._flash_ok = False
                    self._shake    = 0.25
                    self._spawn_particles(RED)
                    self._generate_sequence()
        return None

    def _spawn_particles(self, color):
        cx, cy = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 80
        for _ in range(10):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(80, 220)
            self._particles.append({
                "x": cx, "y": cy,
                "vx": math.cos(angle) * speed,
                "vy": math.sin(angle) * speed - 60,
                "color": color,
                "life": random.uniform(0.4, 0.8),
                "size": random.randint(4, 10),
            })

    def update(self, dt):
        self._anim  += dt
        self._shake  = max(0.0, self._shake - dt)
        self._flash  = max(0.0, self._flash  - dt)
        for p in self._particles:
            p["x"]  += p["vx"] * dt
            p["y"]  += p["vy"] * dt
            p["vy"] += 300 * dt   # gravidade
            p["life"] -= dt
        self._particles = [p for p in self._particles if p["life"] > 0]

    def draw(self, screen):
        self._ensure_fonts()

        # Overlay semi-transparente
        ov = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 160))
        screen.blit(ov, (0, 0))

        t  = self._anim
        sx = int(random.uniform(-5, 5)) if self._shake > 0 else 0
        sy = int(random.uniform(-3, 3)) if self._shake > 0 else 0

        # Flash de feedback
        if self._flash > 0:
            fc    = (0, 200, 0) if self._flash_ok else (200, 0, 0)
            falpha= int(self._flash / 0.35 * 80)
            fsurf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            fsurf.fill((*fc, falpha))
            screen.blit(fsurf, (0, 0))

        # === PERSONAGEM SENTADO NO PC (grande, centralizado) ===
        self._draw_player_at_pc(screen, SCREEN_WIDTH//2 + sx, SCREEN_HEIGHT//2 + 80 + sy)

        # === TECLAS FLUTUANDO ACIMA DO PERSONAGEM ===
        key_size  = 90
        key_gap   = 18
        total_w   = len(self.sequence) * (key_size + key_gap) - key_gap
        keys_x    = SCREEN_WIDTH//2 - total_w//2 + sx
        keys_y    = SCREEN_HEIGHT//2 - 200 + sy

        for i, k in enumerate(self.sequence):
            kx = keys_x + i * (key_size + key_gap)

            if i < self.current:
                state = "done"
            elif i == self.current:
                state = "active"
            else:
                state = "pending"

            # Pulsacao na tecla ativa
            pulse = int(math.sin(t * 7) * 6) if state == "active" else 0
            ks    = key_size + pulse * 2
            krect = pygame.Rect(kx - pulse, keys_y - pulse, ks, ks)

            # Sombra
            pygame.draw.rect(screen, (0, 0, 0),
                             krect.move(4, 4), border_radius=14)

            # Fundo da tecla
            if state == "done":
                bg_c = (20, 60, 20); border_c = GREEN
            elif state == "active":
                bg_c = (30, 25, 50); border_c = YELLOW
            else:
                bg_c = (18, 15, 30); border_c = (60, 55, 80)

            pygame.draw.rect(screen, bg_c,     krect, border_radius=14)
            pygame.draw.rect(screen, border_c, krect, 4, border_radius=14)

            # Brilho interno na tecla ativa
            if state == "active":
                inner = pygame.Surface((ks-8, ks-8), pygame.SRCALPHA)
                inner.fill((*YELLOW, 20))
                screen.blit(inner, (krect.x+4, krect.y+4))

            # Label da tecla
            color = KEY_COLORS[k] if state != "done" else (60, 180, 60)
            lbl   = self._font_key.render(KEY_LABELS[k], True, color)
            lx    = krect.centerx - lbl.get_width()  // 2
            ly    = krect.centery - lbl.get_height() // 2
            screen.blit(lbl, (lx, ly))

            # Check no completo
            if state == "done":
                ck = self._font_med.render("✓", True, GREEN)
                screen.blit(ck, (krect.right - 22, krect.top + 4))

        # Seta apontando para a tecla atual
        if self.current < len(self.sequence):
            ax = keys_x + self.current * (key_size + key_gap) + key_size//2 + sx
            ay = keys_y + key_size + 14 + int(math.sin(t * 5) * 5) + sy
            pts = [(ax, ay+16), (ax-12, ay), (ax+12, ay)]
            pygame.draw.polygon(screen, YELLOW, pts)

        # === BARRA DE PROGRESSO (rounds) ===
        bw    = 500
        bx2   = SCREEN_WIDTH//2 - bw//2 + sx
        by2   = SCREEN_HEIGHT - 100 + sy
        label = self._font_med.render(
            f"{self.loc.get('session_label')} {self.rounds_done}/{self.ROUNDS_TO_WIN}", True, WHITE)
        screen.blit(label, (SCREEN_WIDTH//2 - label.get_width()//2 + sx, by2 - 26))
        pygame.draw.rect(screen, (30, 25, 45), (bx2, by2, bw, 20), border_radius=8)
        prog = self.rounds_done / self.ROUNDS_TO_WIN
        if prog > 0:
            bar_c = self._rgb_color(int(t * 60))
            pygame.draw.rect(screen, bar_c,
                             (bx2, by2, int(bw * prog), 20), border_radius=8)
        pygame.draw.rect(screen, (70, 60, 100), (bx2, by2, bw, 20), 2, border_radius=8)

        # === PARTICULAS ===
        for p in self._particles:
            alpha = max(0, min(255, int(p["life"] / 0.8 * 255)))
            s = pygame.Surface((p["size"]*2, p["size"]*2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*p["color"], alpha),
                               (p["size"], p["size"]), p["size"])
            screen.blit(s, (int(p["x"]) - p["size"], int(p["y"]) - p["size"]))

        # ESC
        esc = self._font_s.render("[ESC] Cancelar", True, (80, 75, 100))
        screen.blit(esc, (SCREEN_WIDTH//2 - esc.get_width()//2 + sx,
                          SCREEN_HEIGHT - 32 + sy))

    def _draw_player_at_pc(self, screen, cx, cy):
        """Personagem grande sentado na cadeira em frente ao PC."""
        t = self._anim
        p = self.player

        # Monitor
        mon_x, mon_y = cx - 120, cy - 200
        mw, mh = 160, 110
        pygame.draw.rect(screen, (20, 20, 30), (mon_x, mon_y, mw, mh), border_radius=8)
        pygame.draw.rect(screen, (8, 15, 40),  (mon_x+5, mon_y+5, mw-10, mh-10))
        # Tela com efeito de jogo
        for row in range(4):
            for col in range(6):
                c = KEY_COLORS[random.Random(int(t*2)+row*10+col).choice(KEYS_POOL)]
                if random.Random(int(t*3)+row+col).random() > 0.6:
                    pygame.draw.rect(screen, c,
                                     (mon_x+8+col*22, mon_y+8+row*22, 18, 18),
                                     border_radius=3)
        # Borda RGB no monitor
        pygame.draw.rect(screen, self._rgb_color(int(t*60)),
                         (mon_x, mon_y, mw, mh), 3, border_radius=8)
        # Suporte
        pygame.draw.rect(screen, (20,20,30), (mon_x+mw//2-8, mon_y+mh, 16, 10))
        pygame.draw.rect(screen, (20,20,30), (mon_x+mw//2-24, mon_y+mh+10, 48, 6), border_radius=3)

        # Mesa
        pygame.draw.rect(screen, (55, 40, 22), (cx-160, cy-80, 320, 22), border_radius=4)
        pygame.draw.rect(screen, (70, 52, 30), (cx-160, cy-80, 320, 8),  border_radius=4)
        # Teclado
        kb_c = (18, 16, 26) if p.computer == "new" else (50,45,40)
        pygame.draw.rect(screen, kb_c, (cx-90, cy-62, 180, 18), border_radius=3)
        for ki in range(12):
            kc = self._rgb_color(int(t*60)+ki*30) if p.computer=="new" else (80,75,70)
            pygame.draw.rect(screen, kc, (cx-87+ki*14, cy-60, 12, 13), border_radius=2)

        # Cadeira
        ch_c = (15,15,25) if p.chair == "new" else (40,28,16)
        pygame.draw.rect(screen, ch_c, (cx-50, cy-58, 100, 18), border_radius=6)
        pygame.draw.rect(screen, ch_c, (cx-42, cy-110, 84, 54), border_radius=8)

        # PERSONAGEM SENTADO
        px2, py2 = cx, cy - 80

        skin = (255, 210, 170); body = (25, 22, 40)
        legs = (20, 18, 32);    hair = (30, 20, 10)
        shoe = (15, 12, 20)

        # Pernas dobradas (sentado)
        pygame.draw.rect(screen, legs, (px2-30, py2+10, 24, 12), border_radius=4)
        pygame.draw.rect(screen, legs, (px2+6,  py2+10, 24, 12), border_radius=4)
        pygame.draw.rect(screen, shoe, (px2-34, py2+20, 20, 10), border_radius=3)
        pygame.draw.rect(screen, shoe, (px2+14, py2+20, 20, 10), border_radius=3)

        # Corpo
        pygame.draw.rect(screen, body, (px2-28, py2-26, 56, 38), border_radius=8)
        pygame.draw.rect(screen, self._rgb_color(int(t*60+180)),
                         (px2-28, py2-26, 56, 7), border_radius=8)

        # Bracos (digitando — inclinados para frente)
        pygame.draw.rect(screen, body, (px2-42, py2-18, 16, 28), border_radius=5)
        pygame.draw.rect(screen, body, (px2+26, py2-18, 16, 28), border_radius=5)
        # Maos no teclado
        pygame.draw.ellipse(screen, skin, (px2-46, py2+6, 18, 12))
        pygame.draw.ellipse(screen, skin, (px2+28, py2+6, 18, 12))

        # Pescoco
        pygame.draw.rect(screen, skin, (px2-10, py2-38, 20, 14))

        # Cabeca (levemente inclinada para o monitor)
        pygame.draw.circle(screen, skin, (px2-6, py2-52), 26)

        # Cabelo
        pygame.draw.rect(screen, hair, (px2-32, py2-78, 52, 20), border_radius=8)
        pygame.draw.rect(screen, hair, (px2-32, py2-78, 14, 30), border_radius=5)

        # Fone gamer
        pygame.draw.arc(screen, (20,18,28),
                        pygame.Rect(px2-38, py2-80, 64, 40), 3.14, 6.28, 5)
        pygame.draw.circle(screen, (20,18,28), (px2-38, py2-62), 10)
        pygame.draw.circle(screen, (20,18,28), (px2+24, py2-62), 10)
        pygame.draw.circle(screen, self._rgb_color(int(t*80)), (px2-38, py2-62), 5)
        pygame.draw.circle(screen, self._rgb_color(int(t*80)+120), (px2+24, py2-62), 5)

        # Olhos olhando para o monitor
        pygame.draw.circle(screen, (30,25,40), (px2-14, py2-52), 4)
        pygame.draw.circle(screen, (30,25,40), (px2+2,  py2-52), 4)
        pygame.draw.circle(screen, WHITE,      (px2-12, py2-54), 2)
        pygame.draw.circle(screen, WHITE,      (px2+4,  py2-54), 2)

        # Expressao de concentracao (sobrancelha franzida)
        pygame.draw.rect(screen, hair, (px2-20, py2-64, 12, 4), border_radius=2)
        pygame.draw.rect(screen, hair, (px2-4,  py2-62, 12, 4), border_radius=2)

    def _rgb_color(self, hue):
        hue = hue % 360
        if hue < 120:
            r = int(255*(120-hue)/120); g = int(255*hue/120); b = 0
        elif hue < 240:
            r = 0; g = int(255*(240-hue)/120); b = int(255*(hue-120)/120)
        else:
            r = int(255*(hue-240)/120); g = 0; b = int(255*(360-hue)/120)
        return (r, g, b)
