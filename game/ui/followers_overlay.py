import pygame, math
from game.constants import *

# Marcos de seguidores com titulo
MILESTONES = [
    (0,      "Iniciante"),
    (500,    "Nano Creator"),
    (1000,   "Micro Creator"),
    (5000,   "Criador em Alta"),
    (10000,  "Influencer"),
    (50000,  "Grande Criador"),
    (100000, "Estrela do Web"),
    (500000,  "Viral"),
    (1000000, "Lendario"),
    (2500000, "Sureal"),
]

def get_title(followers):
    title = MILESTONES[0][1]
    for threshold, name in MILESTONES:
        if followers >= threshold:
            title = name
    return title

def next_milestone(followers):
    for threshold, name in MILESTONES:
        if followers < threshold:
            return threshold, name
    return None, None

class FollowersOverlay:
    def __init__(self, player, loc):
        self.player  = player
        self.loc     = loc
        self.visible = False
        self._font_title = None
        self._font_big   = None
        self._font_med   = None
        self._font_s     = None
        self._anim       = 0.0

    def _ensure_fonts(self):
        if self._font_title is None:
            self._font_title = pygame.font.SysFont("consolas", 32, bold=True)
            self._font_big   = pygame.font.SysFont("consolas", 52, bold=True)
            self._font_med   = pygame.font.SysFont("consolas", 22, bold=True)
            self._font_s     = pygame.font.SysFont("consolas", 17)

    def toggle(self):
        self.visible = not self.visible

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_j:
                self.toggle()

    def update(self, dt):
        if self.visible:
            self._anim += dt

    def draw(self, screen):
        if not self.visible:
            return
        self._ensure_fonts()
        p = self.player

        # Fundo escuro
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        screen.blit(overlay, (0, 0))

        # Painel central
        pw, ph = 640, 460
        px = (SCREEN_WIDTH  - pw) // 2
        py = (SCREEN_HEIGHT - ph) // 2

        pygame.draw.rect(screen, (15, 12, 25), (px, py, pw, ph), border_radius=16)
        # Borda com gradiente RGB animado
        for side in range(4):
            c = self._rgb_color(int(self._anim * 60) + side * 90)
            if side == 0:
                pygame.draw.line(screen, c, (px, py), (px+pw, py), 3)
            elif side == 1:
                pygame.draw.line(screen, c, (px+pw, py), (px+pw, py+ph), 3)
            elif side == 2:
                pygame.draw.line(screen, c, (px+pw, py+ph), (px, py+ph), 3)
            else:
                pygame.draw.line(screen, c, (px, py+ph), (px, py), 3)

        # Icone de play (canal)
        ico_x, ico_y = px + pw//2, py + 58
        pygame.draw.circle(screen, (200, 30, 30), (ico_x, ico_y), 30)
        pygame.draw.circle(screen, (220, 50, 50), (ico_x, ico_y), 28)
        pts = [(ico_x - 10, ico_y - 14), (ico_x - 10, ico_y + 14), (ico_x + 16, ico_y)]
        pygame.draw.polygon(screen, WHITE, pts)

        # Titulo "Meu Canal"
        title = self._font_title.render(self.loc.get("channel_title"), True, WHITE)
        screen.blit(title, (px + pw//2 - title.get_width()//2, py + 96))

        # Separador
        pygame.draw.line(screen, (50, 45, 70), (px+30, py+136), (px+pw-30, py+136), 1)

        # Numero de seguidores (pulsante)
        pulse = abs(math.sin(self._anim * 2)) * 4
        fol_str = self._format_followers(p.followers)
        fol_surf = self._font_big.render(fol_str, True, (255, 215, 0))
        fol_x = px + pw//2 - fol_surf.get_width()//2
        screen.blit(fol_surf, (fol_x, py + 148 - int(pulse)))

        # Label "seguidores"
        seg = self._font_med.render(self.loc.get("followers_label"), True, (180, 170, 200))
        screen.blit(seg, (px + pw//2 - seg.get_width()//2, py + 208))

        # Titulo / rank
        rank = get_title(p.followers)
        rank_surf = self._font_med.render(f"[ {rank} ]", True,
                                          self._rgb_color(int(self._anim * 40)))
        screen.blit(rank_surf, (px + pw//2 - rank_surf.get_width()//2, py + 242))

        # Separador
        pygame.draw.line(screen, (50, 45, 70), (px+30, py+278), (px+pw-30, py+278), 1)

        # Proximo marco
        nxt_val, nxt_name = next_milestone(p.followers)
        if nxt_val is not None:
            faltam = nxt_val - p.followers
            prog   = p.followers / nxt_val

            prox_lbl = self._font_s.render(
                f"{self.loc.get('next_milestone_label')} {self._format_followers(nxt_val)} — {nxt_name}", True, LIGHT_GRAY)
            screen.blit(prox_lbl, (px + pw//2 - prox_lbl.get_width()//2, py + 292))

            # Barra de progresso
            bw = pw - 80
            bx2 = px + 40
            by2 = py + 318
            pygame.draw.rect(screen, (40, 35, 55), (bx2, by2, bw, 18), border_radius=6)
            fill = max(4, int(bw * min(1.0, prog)))
            bar_c = self._rgb_color(int(self._anim * 40))
            pygame.draw.rect(screen, bar_c, (bx2, by2, fill, 18), border_radius=6)
            pygame.draw.rect(screen, (80, 70, 100), (bx2, by2, bw, 18), 1, border_radius=6)

            pct = self._font_s.render(f"{int(prog*100)}%  (faltam {faltam})", True, WHITE)
            screen.blit(pct, (px + pw//2 - pct.get_width()//2, by2 + 22))
        else:
            max_lbl = self._font_med.render(self.loc.get("max_rank"), True, YELLOW)
            screen.blit(max_lbl, (px + pw//2 - max_lbl.get_width()//2, py + 300))

        # Stats extras
        pygame.draw.line(screen, (50, 45, 70), (px+30, py+358), (px+pw-30, py+358), 1)

        gain = 20 if p.computer == "new" else 10
        stats = [
            self.loc.get("followers_per_day", gain=gain),
            self.loc.get("days_played", days=p.days),
        ]
        for i, st in enumerate(stats):
            s = self._font_s.render(st, True, (140, 130, 170))
            screen.blit(s, (px + pw//2 - s.get_width()//2, py + 370 + i * 24))

        # Fechar
        close = self._font_s.render(self.loc.get("j_close"), True, (80, 75, 100))
        screen.blit(close, (px + pw//2 - close.get_width()//2, py + ph - 26))

    def _format_followers(self, n):
        if n >= 1_000_000:
            return f"{n/1_000_000:.1f}M"
        if n >= 1_000:
            return f"{n/1_000:.1f}K"
        return str(n)

    def _rgb_color(self, hue):
        hue = hue % 360
        if hue < 120:
            r = int(255 * (120-hue)/120); g = int(255 * hue/120); b = 0
        elif hue < 240:
            r = 0; g = int(255 * (240-hue)/120); b = int(255 * (hue-120)/120)
        else:
            r = int(255 * (hue-240)/120); g = 0; b = int(255 * (360-hue)/120)
        return (r, g, b)
