import json, os

SAVE_PATH = os.path.join("data", "save.json")

class Player:
    def __init__(self):
        self.money    = 150
        self.days     = 1
        self.hunger   = 80
        self.health   = 100
        self.computer = "old"
        self.chair    = "old"
        self.has_new_computer = False
        self.has_new_chair    = False
        self._starving_days = 0
        self.world_x  = 400
        self.world_y  = 350
        # Ciclo dia/noite
        self.time_of_day  = "night"
        self.day_timer    = 0.0
        # Canal / seguidores
        self.followers    = 0
        # Missoes
        self.m1_progress  = 0      # trabalhos concluidos (meta: 10)
        self.m1_claimed   = False
        self.m2_home      = 0      # videos em casa (meta: 5)
        self.m2_work_done = False  # fez pelo menos 1 trabalho
        self.m2_claimed   = False
        # Mundo atual do jogador
        self.current_world = "home"  # "home" | "city2"
        # Missao do studio
        self.studio_videos        = 0     # videos gravados no studio (meta: 5)
        self.studio_mission_done  = False # recompensa ja coletada

    # ------------------------------------------------------------------
    def next_day(self):
        self.days += 1
        self.hunger = max(0, self.hunger - 20)
        if self.hunger == 0:
            self._starving_days += 1
            if self._starving_days >= 3:
                self.health = max(0, self.health - 15)
        else:
            self._starving_days = 0
        # Ganha seguidores a cada dia
        if self.followers >= 2500000:  # Sureal
            self.followers += 100
        elif self.followers >= 100000: # Estrela do Web
            self.followers += 50
        else:
            self.followers += 20 if self.computer == "new" else 10

    def eat(self, restore):
        self.hunger = min(100, self.hunger + restore)

    def heal(self, amount):
        self.health = min(100, self.health + amount)

    def earn(self, amount):
        self.money += amount

    def spend(self, amount):
        if self.money >= amount:
            self.money -= amount
            return True
        return False

    @property
    def is_alive(self):
        return self.health > 0

    # ------------------------------------------------------------------
    def wake_up(self):
        """Chama ao dormir — ativa o dia por 10 minutos reais."""
        self.time_of_day = "day"
        self.day_timer   = 600.0   # 10 minutos em segundos

    def tick_time(self, dt):
        """Chamado a cada frame para decrementar o timer do dia."""
        if self.time_of_day == "day":
            self.day_timer -= dt
            if self.day_timer <= 0:
                self.time_of_day = "night"
                self.day_timer   = 0.0

    def to_dict(self):
        return {
            "money":          self.money,
            "days":           self.days,
            "hunger":         self.hunger,
            "health":         self.health,
            "computer":           self.computer,
            "chair":              self.chair,
            "has_new_computer":   self.has_new_computer,
            "has_new_chair":      self.has_new_chair,
            "_starving_days": self._starving_days,
            "world_x":        self.world_x,
            "world_y":        self.world_y,
            "time_of_day":    self.time_of_day,
            "day_timer":      self.day_timer,
            "followers":      self.followers,
            "m1_progress":    self.m1_progress,
            "m1_claimed":     self.m1_claimed,
            "m2_home":        self.m2_home,
            "m2_work_done":   self.m2_work_done,
            "m2_claimed":     self.m2_claimed,
            "current_world":        self.current_world,
            "studio_videos":        self.studio_videos,
            "studio_mission_done":  self.studio_mission_done,
        }

    def from_dict(self, d):
        self.money           = d.get("money", 150)
        self.days            = d.get("days", 1)
        self.hunger          = d.get("hunger", 80)
        self.health          = d.get("health", 100)
        self.computer        = d.get("computer", "old")
        self.chair           = d.get("chair", "old")
        # Retrocompatibilidade: se tinha "new" equipado, considera comprado
        self.has_new_computer = d.get("has_new_computer", self.computer == "new")
        self.has_new_chair    = d.get("has_new_chair",    self.chair    == "new")
        self._starving_days  = d.get("_starving_days", 0)
        self.world_x         = d.get("world_x", 400)
        self.world_y         = d.get("world_y", 350)
        self.time_of_day     = d.get("time_of_day", "night")
        self.day_timer       = d.get("day_timer", 0.0)
        self.followers       = d.get("followers", 0)
        self.m1_progress     = d.get("m1_progress",  0)
        self.m1_claimed      = d.get("m1_claimed",   False)
        self.m2_home         = d.get("m2_home",      0)
        self.m2_work_done    = d.get("m2_work_done", False)
        self.m2_claimed      = d.get("m2_claimed",   False)
        self.current_world        = d.get("current_world", "home")
        self.studio_videos        = d.get("studio_videos", 0)
        self.studio_mission_done  = d.get("studio_mission_done", False)

    def save(self):
        os.makedirs("data", exist_ok=True)
        with open(SAVE_PATH, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2)

    def load(self):
        if os.path.exists(SAVE_PATH):
            with open(SAVE_PATH, "r", encoding="utf-8") as f:
                self.from_dict(json.load(f))
            return True
        return False

    @staticmethod
    def save_exists():
        return os.path.exists(SAVE_PATH)
