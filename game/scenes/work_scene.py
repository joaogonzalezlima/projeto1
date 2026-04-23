import pygame, math
from game.scenes.base_scene import BaseScene
from game.constants import *
from game.ui.hud import HUD
from game.ui.dialog import Dialog
from game.ui.followers_overlay import FollowersOverlay
from game.ui.ranks_overlay import RanksOverlay
from game.ui.inventory_overlay import InventoryOverlay
from game.minigames.video_editing import VideoEditing

SPEED = 180

class WorkScene(BaseScene):
    def __init__(self, manager):
        super().__init__(manager)
        self.hud       = HUD(self.player, self.loc)
        self.dialog    = Dialog()
        self.followers_ov = FollowersOverlay(self.player, self.loc)
        self.ranks_ov = RanksOverlay(self.player, self.loc)
        self.inventory_ov = InventoryOverlay(self.player, self.loc)
        self._font     = None
        self._font_s   = None
        self._minigame = None
        self.px = 640.0
        self.py = 420.0
        self._near_desk   = False
        self._walk_frame  = 0
        self._walk_timer  = 0.0
        self._moving      = False
        self._anim        = 0.0

        # Desk interativo (posicao atualizada)
        self.desk_rect = pygame.Rect(500, 245, 280, 80)

    def _ensure_fonts(self):
        if self._font is None:
            self._font  = pygame.font.SysFont("consolas", 20, bold=True)
            self._font_s= pygame.font.SysFont("consolas", 15)

    # ------------------------------------------------------------------
    def handle_event(self, event):
        self.followers_ov.handle_event(event)
        self.ranks_ov.handle_event(event)
        self.inventory_ov.handle_event(event)
        if self._minigame:
            result = self._minigame.handle_event(event)
            if result == "complete":
                reward = self._calc_reward()
                self.player.earn(reward)
                # Progresso de missoes
                self.player.m1_progress = min(self.player.m1_progress + 1, 10)
                self.player.m2_work_done = True
                self.player.save()
                self.dialog.show(self.loc.get("work_complete", reward=reward))
                self._minigame = None
            elif result == "quit":
                self._minigame = None
            return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.player.save()
                self.switch_to("game_world")
            if event.key in (pygame.K_e, pygame.K_RETURN) and self._near_desk:
                self._minigame = VideoEditing(self.player.days, self.loc)

    def _calc_reward(self):
        base  = 100
        bonus = 20 if self.player.computer == "new" else 0
        day   = self.player.days
        return base + bonus + (day - 1) * 10

    # ------------------------------------------------------------------
    def update(self, dt):
        self.followers_ov.update(dt)
        self.ranks_ov.update(dt)
        self.inventory_ov.update(dt)
        self.dialog.update(dt)
        self._anim += dt

        if self._minigame:
            self._minigame.update(dt)
            return

        keys = pygame.key.get_pressed()
        dx = dy = 0
        if keys[pygame.K_LEFT]  or keys[pygame.K_a]: dx -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]: dx += 1
        if keys[pygame.K_UP]    or keys[pygame.K_w]: dy -= 1
        if keys[pygame.K_DOWN]  or keys[pygame.K_s]: dy += 1

        self._moving = (dx != 0 or dy != 0)
        if self._moving:
            self._walk_timer += dt
            if self._walk_timer >= 0.15:
                self._walk_frame = (self._walk_frame + 1) % 4
                self._walk_timer = 0.0
        if dx != 0 and dy != 0:
            dx *= 0.707; dy *= 0.707

        # Jogador restrito à area em frente ao computador
        self.px = max(390, min(890, self.px + dx * SPEED * dt))
        self.py = max(310, min(SCREEN_HEIGHT - 40, self.py + dy * SPEED * dt))

        pr = pygame.Rect(self.px-16, self.py-16, 32, 32)
        self._near_desk = self.desk_rect.inflate(60, 60).colliderect(pr)

    # ------------------------------------------------------------------
    def draw(self, screen):
        self._ensure_fonts()

        t = self._anim

        # === FUNDO GERAL (paredes laterais escuras) ===
        screen.fill((48, 42, 38))

        # === PAREDE BRANCA (toda a largura da tela) ===
        pygame.draw.rect(screen, (232, 228, 220), (0, 0, SCREEN_WIDTH, 270))
        # Rodape da parede
        pygame.draw.rect(screen, (190, 185, 175), (0, 255, SCREEN_WIDTH, 15))

        # === POSTER "WORK HARD" na parede branca (esquerda) ===
        pygame.draw.rect(screen, (15, 12, 20),  (400, 55, 110, 140), border_radius=4)
        pygame.draw.rect(screen, (200, 40, 40), (400, 55, 110, 140), 3, border_radius=4)
        wh = self._font_s.render("WORK", True, (220, 50, 50))
        hd = self._font_s.render("HARD", True, (220, 50, 50))
        gt = self._font_s.render(">_",   True, (0, 200, 80))
        screen.blit(wh, (418, 80))
        screen.blit(hd, (418, 105))
        screen.blit(gt, (418, 140))
        # Linha decorativa no poster
        pygame.draw.line(screen, (200, 40, 40), (410, 170), (500, 170), 2)
        hs2 = self._font_s.render("GRIND", True, (180, 35, 35))
        screen.blit(hs2, (418, 175))

        # === POSTER "FOCO" na parede branca (direita) ===
        pygame.draw.rect(screen, (10, 15, 30),  (780, 55, 110, 140), border_radius=4)
        pygame.draw.rect(screen, (40, 80, 200), (780, 55, 110, 140), 3, border_radius=4)
        f1 = self._font_s.render("STAY",   True, (80, 140, 255))
        f2 = self._font_s.render("IN THE", True, (80, 140, 255))
        f3 = self._font_s.render("ZONE.",  True, (80, 140, 255))
        screen.blit(f1, (796, 80))
        screen.blit(f2, (791, 105))
        screen.blit(f3, (796, 130))
        pygame.draw.line(screen, (40, 80, 200), (790, 160), (880, 160), 2)
        hz = self._font_s.render("FOCUS", True, (40, 80, 200))
        screen.blit(hz, (800, 168))

        # === CHAO ===
        pygame.draw.rect(screen, (75, 65, 52), (0, SCREEN_HEIGHT-230, SCREEN_WIDTH, 230))
        pygame.draw.rect(screen, (62, 54, 42), (0, SCREEN_HEIGHT-230, SCREEN_WIDTH, 5))
        for i in range(0, SCREEN_WIDTH, 80):
            pygame.draw.line(screen, (68, 58, 46),
                             (i, SCREEN_HEIGHT-230), (i, SCREEN_HEIGHT), 1)

        # === 3 ESTACOES DE TRABALHO ===
        # Posicoes das mesas: esquerda, centro (jogador), direita
        stations = [
            {"x": 80,  "player": False, "hair": (80, 50, 20),  "body": (160, 60, 60)},
            {"x": 500, "player": True,  "hair": None,           "body": None},
            {"x": 920, "player": False, "hair": (30, 60, 120),  "body": (50, 120, 80)},
        ]

        for st in stations:
            sx = st["x"]
            self._draw_workstation(screen, sx, t, st["player"])
            if not st["player"]:
                self._draw_coworker(screen, sx + 140, 370, st["hair"], st["body"], t)

        # Destaque e dica (mesa do meio)
        if self._near_desk:
            pygame.draw.rect(screen, YELLOW, self.desk_rect, 3, border_radius=4)
            hint = self.loc.get("work_prompt")
            hs   = self._font.render(hint, True, WHITE)
            hx   = SCREEN_WIDTH//2 - hs.get_width()//2
            bg   = pygame.Surface((hs.get_width()+16, hs.get_height()+8), pygame.SRCALPHA)
            bg.fill((0,0,0,160))
            screen.blit(bg, (hx-8, SCREEN_HEIGHT//2 + 80))
            screen.blit(hs, (hx,   SCREEN_HEIGHT//2 + 84))

        # Jogador
        if not self._minigame:
            self._draw_player(screen, int(self.px), int(self.py))

        # Titulo
        title = self._font.render(self.loc.get("scene_work"), True, LIGHT_GRAY)
        screen.blit(title, (SCREEN_WIDTH//2 - title.get_width()//2, 12))

        back = self._font_s.render(self.loc.get("esc_back"), True, GRAY)
        screen.blit(back, (10, SCREEN_HEIGHT - 28))
        q_hint = self._font_s.render(self.loc.get("j_canal"), True, LIGHT_GRAY)
        screen.blit(q_hint, (SCREEN_WIDTH - q_hint.get_width() - 10, SCREEN_HEIGHT - 28))
        l_hint = self._font_s.render(self.loc.get("l_inventory"), True, LIGHT_GRAY)
        screen.blit(l_hint, (SCREEN_WIDTH - l_hint.get_width() - 10, SCREEN_HEIGHT - 68))
        g_hint = self._font_s.render(self.loc.get("g_ranks"), True, LIGHT_GRAY)
        screen.blit(g_hint, (SCREEN_WIDTH - g_hint.get_width() - 10, SCREEN_HEIGHT - 48))

        # Minigame por cima
        if self._minigame:
            self._minigame.draw(screen)

        self.followers_ov.draw(screen)
        self.ranks_ov.draw(screen)
        self.inventory_ov.draw(screen)
        self.hud.draw(screen)
        self.dialog.draw(screen)

    def _draw_workstation(self, screen, x, t, is_player):
        """Desenha mesa + monitor + cadeira + teclado + mouse numa estacao."""
        # Mesa
        pygame.draw.rect(screen, (55, 38, 20), (x, 245, 280, 28), border_radius=4)
        pygame.draw.rect(screen, (75, 54, 30), (x, 245, 280, 10), border_radius=4)
        pygame.draw.rect(screen, (42, 28, 14), (x+8,  270, 12, 60))
        pygame.draw.rect(screen, (42, 28, 14), (x+260, 270, 12, 60))

        # Cadeira
        ch_c = (28, 28, 45) if is_player else (35, 30, 28)
        pygame.draw.rect(screen, ch_c, (x+85, 275, 110, 14), border_radius=4)
        pygame.draw.rect(screen, ch_c, (x+98, 258,  84, 20), border_radius=4)
        pygame.draw.rect(screen, tuple(max(0,c-8) for c in ch_c), (x+98, 258, 84, 6), border_radius=4)
        for cx2 in [x+92, x+188]:
            pygame.draw.rect(screen, DARK_GRAY, (cx2, 288, 6, 22))
        for cx2 in [x+86, x+112, x+138, x+164]:
            pygame.draw.circle(screen, GRAY, (cx2, 312), 5)
            pygame.draw.circle(screen, (100,100,120), (cx2, 312), 2)

        # Monitor
        mon_c = (38, 38, 50)
        pygame.draw.rect(screen, mon_c, (x+70, 168, 140, 82), border_radius=7)
        pygame.draw.rect(screen, (8, 16, 42), (x+77, 174, 126, 70))

        if is_player:
            # Tela do jogador: animada colorida
            for i in range(5):
                c_val = int(80 + 100 * abs(math.sin(t + i * 0.6)))
                pygame.draw.rect(screen, (0, int(c_val*0.3), c_val),
                                 (x+80, 177+i*12, 120, 10))
        else:
            # Telas dos colegas: conteudo estatico diferente
            contents = [
                [(220, 60, 60), (180, 40, 40), (200, 50, 50)],   # vermelho/video
                [(40, 180, 80), (30, 140, 60), (35, 160, 70)],   # verde/codigo
            ]
            idx = 0 if x < 500 else 1
            for i in range(5):
                c_val = int(60 + 60 * abs(math.sin(t*0.4 + i * 0.8)))
                base  = contents[idx][i % 3]
                c     = tuple(min(255, int(v * c_val/120)) for v in base)
                pygame.draw.rect(screen, c, (x+80, 177+i*12, 120, 10))

        # Suporte do monitor
        pygame.draw.rect(screen, mon_c, (x+128, 248, 24, 8))
        pygame.draw.rect(screen, mon_c, (x+112, 255, 56,  5), border_radius=2)

        # Teclado
        kb_c = (32, 30, 42)
        pygame.draw.rect(screen, kb_c, (x+48, 256, 184, 18), border_radius=3)
        for ki in range(14):
            key_c = (55, 52, 68) if is_player else (48, 44, 58)
            pygame.draw.rect(screen, key_c, (x+52+ki*12, 258, 10, 13), border_radius=2)

        # Mouse
        pygame.draw.rect(screen, (22, 20, 32), (x+240, 252, 30, 14), border_radius=4)
        pygame.draw.ellipse(screen, (35, 32, 48), (x+246, 246, 18, 16))
        pygame.draw.line(screen, (60,58,75), (x+255, 246), (x+255, 260), 1)

        # Copo de cafe na mesa (colegas)
        if not is_player:
            cx3 = x + 22
            pygame.draw.rect(screen, (180, 100, 60), (cx3, 238, 16, 20), border_radius=3)
            pygame.draw.rect(screen, (200, 120, 80), (cx3-2, 236, 20, 5), border_radius=2)
            # Vapor
            for vi in range(2):
                vy = 220 + int(math.sin(t*2 + vi*1.5) * 4)
                pygame.draw.arc(screen, (200, 200, 200),
                                pygame.Rect(cx3+2+vi*6, vy, 8, 12), 0, math.pi, 1)

    def _draw_coworker(self, screen, x, y, hair_c, body_c, t):
        """NPC colega sentado, digitando."""
        skin = (255, 205, 160)
        # Pernas (sentado)
        pygame.draw.rect(screen, (40, 35, 55), (x-20, y+8, 16, 12), border_radius=3)
        pygame.draw.rect(screen, (40, 35, 55), (x+4,  y+8, 16, 12), border_radius=3)
        # Corpo
        pygame.draw.rect(screen, body_c, (x-22, y-20, 44, 30), border_radius=6)
        pygame.draw.rect(screen, tuple(min(255,c+30) for c in body_c),
                         (x-22, y-20, 44, 7), border_radius=6)
        # Bracos digitando (leve bob)
        arm_off = int(math.sin(t * 4) * 2)
        pygame.draw.rect(screen, body_c, (x-32, y-14, 12, 20+arm_off), border_radius=4)
        pygame.draw.rect(screen, body_c, (x+20, y-14, 12, 20-arm_off), border_radius=4)
        pygame.draw.ellipse(screen, skin, (x-38, y+4+arm_off, 14, 8))
        pygame.draw.ellipse(screen, skin, (x+24, y+4-arm_off, 14, 8))
        # Cabeca
        pygame.draw.circle(screen, skin, (x, y-34), 16)
        # Cabelo
        pygame.draw.rect(screen, hair_c, (x-16, y-50, 32, 12), border_radius=6)
        pygame.draw.rect(screen, hair_c, (x-16, y-50,  9, 18), border_radius=4)
        # Olhos (olhando para o monitor)
        pygame.draw.circle(screen, (40, 35, 50), (x-5, y-34), 3)
        pygame.draw.circle(screen, (40, 35, 50), (x+5, y-34), 3)
        pygame.draw.circle(screen, WHITE, (x-4, y-35), 1)
        pygame.draw.circle(screen, WHITE, (x+6, y-35), 1)

    def _draw_player(self, screen, x, y):
        offset = [0, 8, 0, -8][self._walk_frame] if self._moving else 0
        skin = (255, 210, 170); body = (60, 100, 180)
        legs = (40, 40, 80);    hair = (60, 40, 20)
        shoe = (25, 25, 45)
        # Sombra
        pygame.draw.ellipse(screen, (0, 0, 0), (x-22, y+30, 44, 12))
        # Pernas
        pygame.draw.rect(screen, legs, (x-16, y+12, 13, 20+offset), border_radius=4)
        pygame.draw.rect(screen, legs, (x+3,  y+12, 13, 20-offset), border_radius=4)
        # Sapatos
        pygame.draw.rect(screen, shoe, (x-18, y+30+offset, 15, 8), border_radius=3)
        pygame.draw.rect(screen, shoe, (x+1,  y+30-offset, 15, 8), border_radius=3)
        # Corpo
        pygame.draw.rect(screen, body, (x-18, y-16, 36, 30), border_radius=6)
        pygame.draw.rect(screen, tuple(max(0,c-20) for c in body),
                         (x-18, y-16, 36, 5), border_radius=6)
        # Bolso
        pygame.draw.rect(screen, tuple(max(0,c-15) for c in body),
                         (x+4, y-5, 10, 8), border_radius=2)
        # Bracos
        pygame.draw.rect(screen, body, (x-26, y-14, 10, 22), border_radius=4)
        pygame.draw.rect(screen, body, (x+16, y-14, 10, 22), border_radius=4)
        # Cabeca
        pygame.draw.circle(screen, skin, (x, y-28), 18)
        # Cabelo
        pygame.draw.rect(screen, hair, (x-18, y-46, 36, 14), border_radius=6)
        pygame.draw.rect(screen, hair, (x-18, y-46, 10, 22), border_radius=4)
        # Olhos
        pygame.draw.circle(screen, (40, 40, 40), (x-6, y-28), 3)
        pygame.draw.circle(screen, (40, 40, 40), (x+6, y-28), 3)
        pygame.draw.circle(screen, WHITE,         (x-5, y-29), 1)
        pygame.draw.circle(screen, WHITE,         (x+7, y-29), 1)
        # Boca
        pygame.draw.arc(screen, (180, 100, 100),
                        pygame.Rect(x-5, y-22, 10, 6), 3.14, 6.28, 2)
