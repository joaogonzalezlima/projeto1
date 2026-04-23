import pygame, math, random
from game.scenes.base_scene import BaseScene
from game.constants import *
from game.ui.hud import HUD
from game.ui.dialog import Dialog
from game.ui.followers_overlay import FollowersOverlay
from game.ui.ranks_overlay import RanksOverlay
from game.ui.inventory_overlay import InventoryOverlay
from game.minigames.home_gaming import HomeGaming

SPEED = 180

class HouseScene(BaseScene):
    def __init__(self, manager):
        super().__init__(manager)
        self.hud    = HUD(self.player, self.loc)
        self.dialog = Dialog()
        self.followers_ov = FollowersOverlay(self.player, self.loc)
        self.ranks_ov = RanksOverlay(self.player, self.loc)
        self.inventory_ov = InventoryOverlay(self.player, self.loc)
        self._font  = None
        self._font_s= None
        self._font_xs = None

        self.furniture = [
            {"id": "bed",    "rect": pygame.Rect(30,  380, 200, 110)},
            {"id": "fridge", "rect": pygame.Rect(1080, 200, 110, 200)},
            {"id": "pc",     "rect": pygame.Rect(430, 310, 200, 120)},
        ]

        self.px = 640.0
        self.py = 500.0
        self._near = None
        self._walk_frame = 0
        self._walk_timer = 0.0
        self._moving     = False
        self._anim       = 0.0
        self._rgb_hue    = 0.0
        self._interact_cooldown = 0.0
        self._minigame = None

        # Estrelas para a janela
        random.seed(42)
        self._stars = [(random.randint(760, 950), random.randint(80, 200)) for _ in range(30)]

    def _ensure_fonts(self):
        if self._font is None:
            self._font   = pygame.font.SysFont("consolas", 20, bold=True)
            self._font_s = pygame.font.SysFont("consolas", 15, bold=True)
            self._font_xs= pygame.font.SysFont("consolas", 12)

    def handle_event(self, event):
        self.followers_ov.handle_event(event)
        self.ranks_ov.handle_event(event)
        self.inventory_ov.handle_event(event)

        # Minigame consome os eventos primeiro
        if self._minigame:
            result = self._minigame.handle_event(event)
            if result == "complete":
                if self.player.followers >= 2500000:  # Sureal
                    gained = 150
                elif self.player.followers >= 100000: # Estrela do Web
                    gained = 100
                else:
                    gained = 15
                self.player.followers += gained
                # Progresso de missao 2
                self.player.m2_home = min(self.player.m2_home + 1, 5)
                self.player.save()
                self.dialog.show(self.loc.get("followers_gained", gained=gained))
                self._minigame = None
            elif result == "quit":
                self._minigame = None
            return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.player.save()
                self.switch_to("game_world")
            if event.key in (pygame.K_e, pygame.K_RETURN) and self._near:
                if self._interact_cooldown <= 0:
                    self._interact(self._near)
                    self._interact_cooldown = 1.0

    def _interact(self, fid):
        p = self.player
        if fid == "bed":
            p.next_day()
            p.wake_up()   # ativa o dia por 10 minutos
            p.save()
            self.dialog.show(self.loc.get("slept", day=p.days))
        elif fid == "fridge":
            if p.spend(10):
                p.eat(20)
                p.save()
                self.dialog.show(self.loc.get("fridge_ate"))
            else:
                self.dialog.show(self.loc.get("fridge_no_money"))
        elif fid == "pc":
            self._minigame = HomeGaming(self.player, self.loc)

    def update(self, dt):
        self.followers_ov.update(dt)
        self.ranks_ov.update(dt)
        self.inventory_ov.update(dt)
        self.dialog.update(dt)
        self._anim    += dt
        self._rgb_hue += dt * 60
        if self._interact_cooldown > 0:
            self._interact_cooldown -= dt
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

        self.px = max(20, min(SCREEN_WIDTH  - 20, self.px + dx * SPEED * dt))
        self.py = max(300, min(SCREEN_HEIGHT - 40, self.py + dy * SPEED * dt))

        pr = pygame.Rect(self.px-16, self.py-16, 32, 32)
        self._near = None
        for f in self.furniture:
            if f["rect"].inflate(60, 60).colliderect(pr):
                self._near = f["id"]
                break

    def draw(self, screen):
        self._ensure_fonts()
        is_day = (self.player.time_of_day == "day")

        # === FUNDO: muda conforme dia/noite ===
        if is_day:
            wall_top = (80, 90, 120)
            wall_bot = (95, 105, 135)
            floor_c  = (70, 55, 38)
            rug1     = (100, 75, 55)
            rug2     = (115, 88, 65)
            rug_line = (130, 100, 75)
        else:
            wall_top = (22, 20, 45)
            wall_bot = (32, 28, 55)
            floor_c  = (35, 28, 22)
            rug1     = (45, 35, 75)
            rug2     = (55, 43, 90)
            rug_line = (65, 53, 100)

        screen.fill(wall_top)
        for i in range(280):
            alpha = i / 280
            c = (int(wall_top[0] + alpha*(wall_bot[0]-wall_top[0])),
                 int(wall_top[1] + alpha*(wall_bot[1]-wall_top[1])),
                 int(wall_top[2] + alpha*(wall_bot[2]-wall_top[2])))
            pygame.draw.line(screen, c, (0, i), (SCREEN_WIDTH, i))

        # Chao
        pygame.draw.rect(screen, floor_c, (0, 490, SCREEN_WIDTH, SCREEN_HEIGHT - 490))
        # Tapete
        pygame.draw.rect(screen, rug1, (300, 500, 600, 160), border_radius=8)
        pygame.draw.rect(screen, rug2, (310, 508, 580, 144), border_radius=6)
        for i in range(0, 580, 40):
            pygame.draw.line(screen, rug_line, (310+i, 510), (310+i, 650), 1)
        for i in range(0, 144, 30):
            pygame.draw.line(screen, rug_line, (310, 510+i), (890, 510+i), 1)

        # Rodape
        pygame.draw.rect(screen, (30, 25, 15), (0, 488, SCREEN_WIDTH, 6))

        # Timer do dia (barra discreta no topo)
        if is_day:
            bar_w = int((self.player.day_timer / 600.0) * 300)
            pygame.draw.rect(screen, (60, 50, 30), (SCREEN_WIDTH//2 - 152, 6, 304, 10), border_radius=5)
            pygame.draw.rect(screen, (255, 200, 50), (SCREEN_WIDTH//2 - 150, 7, bar_w, 8), border_radius=5)
            mins = int(self.player.day_timer // 60)
            secs = int(self.player.day_timer % 60)
            timer_txt = self._font_s.render(f"☀ {mins:02d}:{secs:02d}", True, (255, 220, 80))
            screen.blit(timer_txt, (SCREEN_WIDTH//2 + 158, 2))

        # === LAMPADA NO TETO ===
        self._draw_lamp(screen, is_day)

        # === JANELA (centro-direita) ===
        self._draw_window(screen, 760, 60, 220, 160, is_day)

        # === PRATELEIRA ===
        self._draw_shelf(screen, 430, 110)

        # === POSTERS ===
        self._draw_poster_hack(screen, 50, 80)
        self._draw_poster_trust(screen, 240, 80)

        # === CAMA ===
        self._draw_bed(screen)

        # === SETUP GAMER (mesa + PC) ===
        self._draw_desk_setup(screen)

        # === TELEVISAO ANTIGA ===
        self._draw_tv(screen, 830, 380)

        # === GELADEIRA ===
        self._draw_fridge(screen)

        # === GLOW RGB sob a mesa ===
        self._draw_rgb_glow(screen)

        # === DESTAQUE ZONA PROXIMA ===
        if self._near:
            hints = {
                "bed":    "sleep_prompt",
                "fridge": "fridge_prompt",
                "pc":     "press_e_interact",
            }
            hint = self.loc.get(hints.get(self._near, "press_e_interact"))
            hs   = self._font.render(hint, True, WHITE)
            hx   = SCREEN_WIDTH//2 - hs.get_width()//2
            bg   = pygame.Surface((hs.get_width()+20, hs.get_height()+10), pygame.SRCALPHA)
            bg.fill((0, 0, 0, 180))
            screen.blit(bg, (hx-10, SCREEN_HEIGHT//2 + 50))
            screen.blit(hs, (hx, SCREEN_HEIGHT//2 + 55))

        # === JOGADOR ===
        self._draw_player(screen, int(self.px), int(self.py))

        # Titulo
        title = self._font.render(self.loc.get("scene_house"), True, (120, 110, 180))
        screen.blit(title, (SCREEN_WIDTH//2 - title.get_width()//2, 14))

        back = self._font_s.render(self.loc.get("esc_back"), True, (80, 75, 110))
        screen.blit(back, (10, SCREEN_HEIGHT - 28))
        q_hint = self._font_s.render(self.loc.get("j_canal"), True, (80, 75, 110))
        screen.blit(q_hint, (SCREEN_WIDTH - q_hint.get_width() - 10, SCREEN_HEIGHT - 28))
        l_hint = self._font_s.render(self.loc.get("l_inventory"), True, (80, 75, 110))
        screen.blit(l_hint, (SCREEN_WIDTH - l_hint.get_width() - 10, SCREEN_HEIGHT - 70))
        g_hint = self._font_s.render(self.loc.get("g_ranks"), True, (80, 75, 110))
        screen.blit(g_hint, (SCREEN_WIDTH - g_hint.get_width() - 10, SCREEN_HEIGHT - 50))

        if self._minigame:
            self._minigame.draw(screen)

        self.followers_ov.draw(screen)
        self.ranks_ov.draw(screen)
        self.inventory_ov.draw(screen)
        self.hud.draw(screen)
        self.dialog.draw(screen)

    # ------------------------------------------------------------------ DRAWS

    def _draw_lamp(self, screen, is_day=False):
        cx = SCREEN_WIDTH // 2
        pygame.draw.line(screen, (50, 45, 60), (cx, 0), (cx, 55), 3)
        pygame.draw.polygon(screen, (60, 55, 70),
                            [(cx-28, 55), (cx+28, 55), (cx+18, 80), (cx-18, 80)])
        pygame.draw.polygon(screen, (80, 75, 90),
                            [(cx-26, 57), (cx+26, 57), (cx+16, 78), (cx-16, 78)])
        t = self._anim
        # De dia a lampada fica apagada (glow fraco); de noite brilha forte
        if is_day:
            bright = 120
            glow_alpha_mult = 0.3
        else:
            bright = int(200 + math.sin(t * 0.5) * 20)
            glow_alpha_mult = 1.0
        glow_surf = pygame.Surface((300, 300), pygame.SRCALPHA)
        for r in range(150, 0, -10):
            alpha = int((150 - r) / 150 * 35 * glow_alpha_mult)
            pygame.draw.circle(glow_surf, (bright, bright-20, 0, alpha), (150, 0), r)
        screen.blit(glow_surf, (cx - 150, 80))
        pygame.draw.circle(screen, (bright, bright-10, 60), (cx, 78), 10)
        pygame.draw.circle(screen, (255, 255, 200) if not is_day else (180, 170, 150), (cx, 78), 5)

    def _draw_window(self, screen, x, y, w, h, is_day=False):
        # Moldura
        pygame.draw.rect(screen, (50, 40, 28), (x-10, y-10, w+20, h+20), border_radius=4)

        if is_day:
            # CEU DE DIA — azul claro com nuvens e sol
            # Gradiente do ceu
            for i in range(h):
                t = i / h
                r = int(100 + t * 80)
                g = int(160 + t * 60)
                b = int(240 - t * 40)
                pygame.draw.line(screen, (r, g, b), (x, y+i), (x+w, y+i))

            # Sol
            sx, sy = x + w - 40, y + 30
            pygame.draw.circle(screen, (255, 230, 80), (sx, sy), 20)
            pygame.draw.circle(screen, (255, 250, 150), (sx, sy), 14)
            # Raios do sol
            for i in range(8):
                ang = math.radians(i * 45 + self._anim * 20)
                rx1 = sx + int(math.cos(ang) * 24)
                ry1 = sy + int(math.sin(ang) * 24)
                rx2 = sx + int(math.cos(ang) * 32)
                ry2 = sy + int(math.sin(ang) * 32)
                pygame.draw.line(screen, (255, 210, 60), (rx1, ry1), (rx2, ry2), 2)

            # Nuvens
            for cx2, cy2, cw in [(x+20, y+25, 50), (x+80, y+15, 70), (x+150, y+35, 45)]:
                for ox, oy, cr in [(0,0,14),(16,0,18),(32,0,14),(8,-10,12),(24,-10,12)]:
                    pygame.draw.circle(screen, (240, 245, 255), (cx2+ox, cy2+oy), cr)

            # Cidade de dia (predios mais claros)
            buildings = [
                (x+10, 30, 20, 80), (x+32, 20, 25, 90), (x+60, 40, 18, 70),
                (x+82, 15, 30, 95), (x+115, 35, 22, 75), (x+140, 25, 18, 85),
                (x+162, 45, 20, 65), (x+185, 30, 25, 80)
            ]
            for bx, boff, bw, bh in buildings:
                pygame.draw.rect(screen, (140, 150, 170), (bx, y+h-bh+boff, bw, bh))
                pygame.draw.rect(screen, (160, 170, 190), (bx, y+h-bh+boff, bw, 5))

        else:
            # CEU DE NOITE — escuro com cidade iluminada
            pygame.draw.rect(screen, (8, 12, 35), (x, y, w, h))
            # Lua crescente
            pygame.draw.circle(screen, (220, 220, 180), (x+w-45, y+30), 22)
            pygame.draw.circle(screen, (8, 12, 35),     (x+w-38, y+25), 18)
            # Estrelas
            for sx2, sy2 in self._stars:
                if x <= sx2 <= x+w and y <= sy2 <= y+h:
                    blink = abs(math.sin(self._anim * 2 + sx2 * 0.1))
                    c = int(150 + blink * 105)
                    pygame.draw.circle(screen, (c, c, c), (sx2, sy2), 1)
            # Skyline noturna
            buildings = [
                (x+10, 30, 20, 80), (x+32, 20, 25, 90), (x+60, 40, 18, 70),
                (x+82, 15, 30, 95), (x+115, 35, 22, 75), (x+140, 25, 18, 85),
                (x+162, 45, 20, 65), (x+185, 30, 25, 80)
            ]
            for bx, boff, bw, bh in buildings:
                pygame.draw.rect(screen, (18, 22, 45), (bx, y+h-bh+boff, bw, bh))
                for wy in range(y+h-bh+boff+5, y+h-5, 12):
                    for wxi in range(bx+3, bx+bw-3, 8):
                        if random.Random(wxi*wy).random() > 0.4:
                            wc = random.Random(wxi+wy).choice(
                                [(255,220,80),(100,180,255),(255,140,60)])
                            pygame.draw.rect(screen, wc, (wxi, wy, 4, 5))

        # Venezianas (mesmo nos dois modos)
        pygame.draw.rect(screen, (50, 40, 28), (x-10, y-10, w+20, 8))
        for i in range(0, h+20, 14):
            pygame.draw.line(screen, (45, 36, 25), (x-10, y-10+i), (x+w+10, y-10+i), 2)
        # Borda
        pygame.draw.rect(screen, (40, 32, 20), (x-10, y-10, w+20, h+20), 3, border_radius=4)

    def _draw_shelf(self, screen, x, y):
        # Prateleira
        pygame.draw.rect(screen, (55, 40, 25), (x, y+80, 320, 12), border_radius=3)
        pygame.draw.rect(screen, (70, 52, 32), (x, y+78, 320, 6), border_radius=3)
        # Suportes
        pygame.draw.rect(screen, (45, 33, 20), (x+10, y+88, 8, 30))
        pygame.draw.rect(screen, (45, 33, 20), (x+300, y+88, 8, 30))

        # Livros
        book_colors = [(180,40,40),(40,100,180),(40,160,80),(160,120,40),(140,40,160),(180,80,40)]
        bx = x + 15
        for i, bc in enumerate(book_colors):
            bw = random.Random(i*7).randint(14, 22)
            pygame.draw.rect(screen, bc, (bx, y+46, bw, 34), border_radius=2)
            pygame.draw.rect(screen, tuple(min(255,c+40) for c in bc), (bx, y+46, bw, 4), border_radius=2)
            bx += bw + 3

        # Planta
        px2, py2 = x + 195, y + 42
        pygame.draw.rect(screen, (80, 55, 35), (px2, py2+18, 22, 20), border_radius=3)
        pygame.draw.rect(screen, (60, 40, 25), (px2, py2+18, 22, 6), border_radius=3)
        for i in range(6):
            ang = math.radians(i * 60 + self._anim * 10)
            lx  = px2 + 11 + int(math.cos(ang) * 12)
            ly  = py2 + 14 + int(math.sin(ang) * 8)
            pygame.draw.line(screen, (40, 140, 50), (px2+11, py2+20), (lx, ly), 3)
            pygame.draw.circle(screen, (50, 170, 60), (lx, ly), 5)

        # Relogio digital
        rx, ry = x + 230, y + 44
        pygame.draw.rect(screen, (15, 15, 15), (rx, ry, 75, 32), border_radius=4)
        pygame.draw.rect(screen, (20, 20, 20), (rx+2, ry+2, 71, 28), border_radius=3)
        t_int = int(self._anim)
        hh = (2 + t_int // 60) % 24
        mm = t_int % 60
        time_str = f"{hh:02d}:{mm:02d}"
        clk = self._font_s.render(time_str, True, (0, 255, 100))
        screen.blit(clk, (rx + 8, ry + 8))

    def _draw_poster_hack(self, screen, x, y):
        pygame.draw.rect(screen, (8, 8, 8), (x, y, 150, 180), border_radius=4)
        pygame.draw.rect(screen, (0, 200, 80), (x, y, 150, 180), 2, border_radius=4)
        lines = ["STAY", "FOCUSED.", ">_", "HACK."]
        for i, ln in enumerate(lines):
            s = self._font_s.render(ln, True, (0, 220, 80))
            screen.blit(s, (x + 12, y + 20 + i * 36))

    def _draw_poster_trust(self, screen, x, y):
        pygame.draw.rect(screen, (8, 8, 12), (x, y, 150, 180), border_radius=4)
        pygame.draw.rect(screen, (140, 40, 200), (x, y, 150, 180), 2, border_radius=4)
        # Figura encapuzada
        cx2, cy2 = x + 75, y + 110
        # Capuz
        pygame.draw.circle(screen, (30, 25, 40), (cx2, cy2 - 30), 28)
        pygame.draw.ellipse(screen, (30, 25, 40), (cx2-36, cy2-15, 72, 40))
        # Olhos brilhando
        eye_glow = int(150 + math.sin(self._anim * 3) * 80)
        pygame.draw.circle(screen, (eye_glow, 0, eye_glow), (cx2-10, cy2-32), 5)
        pygame.draw.circle(screen, (eye_glow, 0, eye_glow), (cx2+10, cy2-32), 5)
        pygame.draw.circle(screen, (255, 100, 255), (cx2-10, cy2-32), 2)
        pygame.draw.circle(screen, (255, 100, 255), (cx2+10, cy2-32), 2)
        t1 = self._font_s.render("TRUST", True, (180, 80, 255))
        t2 = self._font_s.render("NO ONE", True, (180, 80, 255))
        screen.blit(t1, (x + 75 - t1.get_width()//2, y + 12))
        screen.blit(t2, (x + 75 - t2.get_width()//2, y + 155))

    def _draw_bed(self, screen):
        # Cabeceira
        pygame.draw.rect(screen, (50, 35, 20), (28, 340, 210, 60), border_radius=6)
        pygame.draw.rect(screen, (65, 46, 28), (34, 344, 198, 52), border_radius=5)
        # Base
        pygame.draw.rect(screen, (40, 28, 16), (28, 390, 210, 100), border_radius=4)
        # Colchao
        pygame.draw.rect(screen, (35, 50, 40), (32, 392, 202, 92), border_radius=4)
        # Coberta (verde)
        pygame.draw.rect(screen, (40, 100, 55), (32, 410, 202, 70), border_radius=4)
        pygame.draw.rect(screen, (35, 88, 48), (32, 410, 202, 8), border_radius=4)
        # Detalhe da coberta
        for i in range(0, 200, 30):
            pygame.draw.line(screen, (45, 110, 60), (34+i, 420), (34+i, 478), 1)
        # Travesseiro
        pygame.draw.rect(screen, (210, 210, 225), (38, 393, 90, 18), border_radius=4)
        pygame.draw.rect(screen, (195, 195, 210), (40, 395, 86, 14), border_radius=3)
        # Pés da cama
        for fx in [35, 220]:
            pygame.draw.rect(screen, (30, 20, 10), (fx, 488, 14, 14), border_radius=2)

    def _draw_desk_setup(self, screen):
        p = self.player
        # Mesa
        pygame.draw.rect(screen, (45, 32, 18), (390, 400, 380, 20), border_radius=3)
        pygame.draw.rect(screen, (60, 44, 26), (390, 395, 380, 10), border_radius=3)
        # Gavetas
        pygame.draw.rect(screen, (38, 27, 14), (580, 415, 80, 80), border_radius=3)
        for gi in range(3):
            pygame.draw.rect(screen, (50, 36, 20), (585, 420+gi*24, 70, 18), border_radius=2)
            pygame.draw.rect(screen, (90, 70, 40), (615, 427+gi*24, 10, 4), border_radius=2)
        # Pernas da mesa
        pygame.draw.rect(screen, (35, 24, 12), (395, 415, 12, 80))
        pygame.draw.rect(screen, (35, 24, 12), (755, 415, 12, 80))

        # Cadeira gamer — abaixo da mesa (y=455+), nao sobrepoem a mesa
        if p.chair == "new":
            chair_color  = (15, 15, 25)
            accent_color = (100, 0, 180)
        else:
            chair_color  = (40, 28, 16)
            accent_color = (80, 60, 40)
        # Encosto (atras do assento, parte superior)
        pygame.draw.rect(screen, chair_color, (530, 428, 80, 58), border_radius=8)
        pygame.draw.rect(screen, accent_color,(530, 428, 80, 8),  border_radius=8)
        pygame.draw.rect(screen, accent_color,(530, 472, 80, 7),  border_radius=4)
        # Apoios de braço
        pygame.draw.rect(screen, chair_color, (518, 446, 14, 24), border_radius=4)
        pygame.draw.rect(screen, chair_color, (608, 446, 14, 24), border_radius=4)
        # Assento (frente da cadeira)
        pygame.draw.rect(screen, chair_color, (518, 468, 104, 20), border_radius=6)
        pygame.draw.rect(screen, accent_color,(518, 468, 104, 5),  border_radius=6)
        # Pernas + rodas
        for cx2 in [528, 558, 612]:
            pygame.draw.rect(screen, (20, 20, 25), (cx2, 486, 6, 20))
        for cx2 in [522, 550, 574, 606]:
            pygame.draw.circle(screen, (40, 40, 50), (cx2, 508), 6)
            pygame.draw.circle(screen, (70, 70, 80), (cx2, 508), 3)

        # Headphone (pendurado no canto esquerdo da mesa)
        pygame.draw.arc(screen, (20, 18, 28), pygame.Rect(395, 330, 55, 36),
                        math.pi, 2*math.pi, 6)
        pygame.draw.circle(screen, (25, 22, 35), (397, 350), 11)
        pygame.draw.circle(screen, (25, 22, 35), (448, 350), 11)
        pygame.draw.circle(screen, (0, 200, 150), (397, 350), 5)
        pygame.draw.circle(screen, (0, 200, 150), (448, 350), 5)

        # Monitor (ou dois se PC novo) — centralizados na mesa
        if p.computer == "new":
            self._draw_monitor_new(screen, 430, 275)
            self._draw_monitor_new(screen, 618, 285, small=True)
        else:
            self._draw_monitor_old(screen, 460, 270)

        # Teclado — logo abaixo do monitor, dentro da mesa
        kb_color = (18, 16, 26) if p.computer == "new" else (50, 45, 40)
        pygame.draw.rect(screen, kb_color, (445, 392, 170, 14), border_radius=3)
        for ki in range(13):
            kc = self._rgb_color(ki * 25) if p.computer == "new" else (80, 75, 70)
            pygame.draw.rect(screen, kc, (448+ki*12, 394, 10, 10), border_radius=2)

        # Mouse pad — ao lado direito do teclado
        pygame.draw.rect(screen, (20, 18, 28), (622, 388, 80, 14), border_radius=4)
        # Mouse
        pygame.draw.ellipse(screen, (30, 28, 42), (640, 380, 28, 16))
        pygame.draw.line(screen, (60, 60, 80), (654, 380), (654, 394), 1)

        # Torre do PC — encostada na perna direita da mesa, ao lado do teclado
        if p.computer == "new":
            self._draw_pc_tower_rgb(screen, 710, 305)
        else:
            self._draw_pc_tower_old(screen, 712, 322)

    def _draw_monitor_old(self, screen, x, y):
        # CRT
        pygame.draw.rect(screen, (60, 58, 65), (x, y, 130, 100), border_radius=6)
        pygame.draw.rect(screen, (15, 25, 15), (x+6, y+6, 118, 82))
        # Scan lines
        for i in range(0, 82, 4):
            pygame.draw.line(screen, (0, 0, 0), (x+6, y+6+i), (x+124, y+6+i), 1)
        # Texto verde no monitor
        lines = ["> SISTEMA OK", "_ MEMORIA: 64MB", "> CARREGANDO.."]
        for i, ln in enumerate(lines):
            s = self._font_xs.render(ln, True, (0, int(180+math.sin(self._anim+i)*40), 0))
            screen.blit(s, (x+8, y+12+i*22))
        # Base CRT
        pygame.draw.rect(screen, (50, 48, 55), (x+40, y+100, 50, 10))
        pygame.draw.rect(screen, (45, 43, 50), (x+30, y+108, 70, 8), border_radius=3)

    def _draw_monitor_new(self, screen, x, y, small=False):
        w = 170 if not small else 120
        h = 110 if not small else 80
        # Moldura fina
        pygame.draw.rect(screen, (20, 20, 28), (x, y, w, h), border_radius=6)
        pygame.draw.rect(screen, (8, 15, 40),  (x+4, y+4, w-8, h-8))
        # Conteudo da tela
        if not small:
            pygame.draw.rect(screen, (0, 20, 5), (x+4, y+4, w-8, h-8))
            lines = ["> SISTEMA ONLINE", "_ RAM: 32GB DDR5", "> GPU: RTX OK", "$ FPS: 144"]
            for i, ln in enumerate(lines):
                c = (0, int(180+math.sin(self._anim*2+i)*60), int(40+math.sin(self._anim+i)*20))
                s = self._font_xs.render(ln, True, c)
                screen.blit(s, (x+8, y+8+i*22))
        else:
            # Segunda tela: jogo
            pygame.draw.rect(screen, (30, 80, 160), (x+4, y+4, w-8, h-8))
            pygame.draw.rect(screen, (20, 120, 20), (x+4, y+h-24, w-8, 20))
            # Personagem pixelado
            pygame.draw.rect(screen, (255, 200, 150), (x+50, y+40, 10, 10))
            pygame.draw.rect(screen, (60, 100, 200),  (x+48, y+49, 14, 14))
        # Suporte
        pygame.draw.rect(screen, (20, 20, 28), (x+w//2-8, y+h, 16, 8))
        pygame.draw.rect(screen, (20, 20, 28), (x+w//2-20, y+h+8, 40, 5), border_radius=2)
        # Borda RGB
        t = self._anim
        for side in range(4):
            c = self._rgb_color(int(t*60) + side*90)
            if side == 0: pygame.draw.line(screen, c, (x, y), (x+w, y), 2)
            elif side == 1: pygame.draw.line(screen, c, (x+w, y), (x+w, y+h), 2)
            elif side == 2: pygame.draw.line(screen, c, (x+w, y+h), (x, y+h), 2)
            else: pygame.draw.line(screen, c, (x, y+h), (x, y), 2)

    def _draw_pc_tower_rgb(self, screen, x, y):
        w, h = 70, 110
        pygame.draw.rect(screen, (15, 15, 22), (x, y, w, h), border_radius=5)
        pygame.draw.rect(screen, (22, 22, 32), (x+3, y+3, w-6, h-6), border_radius=4)
        # Painel lateral (vidro)
        pygame.draw.rect(screen, (25, 25, 40), (x+5, y+8, w-20, h-16), border_radius=3)
        # Fans RGB (3)
        for fi in range(3):
            fy = y + 12 + fi * 32
            fx = x + 12
            self._draw_rgb_fan(screen, fx, fy, 22, fi)
        # Power button
        pygame.draw.circle(screen, (0, 200, 100), (x+w-12, y+10), 6)
        pygame.draw.circle(screen, (0, 255, 130), (x+w-12, y+10), 3)
        # LED strip na base
        for i in range(0, w-6, 6):
            c = self._rgb_color(int(self._rgb_hue) + i*10)
            pygame.draw.rect(screen, c, (x+3+i, y+h-5, 4, 3))

    def _draw_rgb_fan(self, screen, x, y, size, offset):
        t   = self._anim + offset * 0.8
        # Aro
        pygame.draw.circle(screen, (35, 35, 50), (x+size//2, y+size//2), size//2)
        pygame.draw.circle(screen, (50, 50, 70), (x+size//2, y+size//2), size//2, 2)
        # Pas do fan girando
        for i in range(4):
            ang = t * 5 + i * (math.pi / 2)
            px2 = x + size//2 + int(math.cos(ang) * (size//2 - 4))
            py2 = y + size//2 + int(math.sin(ang) * (size//2 - 4))
            c   = self._rgb_color(int(self._rgb_hue) + i * 90 + offset * 30)
            pygame.draw.line(screen, c, (x+size//2, y+size//2), (px2, py2), 3)
        # Centro
        pygame.draw.circle(screen, (60, 60, 80), (x+size//2, y+size//2), 4)

    def _draw_pc_tower_old(self, screen, x, y):
        w, h = 60, 90
        pygame.draw.rect(screen, (55, 53, 58), (x, y, w, h), border_radius=3)
        pygame.draw.rect(screen, (45, 43, 48), (x+4, y+4, w-8, h-8), border_radius=2)
        pygame.draw.circle(screen, (0, 180, 0), (x+10, y+10), 4)
        pygame.draw.rect(screen, (35, 33, 38), (x+6, y+22, w-12, 3))
        pygame.draw.rect(screen, (30, 28, 33), (x+6, y+30, w-12, 16))
        pygame.draw.rect(screen, (35, 33, 38), (x+6, y+52, w-12, 3))

    def _draw_tv(self, screen, x, y):
        # Corpo
        pygame.draw.rect(screen, (40, 38, 45), (x, y, 160, 120), border_radius=8)
        pygame.draw.rect(screen, (30, 28, 35), (x+6, y+6, 148, 102))
        # Tela — jogo rodando
        pygame.draw.rect(screen, (30, 80, 160), (x+6, y+6, 148, 90))
        pygame.draw.rect(screen, (20, 120, 20), (x+6, y+76, 148, 20))
        # Personagem pixelado na TV
        for px2, py2, pc in [
            (x+30, y+55, (255,200,150)), (x+80, y+50, (220,80,80)), (x+130, y+58, (80,220,80))
        ]:
            pygame.draw.rect(screen, pc, (px2, py2, 8, 8))
            pygame.draw.rect(screen, (60,100,200), (px2-1, py2+7, 10, 10))
        # Antena
        pygame.draw.line(screen, (50, 48, 55), (x+80, y), (x+60, y-30), 3)
        pygame.draw.circle(screen, (60, 58, 65), (x+60, y-30), 5)
        # Suporte da TV
        pygame.draw.rect(screen, (35, 28, 20), (x-10, y+120, 180, 12), border_radius=3)
        pygame.draw.rect(screen, (30, 24, 16), (x, y+130, 160, 60), border_radius=3)

    def _draw_fridge(self, screen):
        x, y, w, h = 1080, 190, 115, 290
        # Corpo
        pygame.draw.rect(screen, (190, 195, 205), (x, y, w, h), border_radius=6)
        # Divisao congelador
        pygame.draw.rect(screen, (170, 175, 185), (x, y, w, 90), border_radius=6)
        pygame.draw.line(screen, (140, 145, 155), (x+4, y+90), (x+w-4, y+90), 2)
        # Alca superior
        pygame.draw.rect(screen, (80, 85, 95), (x+w-14, y+20, 8, 40), border_radius=4)
        # Alca inferior
        pygame.draw.rect(screen, (80, 85, 95), (x+w-14, y+110, 8, 60), border_radius=4)

        # Imans
        magnets = [
            (x+15, y+110, (220, 50, 50),  "♥"),
            (x+50, y+130, (50, 150, 220), "★"),
            (x+80, y+115, (50, 200, 80),  "●"),
            (x+20, y+165, (220, 180, 40), "!"),
            (x+60, y+170, (160, 60, 220), "?"),
        ]
        for mx, my, mc, sym in magnets:
            pygame.draw.rect(screen, mc, (mx, my, 22, 22), border_radius=4)
            pygame.draw.rect(screen, tuple(min(255,c+60) for c in mc), (mx, my, 22, 6), border_radius=4)
            s = self._font_xs.render(sym, True, WHITE)
            screen.blit(s, (mx+4, my+5))

        # Post-its
        pygame.draw.rect(screen, (255, 240, 100), (x+12, y+200, 50, 40))
        note = self._font_xs.render("BUG", True, (80, 60, 0))
        screen.blit(note, (x+18, y+215))

        # Latinha de energetico
        pygame.draw.rect(screen, (20, 20, 20), (x+w-28, y-38, 20, 36), border_radius=4)
        pygame.draw.rect(screen, (220, 200, 0), (x+w-28, y-30, 20, 14))
        bolt = self._font_xs.render("⚡", True, (20, 20, 20))
        screen.blit(bolt, (x+w-28, y-30))

        # Copo de ramen
        pygame.draw.rect(screen, (200, 50, 30), (x+w+5, y-40, 32, 40), border_radius=3)
        ramen = self._font_xs.render("ラーメン", True, WHITE)
        screen.blit(ramen, (x+w+5, y-28))
        # Palitos
        pygame.draw.line(screen, (220, 190, 140), (x+w+12, y-42), (x+w+8, y-55), 2)
        pygame.draw.line(screen, (220, 190, 140), (x+w+22, y-42), (x+w+26, y-55), 2)

    def _draw_rgb_glow(self, screen):
        # Glow roxo sob a mesa (RGB underglow)
        t = self._anim
        glow = pygame.Surface((420, 80), pygame.SRCALPHA)
        c = self._rgb_color(int(self._rgb_hue))
        for r in range(40, 0, -5):
            alpha = int((40 - r) / 40 * 80)
            pygame.draw.ellipse(glow, (*c, alpha), (40-r, 20-r//2, 340+r*2, r))
        screen.blit(glow, (380, 440))

    def _rgb_color(self, hue):
        hue = hue % 360
        if hue < 120:
            r = int(255 * (120-hue)/120)
            g = int(255 * hue/120)
            b = 0
        elif hue < 240:
            r = 0
            g = int(255 * (240-hue)/120)
            b = int(255 * (hue-120)/120)
        else:
            r = int(255 * (hue-240)/120)
            g = 0
            b = int(255 * (360-hue)/120)
        return (r, g, b)

    def _draw_player(self, screen, x, y):
        offset = [0, 12, 0, -12][self._walk_frame] if self._moving else 0
        skin = (255, 210, 170); body = (25, 22, 40)
        legs = (20, 18, 32);    hair = (30, 20, 10)
        shoe = (15, 12, 20);    dark_body = tuple(max(0,c-15) for c in body)

        # Sombra
        pygame.draw.ellipse(screen, (0, 0, 0), (x-34, y+46, 68, 16))

        # Pernas
        pygame.draw.rect(screen, legs, (x-24, y+18, 20, 32+offset), border_radius=6)
        pygame.draw.rect(screen, legs, (x+4,  y+18, 20, 32-offset), border_radius=6)
        # Sapatos
        pygame.draw.rect(screen, shoe, (x-27, y+48+offset, 24, 12), border_radius=5)
        pygame.draw.rect(screen, shoe, (x+3,  y+48-offset, 24, 12), border_radius=5)

        # Corpo
        pygame.draw.rect(screen, body, (x-28, y-24, 56, 44), border_radius=10)
        # Faixa RGB no colarinho
        pygame.draw.rect(screen, self._rgb_color(int(self._rgb_hue)),
                         (x-28, y-24, 56, 8), border_radius=10)
        # Botoes da roupa
        for bi in range(3):
            pygame.draw.circle(screen, dark_body, (x, y-10+bi*12), 3)
        # Bolso
        pygame.draw.rect(screen, dark_body, (x+8, y-8, 14, 12), border_radius=3)

        # Braco esquerdo
        pygame.draw.rect(screen, body, (x-40, y-22, 14, 34), border_radius=6)
        pygame.draw.rect(screen, skin, (x-40, y+10,  14, 12), border_radius=5)
        # Braco direito
        pygame.draw.rect(screen, body, (x+26, y-22, 14, 34), border_radius=6)
        pygame.draw.rect(screen, skin, (x+26, y+10,  14, 12), border_radius=5)

        # Pescoco
        pygame.draw.rect(screen, skin, (x-8, y-32, 16, 12))

        # Cabeca
        pygame.draw.circle(screen, skin, (x, y-46), 28)
        # Orelhas
        pygame.draw.ellipse(screen, skin, (x-36, y-54, 12, 18))
        pygame.draw.ellipse(screen, skin, (x+24, y-54, 12, 18))

        # Cabelo
        pygame.draw.rect(screen, hair, (x-28, y-74, 56, 22), border_radius=10)
        pygame.draw.rect(screen, hair, (x-28, y-74, 16, 34), border_radius=6)
        pygame.draw.rect(screen, hair, (x+12, y-74, 16, 18), border_radius=6)

        # Sobrancelhas
        pygame.draw.rect(screen, hair, (x-18, y-54, 12, 4), border_radius=2)
        pygame.draw.rect(screen, hair, (x+6,  y-54, 12, 4), border_radius=2)

        # Olhos
        pygame.draw.circle(screen, (30, 25, 40), (x-10, y-44), 5)
        pygame.draw.circle(screen, (30, 25, 40), (x+10, y-44), 5)
        pygame.draw.circle(screen, WHITE,         (x-8,  y-46), 2)
        pygame.draw.circle(screen, WHITE,         (x+12, y-46), 2)

        # Nariz
        pygame.draw.circle(screen, tuple(max(0,c-30) for c in skin), (x, y-38), 3)

        # Boca
        pygame.draw.arc(screen, (180, 100, 100),
                        pygame.Rect(x-8, y-33, 16, 10), 3.14, 6.28, 2)

        # Fone de ouvido (detalhe gamer)
        pygame.draw.arc(screen, (20, 18, 28),
                        pygame.Rect(x-30, y-72, 60, 40), 3.14, 6.28, 5)
        pygame.draw.circle(screen, (20, 18, 28), (x-30, y-54), 8)
        pygame.draw.circle(screen, (20, 18, 28), (x+30, y-54), 8)
        pygame.draw.circle(screen, (0, 200, 150), (x-30, y-54), 4)
        pygame.draw.circle(screen, (0, 200, 150), (x+30, y-54), 4)
