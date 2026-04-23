import pygame, math
from game.constants import *
from game.ui.followers_overlay import MILESTONES, get_title

class RanksOverlay:
    """Tabela de ranques — abre/fecha com tecla G."""

    def __init__(self, player, loc):
        self.player  = player
        self.loc     = loc
        self.visible = False
        self._font_title = None
        self._font_row   = None
        self._font_s     = None
        self._anim       = 0.0

    def _ensure_fonts(self):
        if self._font_title is None:
            self._font_title = pygame.font.SysFont("consolas", 26, bold=True)
            self._font_row   = pygame.font.SysFont("consolas", 20)
            self._font_s     = pygame.font.SysFont("consolas", 15)

    def toggle(self):
        self.visible = not self.visible

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_g:
            self.toggle()

    def update(self, dt):
        if self.visible:
            self._anim += dt

    def draw(self, screen):
        if not self.visible:
            return
        self._ensure_fonts()

        # Fundo escuro
        ov = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 210))
        screen.blit(ov, (0, 0))

        # Dimensoes do painel
        rows    = len(MILESTONES)
        row_h   = 46
        pw      = 620
        ph      = 60 + rows * row_h + 40
        px      = (SCREEN_WIDTH  - pw) // 2
        py      = (SCREEN_HEIGHT - ph) // 2

        # Painel
        pygame.draw.rect(screen, (12, 10, 22), (px, py, pw, ph), border_radius=14)

        # Borda RGB animada
        for side in range(4):
            c = self._rgb_color(int(self._anim * 55) + side * 90)
            if side == 0:
                pygame.draw.line(screen, c, (px, py),        (px+pw, py),        3)
            elif side == 1:
                pygame.draw.line(screen, c, (px+pw, py),     (px+pw, py+ph),     3)
            elif side == 2:
                pygame.draw.line(screen, c, (px+pw, py+ph),  (px, py+ph),        3)
            else:
                pygame.draw.line(screen, c, (px, py+ph),     (px, py),           3)

        # Titulo
        title = self._font_title.render(self.loc.get("ranks_title"), True, WHITE)
        screen.blit(title, (px + pw//2 - title.get_width()//2, py + 14))

        # Separador
        pygame.draw.line(screen, (50, 45, 70), (px+20, py+50), (px+pw-20, py+50), 1)

        # Cabecalho das colunas
        col1_x = px + 30
        col2_x = px + pw//2 + 20
        hdr1 = self._font_s.render(self.loc.get("ranks_col_followers"), True, (130, 120, 170))
        hdr2 = self._font_s.render(self.loc.get("ranks_col_title"), True, (130, 120, 170))
        screen.blit(hdr1, (col1_x, py + 55))
        screen.blit(hdr2, (col2_x, py + 55))

        # Ranque atual do jogador
        current_rank = get_title(self.player.followers)

        # Linhas da tabela
        for i, (threshold, name) in enumerate(MILESTONES):
            ry     = py + 60 + i * row_h
            is_cur = (name == current_rank)

            # Fundo da linha atual (destaque)
            if is_cur:
                pulse_alpha = int(30 + abs(math.sin(self._anim * 2)) * 40)
                row_surf = pygame.Surface((pw - 20, row_h - 4), pygame.SRCALPHA)
                row_surf.fill((*self._rgb_color(int(self._anim * 50)), pulse_alpha))
                screen.blit(row_surf, (px + 10, ry + 2))
                pygame.draw.rect(screen, self._rgb_color(int(self._anim * 50)),
                                 (px + 10, ry + 2, pw - 20, row_h - 4), 1, border_radius=6)

            # Separador entre linhas
            if i > 0:
                pygame.draw.line(screen, (30, 28, 45),
                                 (px+20, ry), (px+pw-20, ry), 1)

            # Cor do texto
            if is_cur:
                txt_color = self._rgb_color(int(self._anim * 50))
            elif self.player.followers >= threshold:
                txt_color = (180, 175, 200)
            else:
                txt_color = (80, 75, 100)

            # Numero de seguidores (formatado com pontos no estilo BR)
            num_str = self._format_br(threshold)
            num_surf = self._font_row.render(num_str, True, txt_color)
            screen.blit(num_surf, (col1_x, ry + row_h//2 - num_surf.get_height()//2))

            # Nome do titulo
            rank_name = name
            if name == "Sureal":
                rank_name = f"Sureal  {self.loc.get('rank_max_label')}"
            name_surf = self._font_row.render(rank_name, True, txt_color)
            screen.blit(name_surf, (col2_x, ry + row_h//2 - name_surf.get_height()//2))

            # Indicador "ATUAL" na linha corrente
            if is_cur:
                tag = self._font_s.render(self.loc.get("rank_current"), True, YELLOW)
                screen.blit(tag, (px + pw - tag.get_width() - 16,
                                  ry + row_h//2 - tag.get_height()//2))

        # Fechar
        close = self._font_s.render(self.loc.get("g_close"), True, (70, 65, 95))
        screen.blit(close, (px + pw//2 - close.get_width()//2, py + ph - 22))

    def _format_br(self, n):
        """Formata numero com pontos separadores de milhar estilo BR: 1.000.000"""
        return f"{n:,}".replace(",", ".")

    def _rgb_color(self, hue):
        hue = hue % 360
        if hue < 120:
            r = int(255*(120-hue)/120); g = int(255*hue/120); b = 0
        elif hue < 240:
            r = 0; g = int(255*(240-hue)/120); b = int(255*(hue-120)/120)
        else:
            r = int(255*(hue-240)/120); g = 0; b = int(255*(360-hue)/120)
        return (r, g, b)
