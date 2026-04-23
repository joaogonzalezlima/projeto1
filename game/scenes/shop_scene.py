import pygame
from game.scenes.base_scene import BaseScene
from game.constants import *
from game.ui.hud import HUD
from game.ui.dialog import Dialog

SHOP_ITEMS = {
    "shop_tech": [
        {"key": "item_pc_new",   "price": 500, "attr": "computer", "value": "new"},
        {"key": "item_chair_new","price": 200, "attr": "chair",    "value": "new"},
    ],
    "shop_food": [
        {"key": "item_meal_basic","price": 20,  "restore": 30},
        {"key": "item_meal_full", "price": 50,  "restore": 70},
    ],
}

class ShopScene(BaseScene):
    def __init__(self, manager, shop_type="shop_tech"):
        super().__init__(manager)
        self.shop_type = shop_type
        self.items     = SHOP_ITEMS.get(shop_type, [])
        self.hud       = HUD(self.player, self.loc)
        self.dialog    = Dialog()
        self._font     = None
        self._font_s   = None
        self._sel      = 0

    def _ensure_fonts(self):
        if self._font is None:
            self._font  = pygame.font.SysFont("consolas", 26, bold=True)
            self._font_s= pygame.font.SysFont("consolas", 18)

    # ------------------------------------------------------------------
    def handle_event(self, event):
        total = len(self.items) + 1   # +1 para o botao Voltar
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP:
                self._sel = (self._sel - 1) % total
            elif event.key == pygame.K_DOWN:
                self._sel = (self._sel + 1) % total
            elif event.key in (pygame.K_RETURN, pygame.K_e, pygame.K_SPACE):
                if self._sel == len(self.items):
                    self.player.save()
                    self.switch_to("plaza")
                else:
                    self._buy(self.items[self._sel])
            elif event.key == pygame.K_ESCAPE:
                self.player.save()
                self.switch_to("plaza")

    def _buy(self, item):
        p = self.player
        # Verificar se ja possui
        if "attr" in item and item["value"] == "new":
            flag = "has_new_computer" if item["attr"] == "computer" else "has_new_chair"
            if getattr(p, flag):
                self.dialog.show(self.loc.get("shop_already_own"))
                return
        if not p.spend(item["price"]):
            self.dialog.show(self.loc.get("shop_no_money"))
            return
        # Aplicar efeito
        if "attr" in item:
            setattr(p, item["attr"], item["value"])
            # Marcar posse
            if item["attr"] == "computer" and item["value"] == "new":
                p.has_new_computer = True
            elif item["attr"] == "chair" and item["value"] == "new":
                p.has_new_chair = True
        if "restore" in item:
            p.eat(item["restore"])
        name = self.loc.get(item["key"])
        self.dialog.show(self.loc.get("shop_bought", item=name))
        p.save()

    # ------------------------------------------------------------------
    def update(self, dt):
        self.dialog.update(dt)

    def draw(self, screen):
        self._ensure_fonts()
        p = self.player

        # Fundo
        screen.fill((20, 20, 35))
        pygame.draw.rect(screen, (30, 30, 50), (0, 0, SCREEN_WIDTH, SCREEN_HEIGHT))

        # Painel da loja
        pw, ph = 700, 460
        px = (SCREEN_WIDTH  - pw) // 2
        py = (SCREEN_HEIGHT - ph) // 2

        pygame.draw.rect(screen, (40, 35, 55), (px, py, pw, ph), border_radius=14)
        pygame.draw.rect(screen, PURPLE,       (px, py, pw, ph), 2, border_radius=14)

        # Cabecalho
        shop_name = self.loc.get(self.shop_type) if self.shop_type in ["shop_tech","shop_food"] else self.loc.get("scene_shop")
        title = self._font.render(shop_name, True, YELLOW)
        screen.blit(title, (px + pw//2 - title.get_width()//2, py + 18))

        # Dinheiro do jogador
        money_lbl = self._font_s.render(f"$ {p.money}", True, COLOR_MONEY)
        screen.blit(money_lbl, (px + pw - money_lbl.get_width() - 20, py + 22))

        pygame.draw.line(screen, PURPLE, (px+20, py+62), (px+pw-20, py+62), 1)

        # Itens
        item_y = py + 80
        for i, item in enumerate(self.items):
            selected = (i == self._sel)
            name     = self.loc.get(item["key"])
            price    = item["price"]

            bg_color = (60, 50, 80) if selected else (35, 30, 50)
            pygame.draw.rect(screen, bg_color,
                             (px+20, item_y-4, pw-40, 64), border_radius=8)
            if selected:
                pygame.draw.rect(screen, PURPLE,
                                 (px+20, item_y-4, pw-40, 64), 2, border_radius=8)

            # Nome item
            name_c = YELLOW if selected else WHITE
            ns = self._font.render(name, True, name_c)
            screen.blit(ns, (px + 40, item_y + 6))

            # Preco
            ps_txt = self._font_s.render(f"$ {price}", True, COLOR_MONEY)
            screen.blit(ps_txt, (px + pw - 80, item_y + 10))

            # Info extra
            if "restore" in item:
                info = self._font_s.render(f"+{item['restore']} fome", True, COLOR_HUNGER_BAR)
                screen.blit(info, (px + 40, item_y + 34))
            elif "attr" in item:
                flag  = "has_new_computer" if item["attr"] == "computer" else "has_new_chair"
                owned = getattr(p, flag)
                info_txt = self.loc.get("shop_already_own_short") if owned else self.loc.get("inv_equip")
                info_c   = GREEN if owned else LIGHT_GRAY
                info = self._font_s.render(info_txt, True, info_c)
                screen.blit(info, (px + 40, item_y + 34))

            item_y += 74

        # Botao Voltar
        back_sel = (self._sel == len(self.items))
        back_bg  = (60, 50, 80) if back_sel else (35, 30, 50)
        pygame.draw.rect(screen, back_bg, (px+20, item_y, pw-40, 46), border_radius=8)
        if back_sel:
            pygame.draw.rect(screen, GRAY, (px+20, item_y, pw-40, 46), 2, border_radius=8)
        back_lbl = self._font.render(self.loc.get("shop_back"), True,
                                     WHITE if back_sel else GRAY)
        screen.blit(back_lbl, (px + pw//2 - back_lbl.get_width()//2, item_y + 8))

        # Instrucao
        inst = self._font_s.render("↑↓ Navegar   Enter Comprar", True, GRAY)
        screen.blit(inst, (px + pw//2 - inst.get_width()//2, py + ph - 28))

        self.hud.draw(screen)
        self.dialog.draw(screen)
