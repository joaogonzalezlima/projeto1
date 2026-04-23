import pygame
from game.constants import *

class Dialog:
    """Caixa de notificacao/mensagem que some apos alguns segundos."""

    def __init__(self):
        self._font  = None
        self.messages = []   # lista de {text, timer}
        self.MAX_MESSAGES = 4
        self.DURATION     = 3.0   # segundos

    def _ensure_fonts(self):
        if self._font is None:
            self._font = pygame.font.SysFont("consolas", 18, bold=True)

    def show(self, text):
        self._ensure_fonts()
        self.messages.append({"text": text, "timer": self.DURATION})
        if len(self.messages) > self.MAX_MESSAGES:
            self.messages.pop(0)

    def update(self, dt):
        # Decrementa PRIMEIRO, depois filtra — evita timer negativo no draw
        for m in self.messages:
            m["timer"] -= dt
        self.messages = [m for m in self.messages if m["timer"] > 0]

    def draw(self, screen):
        self._ensure_fonts()
        if not self.messages:
            return
        pad  = 10
        bx   = SCREEN_WIDTH // 2
        base = SCREEN_HEIGHT - 120
        for i, m in enumerate(reversed(self.messages)):
            # Clamp garante que alpha nunca sai do range 0-1
            alpha = max(0.0, min(1.0, m["timer"] / 0.5))
            surf  = self._font.render(m["text"], True, WHITE)
            w, h  = surf.get_size()
            rx    = bx - w // 2 - pad
            ry    = base - i * (h + 8) - pad
            bg    = pygame.Surface((w + pad*2, h + pad), pygame.SRCALPHA)
            bg.fill((0, 0, 0, max(0, min(255, int(180 * alpha)))))
            screen.blit(bg, (rx, ry))
            surf.set_alpha(max(0, min(255, int(255 * alpha))))
            screen.blit(surf, (rx + pad, ry + pad // 2))
