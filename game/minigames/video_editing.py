import pygame, random, math
from game.constants import *

KEYS_POOL = [pygame.K_q, pygame.K_w, pygame.K_e, pygame.K_r, pygame.K_t]
KEY_LABELS = {pygame.K_q: "Q", pygame.K_w: "W", pygame.K_e: "E",
              pygame.K_r: "R", pygame.K_t: "T"}
KEY_COLORS = {
    pygame.K_q: (220, 80,  80),
    pygame.K_w: (80,  180, 80),
    pygame.K_e: (80,  120, 220),
    pygame.K_r: (220, 180, 40),
    pygame.K_t: (180, 80,  220),
}

class VideoEditing:
    """Minigame de edicao de video: pressione as teclas na ordem correta."""

    SEQ_PER_VIDEO = 5    # sequencias para completar 1 video

    def __init__(self, day, loc, title_key="work_start"):
        self.loc       = loc
        self.day       = day
        self._title_key = title_key
        self.seq_len   = min(3 + day // 2, 7)   # dificuldade aumenta
        self.sequences_done = 0
        self._font     = None
        self._font_big = None
        self._font_s   = None
        self._anim     = 0.0
        self._shake    = 0.0
        self._flash    = 0.0
        self._flash_ok = False
        self._generate_sequence()

    def _ensure_fonts(self):
        if self._font is None:
            self._font    = pygame.font.SysFont("consolas", 28, bold=True)
            self._font_big= pygame.font.SysFont("consolas", 48, bold=True)
            self._font_s  = pygame.font.SysFont("consolas", 18)

    def _generate_sequence(self):
        self.sequence = [random.choice(KEYS_POOL) for _ in range(self.seq_len)]
        self.current  = 0   # posicao atual na sequencia

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return "quit"
            if event.key in KEYS_POOL:
                if event.key == self.sequence[self.current]:
                    self.current += 1
                    self._flash    = 0.3
                    self._flash_ok = True
                    if self.current >= len(self.sequence):
                        self.sequences_done += 1
                        if self.sequences_done >= self.SEQ_PER_VIDEO:
                            return "complete"
                        self._generate_sequence()
                else:
                    # Erro — reinicia sequencia
                    self._flash    = 0.4
                    self._flash_ok = False
                    self._shake    = 0.3
                    self._generate_sequence()
        return None

    def update(self, dt):
        self._anim  += dt
        self._shake  = max(0.0, self._shake  - dt)
        self._flash  = max(0.0, self._flash  - dt)

    def draw(self, screen):
        self._ensure_fonts()

        # Overlay escuro
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        screen.blit(overlay, (0, 0))

        # Painel central
        pw, ph = 780, 440
        px = (SCREEN_WIDTH  - pw) // 2
        py = (SCREEN_HEIGHT - ph) // 2

        # Shake no erro
        if self._shake > 0:
            shake_x = int(random.uniform(-6, 6))
            shake_y = int(random.uniform(-4, 4))
        else:
            shake_x = shake_y = 0

        # Flash de feedback
        if self._flash > 0:
            fc = (0, 200, 0) if self._flash_ok else (200, 0, 0)
            alpha = int(self._flash / 0.4 * 120)
            fsurf = pygame.Surface((pw, ph), pygame.SRCALPHA)
            fsurf.fill((*fc, alpha))
            screen.blit(fsurf, (px + shake_x, py + shake_y))

        pygame.draw.rect(screen, (25, 20, 40),
                         (px+shake_x, py+shake_y, pw, ph), border_radius=14)
        pygame.draw.rect(screen, PURPLE,
                         (px+shake_x, py+shake_y, pw, ph), 2, border_radius=14)

        # Titulo
        title = self._font.render(self.loc.get(self._title_key), True, WHITE)
        screen.blit(title, (px + pw//2 - title.get_width()//2 + shake_x,
                            py + 18 + shake_y))

        # Barra de progresso (sequencias)
        bar_x = px + 40 + shake_x
        bar_y = py + 60 + shake_y
        bar_w = pw - 80
        bar_h = 18
        pygame.draw.rect(screen, DARK_GRAY, (bar_x, bar_y, bar_w, bar_h), border_radius=6)
        prog = self.sequences_done / self.SEQ_PER_VIDEO
        if prog > 0:
            pygame.draw.rect(screen, GREEN,
                             (bar_x, bar_y, int(bar_w * prog), bar_h), border_radius=6)
        pygame.draw.rect(screen, GRAY, (bar_x, bar_y, bar_w, bar_h), 1, border_radius=6)
        prog_lbl = self._font_s.render(
            f"{self.loc.get('work_progress')}: {self.sequences_done}/{self.SEQ_PER_VIDEO}",
            True, WHITE)
        screen.blit(prog_lbl, (bar_x, bar_y - 22))

        # Sequencia de teclas
        key_size   = 72
        key_gap    = 16
        total_w    = len(self.sequence) * (key_size + key_gap) - key_gap
        keys_start = px + pw//2 - total_w//2 + shake_x
        keys_y     = py + 120 + shake_y

        for i, k in enumerate(self.sequence):
            kx = keys_start + i * (key_size + key_gap)
            # Estado: passado / atual / futuro
            if i < self.current:
                state = "done"
            elif i == self.current:
                state = "active"
            else:
                state = "pending"

            # Pulsar na tecla ativa
            pulse = 0
            if state == "active":
                pulse = int(math.sin(self._anim * 6) * 4)

            ksize = key_size + (pulse * 2 if state == "active" else 0)
            krect = pygame.Rect(kx - pulse, keys_y - pulse, ksize, ksize)

            if state == "done":
                bg = (40, 80, 40)
                border = GREEN
            elif state == "active":
                bg = (60, 50, 90)
                border = YELLOW
            else:
                bg = (30, 30, 50)
                border = GRAY

            pygame.draw.rect(screen, bg,     krect, border_radius=10)
            pygame.draw.rect(screen, border, krect, 3, border_radius=10)

            # Label da tecla
            label  = KEY_LABELS[k]
            color  = KEY_COLORS[k] if state != "done" else (80, 160, 80)
            lsurf  = self._font_big.render(label, True, color)
            lx     = krect.centerx - lsurf.get_width()  // 2
            ly     = krect.centery - lsurf.get_height() // 2
            screen.blit(lsurf, (lx, ly))

            # Check no completado
            if state == "done":
                check = self._font.render("✓", True, GREEN)
                screen.blit(check, (krect.right - 20, krect.top + 2))

        # Indicador da tecla atual (seta)
        if self.current < len(self.sequence):
            ax = keys_start + self.current * (key_size + key_gap) + key_size//2
            ay = keys_y + key_size + 12 + int(math.sin(self._anim * 4) * 4)
            pts = [(ax, ay+14), (ax-10, ay), (ax+10, ay)]
            pygame.draw.polygon(screen, YELLOW, pts)

        # Dica ESC
        esc = self._font_s.render(self.loc.get("esc_cancel"), True, GRAY)
        screen.blit(esc, (px + pw//2 - esc.get_width()//2 + shake_x,
                          py + ph - 28 + shake_y))

        # Mostrar teclas disponiveis embaixo
        avail_y = py + 290 + shake_y
        avail_lbl = self._font_s.render(self.loc.get("keys_label"), True, LIGHT_GRAY)
        screen.blit(avail_lbl, (px + 30 + shake_x, avail_y))
        for idx, (k, lbl) in enumerate(KEY_LABELS.items()):
            c = KEY_COLORS[k]
            ks = self._font.render(lbl, True, c)
            screen.blit(ks, (px + 120 + idx * 50 + shake_x, avail_y - 2))
