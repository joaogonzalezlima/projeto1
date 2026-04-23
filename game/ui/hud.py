import pygame
from game.constants import *

BAR_W  = 160
BAR_H  = 18
MARGIN = 12

class HUD:
    def __init__(self, player, loc):
        self.player = player
        self.loc    = loc
        self._font_big   = None
        self._font_small = None

    def _ensure_fonts(self):
        if self._font_big is None:
            self._font_big   = pygame.font.SysFont("consolas", 22, bold=True)
            self._font_small = pygame.font.SysFont("consolas", 16)

    def draw(self, screen):
        self._ensure_fonts()
        p = self.player

        # --- Dinheiro (topo esquerdo) ---
        money_txt = self._font_big.render(f"$ {p.money}", True, COLOR_MONEY)
        screen.blit(money_txt, (MARGIN, MARGIN))

        # --- Dia (topo direito) ---
        day_txt = self._font_big.render(
            f"{self.loc.get('hud_day')} {p.days}", True, COLOR_DAY)
        screen.blit(day_txt, (SCREEN_WIDTH - day_txt.get_width() - MARGIN, MARGIN))

        # --- Barras (fome e vida) no canto inferior esquerdo ---
        base_y = SCREEN_HEIGHT - MARGIN - (BAR_H + 4) * 2 - 20
        self._draw_bar(screen, MARGIN, base_y,
                       self.loc.get("hud_hunger"), p.hunger, COLOR_HUNGER_BAR)
        self._draw_bar(screen, MARGIN, base_y + BAR_H + 8,
                       self.loc.get("hud_health"), p.health, COLOR_HEALTH_BAR)

    def _draw_bar(self, screen, x, y, label, value, color):
        # Label
        lbl = self._font_small.render(label, True, WHITE)
        screen.blit(lbl, (x, y - 2))
        bx = x + 70
        # Fundo
        pygame.draw.rect(screen, DARK_GRAY, (bx, y, BAR_W, BAR_H), border_radius=4)
        # Preenchimento
        fill = int(BAR_W * max(0, min(100, value)) / 100)
        if fill > 0:
            pygame.draw.rect(screen, color, (bx, y, fill, BAR_H), border_radius=4)
        # Borda
        pygame.draw.rect(screen, GRAY, (bx, y, BAR_W, BAR_H), 1, border_radius=4)
        # Numero
        num = self._font_small.render(f"{value}", True, WHITE)
        screen.blit(num, (bx + BAR_W + 6, y))
