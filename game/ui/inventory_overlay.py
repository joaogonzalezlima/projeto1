import pygame, math
from game.constants import *

class InventoryOverlay:
    """Inventario do jogador — abre/fecha com tecla L."""

    # Itens do inventario: (nome_key, attr, value, flag_posse)
    # flag_posse = None significa sempre possui (item inicial)
    ITEMS = [
        # Secao computadores
        {"section": "inv_computers"},
        {"name_key": "item_pc_old",  "attr": "computer", "value": "old", "owned_flag": None},
        {"name_key": "item_pc_new",  "attr": "computer", "value": "new", "owned_flag": "has_new_computer"},
        # Secao cadeiras
        {"section": "inv_chairs"},
        {"name_key": "item_chair_old","attr": "chair",   "value": "old", "owned_flag": None},
        {"name_key": "item_chair_new","attr": "chair",   "value": "new", "owned_flag": "has_new_chair"},
    ]

    def __init__(self, player, loc):
        self.player  = player
        self.loc     = loc
        self.visible = False
        self._sel    = 1          # indice do item selecionavel (pula secoes)
        self._anim   = 0.0
        self._font_title = None
        self._font_sec   = None
        self._font_item  = None
        self._font_s     = None

        # Lista so dos itens (sem secoes), para navegacao
        self._equip_items = [e for e in self.ITEMS if "name_key" in e]

    def _ensure_fonts(self):
        if self._font_title is None:
            self._font_title = pygame.font.SysFont("consolas", 26, bold=True)
            self._font_sec   = pygame.font.SysFont("consolas", 15, bold=True)
            self._font_item  = pygame.font.SysFont("consolas", 20)
            self._font_s     = pygame.font.SysFont("consolas", 15)

    def toggle(self):
        self.visible = not self.visible
        if self.visible:
            self._sel = 0

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_l:
                self.toggle()
                return
            if not self.visible:
                return
            if event.key == pygame.K_UP:
                self._sel = (self._sel - 1) % len(self._equip_items)
            elif event.key == pygame.K_DOWN:
                self._sel = (self._sel + 1) % len(self._equip_items)
            elif event.key in (pygame.K_e, pygame.K_RETURN):
                self._equip_selected()
            elif event.key == pygame.K_ESCAPE:
                self.visible = False

    def _is_owned(self, item):
        if item["owned_flag"] is None:
            return True
        return getattr(self.player, item["owned_flag"])

    def _is_equipped(self, item):
        return getattr(self.player, item["attr"]) == item["value"]

    def _equip_selected(self):
        item = self._equip_items[self._sel]
        if not self._is_owned(item):
            return
        if self._is_equipped(item):
            return
        setattr(self.player, item["attr"], item["value"])
        self.player.save()

    def update(self, dt):
        if self.visible:
            self._anim += dt

    def draw(self, screen):
        if not self.visible:
            return
        self._ensure_fonts()

        t = self._anim

        # Fundo escuro
        ov = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 210))
        screen.blit(ov, (0, 0))

        # Dimensoes do painel
        pw, ph = 660, 440
        px = (SCREEN_WIDTH  - pw) // 2
        py = (SCREEN_HEIGHT - ph) // 2

        pygame.draw.rect(screen, (12, 10, 22), (px, py, pw, ph), border_radius=14)

        # Borda RGB animada
        for side in range(4):
            c = self._rgb_color(int(t * 55) + side * 90)
            if side == 0:
                pygame.draw.line(screen, c, (px, py),       (px+pw, py),       3)
            elif side == 1:
                pygame.draw.line(screen, c, (px+pw, py),    (px+pw, py+ph),    3)
            elif side == 2:
                pygame.draw.line(screen, c, (px+pw, py+ph), (px, py+ph),       3)
            else:
                pygame.draw.line(screen, c, (px, py+ph),    (px, py),          3)

        # Icone de mochila (simbolico)
        ico_x, ico_y = px + 44, py + 36
        pygame.draw.rect(screen, (60, 55, 80), (ico_x-14, ico_y-14, 28, 26), border_radius=5)
        pygame.draw.rect(screen, (80, 75, 100),(ico_x-10, ico_y-18, 20,  8), border_radius=4)
        pygame.draw.rect(screen, (40, 36, 58), (ico_x-14, ico_y-14, 28, 26), 2, border_radius=5)

        # Titulo
        title = self._font_title.render(self.loc.get("inventory_title"), True, WHITE)
        screen.blit(title, (px + pw//2 - title.get_width()//2, py + 14))

        pygame.draw.line(screen, (50, 45, 70), (px+20, py+52), (px+pw-20, py+52), 1)

        # Renderizar itens e secoes
        sel_idx  = 0   # contador de itens equipaveis
        row_y    = py + 62
        row_h    = 52
        sec_h    = 30

        for entry in self.ITEMS:
            if "section" in entry:
                # Cabecalho de secao
                sec_lbl = self._font_sec.render(
                    f"— {self.loc.get(entry['section'])} —", True, (100, 90, 130))
                screen.blit(sec_lbl, (px + pw//2 - sec_lbl.get_width()//2, row_y + 6))
                row_y += sec_h
                continue

            # Item equipavel
            is_sel      = (sel_idx == self._sel)
            owned       = self._is_owned(entry)
            equipped    = self._is_equipped(entry)

            # Fundo da linha
            if is_sel and owned:
                pulse = int(abs(math.sin(t * 3)) * 15)
                bg_c = (30 + pulse, 25 + pulse, 50 + pulse)
            elif is_sel:
                bg_c = (25, 20, 38)
            else:
                bg_c = (18, 15, 28)

            pygame.draw.rect(screen, bg_c, (px+16, row_y, pw-32, row_h), border_radius=8)

            if is_sel and owned:
                border_c = self._rgb_color(int(t * 60))
                pygame.draw.rect(screen, border_c, (px+16, row_y, pw-32, row_h), 2, border_radius=8)
            elif equipped:
                pygame.draw.rect(screen, (50, 180, 80), (px+16, row_y, pw-32, row_h), 1, border_radius=8)

            # Icone do item (quadrado colorido)
            ico_color = (80, 130, 220) if "computer" in entry["attr"] else (140, 90, 40)
            if entry["value"] == "new":
                ico_color = tuple(min(255, c + 60) for c in ico_color)
            pygame.draw.rect(screen, ico_color, (px+28, row_y+10, 32, 32), border_radius=6)
            pygame.draw.rect(screen, tuple(min(255,c+40) for c in ico_color),
                             (px+28, row_y+10, 32, 8), border_radius=6)
            # Tela mini no icone do PC
            if "computer" in entry["attr"]:
                pygame.draw.rect(screen, (10, 20, 40), (px+32, row_y+14, 24, 18))
                pygame.draw.rect(screen, (0, 100, 200), (px+33, row_y+15, 22, 16))
            else:
                # Icone de cadeira
                pygame.draw.rect(screen, tuple(max(0,c-30) for c in ico_color),
                                 (px+30, row_y+28, 28, 8), border_radius=3)

            # Nome do item
            name = self.loc.get(entry["name_key"])
            if not owned:
                name_c = (60, 55, 80)
            elif is_sel:
                name_c = YELLOW
            else:
                name_c = WHITE
            ns = self._font_item.render(name, True, name_c)
            screen.blit(ns, (px + 72, row_y + 8))

            # Status (EQUIPADO / Equipar / BLOQUEADO)
            if equipped:
                status_txt = self.loc.get("inv_equipped")
                status_c   = (50, 220, 90)
                # Checkmark
                pygame.draw.circle(screen, (50, 200, 80), (px + pw - 36, row_y + 26), 10)
                pygame.draw.line(screen, WHITE,
                                 (px+pw-42, row_y+26), (px+pw-37, row_y+31), 2)
                pygame.draw.line(screen, WHITE,
                                 (px+pw-37, row_y+31), (px+pw-28, row_y+20), 2)
            elif not owned:
                status_txt = self.loc.get("inv_locked")
                status_c   = (80, 70, 100)
                # Cadeado
                pygame.draw.rect(screen, (70,60,90), (px+pw-44, row_y+20, 16, 14), border_radius=3)
                pygame.draw.arc(screen, (80,70,100),
                                pygame.Rect(px+pw-42, row_y+12, 12, 14),
                                0, math.pi, 3)
            else:
                status_txt = self.loc.get("inv_equip")
                status_c   = (160, 150, 200) if not is_sel else self._rgb_color(int(t*60))

            ss = self._font_s.render(status_txt, True, status_c)
            screen.blit(ss, (px + 72, row_y + 30))

            row_y  += row_h + 6
            sel_idx += 1

        # Linha separadora final
        pygame.draw.line(screen, (50, 45, 70),
                         (px+20, py+ph-40), (px+pw-20, py+ph-40), 1)

        # Dica de controles
        hint = self._font_s.render(self.loc.get("inv_hint"), True, (70, 65, 95))
        screen.blit(hint, (px + pw//2 - hint.get_width()//2, py + ph - 26))

    def _rgb_color(self, hue):
        hue = hue % 360
        if hue < 120:
            r = int(255*(120-hue)/120); g = int(255*hue/120); b = 0
        elif hue < 240:
            r = 0; g = int(255*(240-hue)/120); b = int(255*(hue-120)/120)
        else:
            r = int(255*(hue-240)/120); g = 0; b = int(255*(360-hue)/120)
        return (r, g, b)
