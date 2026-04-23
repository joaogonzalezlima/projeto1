class BaseScene:
    """Classe base para todas as cenas do jogo."""

    def __init__(self, manager):
        self.manager = manager          # SceneManager
        self.player  = manager.player
        self.loc     = manager.loc
        self.settings= manager.settings

    # Subclasses devem implementar estes metodos
    def handle_event(self, event):
        pass

    def update(self, dt):
        pass

    def draw(self, screen):
        pass

    # Helpers
    def switch_to(self, name, **kwargs):
        self.manager.switch_to(name, **kwargs)
