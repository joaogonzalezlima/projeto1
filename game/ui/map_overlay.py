import pygame
from game.constants import *

# Posicoes esquematicas no mapa (relativas ao painel 500x360)
MAP_W, MAP_H = 500, 360
PAD = 30

LOCATIONS = {
    "house": {"label_key": "map_house", "x": 0.20, "y": 0.50, "color": (80, 160, 220)},
    "plaza": {"label_key": "map_plaza", "x": 0.50, "y": 0.30, "color": (220, 180, 60)},
    "work":  {"label_key": "map_work",  "x": 0.78, "y": 0.65, "color": (180, 80, 80)},
}

class MapOverlay:
    def __init__(self, loc):
        self.loc     = loc
        self.visible = False
        self._font   = None
        self._font_s = None

    def _ensure_fonts(self):
        if self._font is None:
            self._font = pygame.font.SysFont("consolas", 28, bold=True)
            self._font_s= pygame.font.SysFont("consolas", 22, bold=True)

    def toggle(self):
        self.visible = not self.visible

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_m:
            self.toggle()

    def draw(self, screen, player_scene=None):
        if not self.visible:
            return
        self._ensure_fonts()

        # Fundo semi-transparente
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))

        # Painel do mapa
        px = (SCREEN_WIDTH  - MAP_W) // 2
        py = (SCREEN_HEIGHT - MAP_H) // 2
        pygame.draw.rect(screen, DARK_GRAY, (px, py, MAP_W, MAP_H), border_radius=12)
        pygame.draw.rect(screen, GRAY,      (px, py, MAP_W, MAP_H), 2, border_radius=12)

        # Titulo
        title = self._font.render(self.loc.get("map_title"), True, WHITE)
        screen.blit(title, (px + MAP_W//2 - title.get_width()//2, py + 10))

        # Area do mapa interno
        mx, my = px + PAD, py + 40
        mw, mh = MAP_W - PAD*2, MAP_H - 70

        # Grade simples
        for lx in range(0, mw, 50):
            pygame.draw.line(screen, (60, 60, 60), (mx+lx, my), (mx+lx, my+mh))
        for ly in range(0, mh, 50):
            pygame.draw.line(screen, (60, 60, 60), (mx, my+ly), (mx+mw, my+ly))

        # Locais
        for key, info in LOCATIONS.items():
            lx = mx + int(info["x"] * mw)
            ly = my + int(info["y"] * mh)
            pygame.draw.circle(screen, info["color"], (lx, ly), 14)
            pygame.draw.circle(screen, WHITE, (lx, ly), 14, 2)
            lbl = self._font_s.render(self.loc.get(info["label_key"]), True, WHITE)
            screen.blit(lbl, (lx - lbl.get_width()//2, ly + 18))

            # Destaque da cena atual
            if player_scene == key:
                pygame.draw.circle(screen, YELLOW, (lx, ly), 18, 3)
                you = self._font_s.render(self.loc.get("map_you"), True, YELLOW)
                screen.blit(you, (lx - you.get_width()//2, ly - 32))

        # Instrucao fechar
        close = self._font_s.render(self.loc.get("map_close"), True, LIGHT_GRAY)
        screen.blit(close, (px + MAP_W//2 - close.get_width()//2, py + MAP_H - 24))
