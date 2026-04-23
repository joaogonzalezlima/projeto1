import pygame
from game.scenes.base_scene import BaseScene
from game.constants import *

class MainMenu(BaseScene):
    LANGUAGES = ["pt", "en", "fr"]
    LANG_LABELS = {"pt": "PT-BR", "en": "EN", "fr": "FR"}

    def __init__(self, manager):
        super().__init__(manager)
        self._font_title = None
        self._font_item  = None
        self._font_small = None
        self.state       = "menu"   # "menu" | "settings"
        self._menu_items = []
        self._sel        = 0
        self._notification = ""
        self._notif_timer  = 0.0

    # ------------------------------------------------------------------
    def _ensure_fonts(self):
        if self._font_title is None:
            self._font_title = pygame.font.SysFont("consolas", 64, bold=True)
            self._font_item  = pygame.font.SysFont("consolas", 32)
            self._font_small = pygame.font.SysFont("consolas", 20)

    def _build_menu(self):
        if self.state == "menu":
            items = [self.loc.get("menu_new_game")]
            if self.player.save_exists():
                items.insert(0, self.loc.get("menu_continue"))
            items += [self.loc.get("menu_settings"), self.loc.get("menu_quit")]
            return items
        else:
            lang_lbl = self.LANG_LABELS.get(self.settings.get("language","pt"), "PT-BR")
            vol      = self.settings.get("volume", 70)
            return [
                f"{self.loc.get('settings_volume')}: {vol}",
                f"{self.loc.get('settings_language')}: {lang_lbl}",
                self.loc.get("settings_back"),
            ]

    # ------------------------------------------------------------------
    def handle_event(self, event):
        items = self._build_menu()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP:
                self._sel = (self._sel - 1) % len(items)
            elif event.key == pygame.K_DOWN:
                self._sel = (self._sel + 1) % len(items)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self._activate(items[self._sel])

    def _activate(self, label):
        if self.state == "menu":
            if label == self.loc.get("menu_new_game"):
                from game.player import Player
                self.manager.player = Player()
                self.player = self.manager.player
                self.player.save()
                self.switch_to("game_world")
            elif label == self.loc.get("menu_continue"):
                self.player.load()
                self.switch_to("game_world")
            elif label == self.loc.get("menu_settings"):
                self.state = "settings"
                self._sel  = 0
            elif label == self.loc.get("menu_quit"):
                pygame.event.post(pygame.event.Event(pygame.QUIT))
        else:
            # Settings
            if self.loc.get("settings_volume") in label:
                vol = self.settings.get("volume", 70)
                vol = (vol + 10) % 110
                if vol == 0: vol = 10
                self.settings.set("volume", vol)
            elif self.loc.get("settings_language") in label:
                langs = self.LANGUAGES
                cur   = self.settings.get("language", "pt")
                nxt   = langs[(langs.index(cur) + 1) % len(langs)]
                self.settings.set("language", nxt)
                self.loc.set_language(nxt)
            elif label == self.loc.get("settings_back"):
                self.state = "menu"
                self._sel  = 0

    # ------------------------------------------------------------------
    def update(self, dt):
        if self._notif_timer > 0:
            self._notif_timer -= dt

    def draw(self, screen):
        self._ensure_fonts()

        # Fundo gradiente (pixel art dark)
        screen.fill((18, 18, 30))
        # Grade decorativa
        for x in range(0, SCREEN_WIDTH, 48):
            pygame.draw.line(screen, (28, 28, 45), (x, 0), (x, SCREEN_HEIGHT))
        for y in range(0, SCREEN_HEIGHT, 48):
            pygame.draw.line(screen, (28, 28, 45), (0, y), (SCREEN_WIDTH, y))

        # Titulo
        title_surf = self._font_title.render(self.loc.get("menu_title"), True, YELLOW)
        tx = SCREEN_WIDTH  // 2 - title_surf.get_width()  // 2
        ty = SCREEN_HEIGHT // 4 - title_surf.get_height() // 2
        # Sombra
        shadow = self._font_title.render(self.loc.get("menu_title"), True, DARK_BROWN)
        screen.blit(shadow, (tx+4, ty+4))
        screen.blit(title_surf, (tx, ty))

        # Sub-titulo
        sub = self._font_small.render("v0.1  |  Python + Pygame", True, GRAY)
        screen.blit(sub, (SCREEN_WIDTH//2 - sub.get_width()//2, ty + title_surf.get_height() + 4))

        # Itens
        items   = self._build_menu()
        start_y = SCREEN_HEIGHT // 2 - (len(items) * 48) // 2
        for i, item in enumerate(items):
            selected = (i == self._sel)
            color    = YELLOW if selected else LIGHT_GRAY
            prefix   = "> " if selected else "  "
            surf     = self._font_item.render(prefix + item, True, color)
            ix       = SCREEN_WIDTH  // 2 - surf.get_width() // 2
            iy       = start_y + i * 52
            if selected:
                pygame.draw.rect(screen, (40, 40, 60),
                                 (ix - 12, iy - 4, surf.get_width() + 24, surf.get_height() + 8),
                                 border_radius=6)
            screen.blit(surf, (ix, iy))

        # Notificacao temporaria
        if self._notif_timer > 0 and self._notification:
            n = self._font_small.render(self._notification, True, RED)
            screen.blit(n, (SCREEN_WIDTH//2 - n.get_width()//2, SCREEN_HEIGHT - 60))
