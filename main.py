import pygame
import sys
import os

# Garante que o diretório do projeto esteja no path
os.chdir(os.path.dirname(os.path.abspath(__file__)))

from game.constants  import SCREEN_WIDTH, SCREEN_HEIGHT, FPS, TITLE
from game.settings   import Settings
from game.localization import Localization
from game.player     import Player


class SceneManager:
    """Gerencia as cenas ativas e transicoes."""

    def __init__(self, screen):
        self.screen   = screen
        self.settings = Settings()
        self.loc      = Localization(self.settings.get("language", "pt"))
        self.player   = Player()
        self._scene   = None
        self._pending = None
        self._pending_kwargs = {}

    def switch_to(self, name, **kwargs):
        """Agenda troca de cena (executada no inicio do proximo frame)."""
        self._pending        = name
        self._pending_kwargs = kwargs

    def _do_switch(self):
        name   = self._pending
        kwargs = self._pending_kwargs
        self._pending        = None
        self._pending_kwargs = {}

        # Importacoes lazy para evitar imports circulares
        if name == "main_menu":
            from game.scenes.main_menu  import MainMenu
            self._scene = MainMenu(self)
        elif name == "game_world":
            from game.scenes.game_world import GameWorld
            self._scene = GameWorld(self)
        elif name == "house":
            from game.scenes.house_scene import HouseScene
            self._scene = HouseScene(self)
        elif name == "plaza":
            from game.scenes.plaza_scene import PlazaScene
            self._scene = PlazaScene(self)
        elif name == "work":
            from game.scenes.work_scene import WorkScene
            self._scene = WorkScene(self)
        elif name == "shop":
            from game.scenes.shop_scene import ShopScene
            self._scene = ShopScene(self, kwargs.get("shop_type", "shop_tech"))
        elif name == "city2":
            from game.scenes.city2_scene import City2Scene
            self._scene = City2Scene(self)
        elif name == "travel":
            from game.scenes.travel_scene import TravelScene
            self._scene = TravelScene(self)
        elif name == "studio":
            from game.scenes.studio_scene import StudioScene
            self._scene = StudioScene(self)
        elif name == "agency":
            from game.scenes.agency_scene import AgencyScene
            self._scene = AgencyScene(self)
        elif name == "event":
            from game.scenes.event_scene import EventScene
            self._scene = EventScene(self)
        elif name == "arena":
            from game.scenes.arena_scene import ArenaScene
            self._scene = ArenaScene(self)
        else:
            raise ValueError(f"Cena desconhecida: {name}")

    def run(self):
        import traceback
        clock = pygame.time.Clock()
        self.switch_to("main_menu")

        while True:
            dt = min(clock.tick(FPS) / 1000.0, 0.05)  # limita dt a 50ms

            try:
                # Trocar cena se necessario
                if self._pending:
                    self._do_switch()

                # Eventos
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        self.player.save()
                        pygame.quit()
                        sys.exit()
                    if self._scene:
                        self._scene.handle_event(event)

                # Update
                self.player.tick_time(dt)
                if self._scene:
                    self._scene.update(dt)

                # Draw
                self.screen.fill((0, 0, 0))
                if self._scene:
                    self._scene.draw(self.screen)

                pygame.display.flip()

            except Exception as e:
                # Salva o erro em arquivo e mostra na tela
                erro = traceback.format_exc()
                os.makedirs("data", exist_ok=True)
                with open("data/erro.txt", "w", encoding="utf-8") as f:
                    f.write(erro)
                print("ERRO:\n", erro)
                # Mostra mensagem na tela em vez de fechar
                self.screen.fill((20, 0, 0))
                font = pygame.font.SysFont("consolas", 18)
                lines = erro.split("\n")[-6:]
                for i, ln in enumerate(lines):
                    s = font.render(ln[:90], True, (255, 80, 80))
                    self.screen.blit(s, (20, 200 + i * 24))
                msg = font.render("Erro salvo em data/erro.txt  |  ESC para voltar ao menu", True, (255, 200, 0))
                self.screen.blit(msg, (20, 400))
                pygame.display.flip()
                # Espera o jogador apertar ESC
                waiting = True
                while waiting:
                    for ev in pygame.event.get():
                        if ev.type == pygame.QUIT:
                            pygame.quit(); sys.exit()
                        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                            self.switch_to("main_menu")
                            waiting = False


def main():
    pygame.init()
    pygame.key.start_text_input()   # habilita TEXTINPUT para digitar nomes
    pygame.display.set_caption(TITLE)
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))

    # Icone simples
    icon = pygame.Surface((32, 32))
    icon.fill((18, 18, 30))
    pygame.draw.circle(icon, (255, 215, 0), (16, 16), 12)
    pygame.draw.circle(icon, (18, 18, 30),  (16, 16), 8)
    pygame.display.set_icon(icon)

    manager = SceneManager(screen)
    manager.run()


if __name__ == "__main__":
    main()
