import pygame, math, random
from game.scenes.base_scene import BaseScene
from game.constants import *
from game.ui.hud import HUD
from game.ui.dialog import Dialog
from game.ui.followers_overlay import FollowersOverlay
from game.ui.ranks_overlay import RanksOverlay
from game.ui.inventory_overlay import InventoryOverlay
from game.minigames.video_editing import VideoEditing

SPEED = 180

# Zonas caminhaveies no studio
# Limite direito: x=1060 (linha vermelha imaginaria)
WALKABLE_ST = [
    pygame.Rect(80, 380, 980, 228),   # chao principal — ate x=1060, y=380..608
    pygame.Rect(80, 340, 220, 268),   # area do mixboard / NPC (esquerda) ate y=608
]

# NPC de missao — ao lado do painel de mixagem, acima do HUD
NPC_X, NPC_Y = 210, 505
NPC_ZONE = pygame.Rect(NPC_X - 40, NPC_Y - 60, 80, 100)

# Obstaculos solidos (jogador nao pode atravessar)
OBSTACLES_ST = [
    pygame.Rect(78,  338, 206, 148),  # painel de mixagem
    pygame.Rect(NPC_X - 14, NPC_Y - 55, 28, 60),  # corpo do NPC
]


class StudioScene(BaseScene):
    def __init__(self, manager):
        super().__init__(manager)
        self.hud          = HUD(self.player, self.loc)
        self.dialog       = Dialog()
        self.followers_ov = FollowersOverlay(self.player, self.loc)
        self.ranks_ov     = RanksOverlay(self.player, self.loc)
        self.inventory_ov = InventoryOverlay(self.player, self.loc)

        self._font   = None
        self._font_s = None
        self._font_xs= None
        self._anim   = 0.0
        self._minigame = None

        self.px = 640.0
        self.py = 450.0
        self._walk_frame = 0
        self._walk_timer = 0.0
        self._moving     = False

        # Zona da camera (interacao)
        self.camera_rect  = pygame.Rect(490, 280, 300, 100)
        self._near_camera = False
        self._near_npc    = False

        random.seed(55)
        self._light_offsets = [random.uniform(0, math.pi * 2) for _ in range(8)]

    def _ensure_fonts(self):
        if self._font is None:
            self._font  = pygame.font.SysFont("consolas", 20, bold=True)
            self._font_s= pygame.font.SysFont("consolas", 15)
            self._font_xs=pygame.font.SysFont("consolas", 13)

    def handle_event(self, event):
        self.followers_ov.handle_event(event)
        self.ranks_ov.handle_event(event)
        self.inventory_ov.handle_event(event)

        if self._minigame:
            result = self._minigame.handle_event(event)
            if result == "complete":
                gained = 150
                self.player.followers += gained
                # Conta video para a missao do studio
                self.player.studio_videos = min(self.player.studio_videos + 1, 5)
                self.player.save()
                self.dialog.show(self.loc.get("followers_gained", gained=gained))
                self._minigame = None
            elif result == "quit":
                self._minigame = None
            return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.player.save()
                self.switch_to("city2")
            elif event.key in (pygame.K_e, pygame.K_RETURN) and self._near_camera:
                self._minigame = VideoEditing(self.player.days, self.loc)
            elif event.key in (pygame.K_e, pygame.K_RETURN) and self._near_npc:
                self._interact_npc()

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

        new_x = max(80, min(1060, self.px + dx * SPEED * dt))   # limite direito: linha vermelha
        new_y = max(340, min(608, self.py + dy * SPEED * dt))   # limite inferior: linha vermelha

        pr_x = pygame.Rect(new_x - 12, self.py - 12, 24, 24)
        pr_y = pygame.Rect(self.px - 12, new_y - 12, 24, 24)
        if any(w.colliderect(pr_x) for w in WALKABLE_ST) and not any(obs.colliderect(pr_x) for obs in OBSTACLES_ST):
            self.px = new_x
        if any(w.colliderect(pr_y) for w in WALKABLE_ST) and not any(obs.colliderect(pr_y) for obs in OBSTACLES_ST):
            self.py = new_y

        pr = pygame.Rect(self.px - 16, self.py - 16, 32, 32)
        self._near_camera = self.camera_rect.inflate(60, 60).colliderect(pr)
        self._near_npc    = NPC_ZONE.inflate(20, 20).colliderect(pr)

    def draw(self, screen):
        self._ensure_fonts()
        t = self._anim

        # === FUNDO: paredes escuras do estudio ===
        screen.fill((12, 10, 18))

        # Parede de fundo (paineis acusticos)
        for row in range(8):
            for col in range(16):
                c = (18, 15, 28) if (row + col) % 2 == 0 else (22, 18, 34)
                pygame.draw.rect(screen, c, (col * 80, row * 34, 80, 34))
                pygame.draw.rect(screen, (8, 6, 14), (col * 80, row * 34, 80, 34), 1)

        # Chao (linoleun escuro com reflex)
        pygame.draw.rect(screen, (20, 18, 30), (0, SCREEN_HEIGHT - 200, SCREEN_WIDTH, 200))
        # Reflexo de luz no chao
        for i in range(4):
            lx = 200 + i * 260
            ref = pygame.Surface((120, 200), pygame.SRCALPHA)
            hue = (int(t * 40) + i * 90) % 360
            c   = self._rgb(hue)
            for r in range(60, 0, -8):
                alpha = int((60 - r) / 60 * 35)
                pygame.draw.ellipse(ref, (*c, alpha), (60 - r, 100 - r // 2, r * 2, r))
            screen.blit(ref, (lx - 60, SCREEN_HEIGHT - 200))

        # === TELAO VERDE (chroma key) ===
        pygame.draw.rect(screen, (20, 130, 60), (330, 80, 620, 310), border_radius=4)
        pygame.draw.rect(screen, (15, 100, 45), (330, 80, 620, 310), 3, border_radius=4)
        # Reflexo no telao
        pygame.draw.rect(screen, (30, 150, 70), (335, 85, 610, 12), border_radius=3)

        # === RAILING / TRILHO DE LUZES NO TETO ===
        pygame.draw.rect(screen, (35, 32, 45), (0, 0, SCREEN_WIDTH, 28))
        pygame.draw.rect(screen, (50, 46, 60), (0, 26, SCREEN_WIDTH, 4))
        # Trilho
        pygame.draw.rect(screen, (60, 55, 75), (80, 8, 1000, 10), border_radius=4)

        # === SPOTS DE LUZ (refletores) ===
        spot_positions = [160, 310, 460, 610, 760, 910, 1060]
        spot_colors_h  = [0, 30, 180, 240, 280, 60, 120]
        for i, (sx, sh) in enumerate(zip(spot_positions, spot_colors_h)):
            # Suporte do spot
            pygame.draw.rect(screen, (40, 38, 52), (sx - 3, 8, 6, 22))
            # Corpo do spot
            pygame.draw.rect(screen, (55, 52, 68), (sx - 14, 24, 28, 18), border_radius=4)
            # Luz do spot (animada)
            brightness = 0.6 + abs(math.sin(t * 1.2 + self._light_offsets[i % 8])) * 0.4
            hue = (sh + int(t * 25 + i * 30)) % 360
            c   = tuple(int(v * brightness) for v in self._rgb(hue))
            # Cone de luz
            cone = pygame.Surface((120, 280), pygame.SRCALPHA)
            for r in range(60, 0, -6):
                alpha = int((60 - r) / 60 * 50)
                pygame.draw.ellipse(cone, (*c, alpha),
                                    (60 - r, 0, r * 2, 280))
            screen.blit(cone, (sx - 60, 40))
            # Bolinha do spot
            pygame.draw.circle(screen, c, (sx, 33), 7)

        # === CAMERA PROFISSIONAL ===
        self._draw_camera(screen, 530, 240)

        # === TELEPROMPTER ===
        self._draw_teleprompter(screen, 860, 200)

        # === MESA DO APRESENTADOR ===
        pygame.draw.rect(screen, (30, 22, 40), (420, 370, 440, 28), border_radius=4)
        pygame.draw.rect(screen, (45, 34, 58), (420, 365, 440, 10), border_radius=4)
        # Micro no mesa
        pygame.draw.rect(screen, (50, 48, 60), (625, 340, 8, 30))
        pygame.draw.ellipse(screen, (60, 58, 70), (616, 332, 26, 16))
        pygame.draw.ellipse(screen, (80, 78, 90), (620, 334, 18, 12))

        # === MIXBOARD LATERAL ===
        self._draw_mixboard(screen, 80, 340)

        # === ILUMINACAO LED NO FUNDO ===
        for i in range(12):
            lx2 = 100 + i * 90
            hue2 = (int(t * 50) + i * 30) % 360
            c2 = self._rgb(hue2)
            led = pygame.Surface((60, 30), pygame.SRCALPHA)
            for r in range(15, 0, -3):
                a = int((15 - r) / 15 * 80)
                pygame.draw.circle(led, (*c2, a), (30, 15), r)
            screen.blit(led, (lx2 - 30, 315))
            pygame.draw.circle(screen, c2, (lx2, 323), 4)

        # === NPC DE MISSAO ===
        self._draw_npc(screen, NPC_X, NPC_Y)
        if self._near_npc and not self._minigame:
            hint = self._font.render("[E] Falar", True, WHITE)
            hx   = NPC_X - hint.get_width()//2
            bg   = pygame.Surface((hint.get_width()+12, hint.get_height()+6), pygame.SRCALPHA)
            bg.fill((0,0,0,160))
            screen.blit(bg, (hx-6, NPC_Y - 80))
            screen.blit(hint, (hx, NPC_Y - 76))

        # Highlight camera + dica
        if self._near_camera and not self._minigame:
            pygame.draw.rect(screen, YELLOW, self.camera_rect, 3, border_radius=6)
            hint = self._font.render(self.loc.get("studio_prompt"), True, WHITE)
            hx   = SCREEN_WIDTH//2 - hint.get_width()//2
            bg   = pygame.Surface((hint.get_width()+16, hint.get_height()+8), pygame.SRCALPHA)
            bg.fill((0,0,0,160))
            screen.blit(bg, (hx-8, SCREEN_HEIGHT//2 + 80))
            screen.blit(hint, (hx, SCREEN_HEIGHT//2 + 84))

        # Jogador
        if not self._minigame:
            self._draw_player(screen, int(self.px), int(self.py))

        # Titulo e hints
        title = self._font.render(self.loc.get("city2_studio"), True, self._rgb(int(t*40)%360))
        screen.blit(title, (SCREEN_WIDTH//2 - title.get_width()//2, 34))
        back = self._font_s.render(self.loc.get("esc_back"), True, (80, 75, 110))
        screen.blit(back, (10, SCREEN_HEIGHT - 28))
        q_hint = self._font_s.render(self.loc.get("j_canal"), True, (80, 75, 110))
        screen.blit(q_hint, (SCREEN_WIDTH - q_hint.get_width() - 10, SCREEN_HEIGHT - 28))
        g_hint = self._font_s.render(self.loc.get("g_ranks"), True, (80, 75, 110))
        screen.blit(g_hint, (SCREEN_WIDTH - g_hint.get_width() - 10, SCREEN_HEIGHT - 48))

        if self._minigame:
            self._minigame.draw(screen)

        self.followers_ov.draw(screen)
        self.ranks_ov.draw(screen)
        self.inventory_ov.draw(screen)
        self.hud.draw(screen)
        self.dialog.draw(screen)

    # ----------------------------------------------------------------

    def _interact_npc(self):
        p = self.player
        if p.studio_mission_done:
            self.dialog.show("Missao ja concluida! Continue gravando!")
        elif p.studio_videos >= 5:
            p.followers += 250
            p.studio_mission_done = True
            p.save()
            self.dialog.show("Parabens! Voce gravou 5 videos! +250 seguidores!")
        else:
            restante = 5 - p.studio_videos
            self.dialog.show(
                f"Missao: Grave 5 videos no Studio!  "
                f"Progresso: {p.studio_videos}/5  "
                f"Recompensa: 250 seguidores"
            )

    def _draw_npc(self, screen, x, y):
        t    = self._anim
        skin = (240, 190, 130)
        body = (80, 40, 120)    # roupa roxa de diretor
        hair = (30, 20, 10)

        # Sombra
        pygame.draw.ellipse(screen, (0,0,0), (x-18, y+28, 36, 10))
        # Pernas
        pygame.draw.rect(screen, (50, 30, 80), (x-10, y+8, 9, 22), border_radius=3)
        pygame.draw.rect(screen, (50, 30, 80), (x+1,  y+8, 9, 22), border_radius=3)
        pygame.draw.rect(screen, (20,20,35), (x-12, y+28, 11, 7), border_radius=2)
        pygame.draw.rect(screen, (20,20,35), (x+1,  y+28, 11, 7), border_radius=2)
        # Corpo
        pygame.draw.rect(screen, body, (x-14, y-14, 28, 24), border_radius=5)
        pygame.draw.rect(screen, tuple(min(255,c+30) for c in body), (x-14,y-14,28,5), border_radius=5)
        # Bracos
        pygame.draw.rect(screen, body, (x-22, y-12, 10, 18), border_radius=3)
        pygame.draw.rect(screen, body, (x+12, y-12, 10, 18), border_radius=3)
        # Prancheta na mao
        pygame.draw.rect(screen, (200,180,140), (x+12, y-4, 14, 18), border_radius=2)
        pygame.draw.rect(screen, (60,40,90),    (x+12, y-4, 14, 18), 1, border_radius=2)
        pygame.draw.line(screen, (60,40,90), (x+14, y-1), (x+24, y-1), 1)
        pygame.draw.line(screen, (60,40,90), (x+14, y+3), (x+24, y+3), 1)
        pygame.draw.line(screen, (60,40,90), (x+14, y+7), (x+24, y+7), 1)
        # Cabeca
        pygame.draw.circle(screen, skin, (x, y-26), 16)
        pygame.draw.rect(screen, hair, (x-16, y-42, 32, 12), border_radius=5)
        # Oculos
        pygame.draw.rect(screen, (40,30,60), (x-13, y-29, 10, 7), border_radius=2)
        pygame.draw.rect(screen, (40,30,60), (x+3,  y-29, 10, 7), border_radius=2)
        pygame.draw.line(screen, (40,30,60), (x-3, y-26), (x+3, y-26), 1)
        # Boca sorrindo
        pygame.draw.arc(screen, (160,80,80),
                        pygame.Rect(x-5, y-20, 10, 6), math.pi, 2*math.pi, 2)

        # Balao de missao com "!" se missao nao concluida
        if not self.player.studio_mission_done:
            pulse = int(abs(math.sin(t * 3)) * 4)
            pygame.draw.circle(screen, (255, 220, 0), (x, y - 52 - pulse), 12)
            pygame.draw.circle(screen, (200, 160, 0), (x, y - 52 - pulse), 12, 2)
            ex = self._font_s.render("!", True, (40, 20, 0))
            screen.blit(ex, (x - ex.get_width()//2, y - 58 - pulse))

    def _draw_camera(self, screen, x, y):
        t = self._anim
        # Tripé
        pygame.draw.line(screen, (50, 48, 60), (x, y + 60), (x - 30, y + 130), 3)
        pygame.draw.line(screen, (50, 48, 60), (x, y + 60), (x,      y + 140), 3)
        pygame.draw.line(screen, (50, 48, 60), (x, y + 60), (x + 30, y + 130), 3)
        # Corpo da câmera
        pygame.draw.rect(screen, (30, 28, 40), (x - 45, y, 90, 55), border_radius=6)
        pygame.draw.rect(screen, (45, 42, 58), (x - 43, y + 2, 88, 20), border_radius=5)
        # Lente
        pygame.draw.circle(screen, (20, 20, 28), (x - 48, y + 27), 22)
        pygame.draw.circle(screen, (15, 15, 22), (x - 48, y + 27), 17)
        pygame.draw.circle(screen, (8,  10, 20), (x - 48, y + 27), 12)
        pygame.draw.circle(screen, (30, 50, 80), (x - 48, y + 27), 6)
        pygame.draw.circle(screen, (180,200,240),(x - 51, y + 24),  3)
        # Luz de gravação (REC)
        rec_c = (255, 50, 50) if int(t * 2) % 2 == 0 else (100, 20, 20)
        pygame.draw.circle(screen, rec_c, (x + 38, y + 8), 6)
        rec_s = self._font_xs.render("REC", True, rec_c)
        screen.blit(rec_s, (x + 46, y + 4))
        # Visor
        pygame.draw.rect(screen, (18, 22, 40), (x + 8, y + 16, 34, 24), border_radius=3)
        pygame.draw.rect(screen, (8, 12, 35),  (x + 10, y + 18, 30, 20))
        # Tela do visor (imagem verde)
        pygame.draw.rect(screen, (10, 80, 30), (x + 10, y + 18, 30, 20))

    def _draw_teleprompter(self, screen, x, y):
        t = self._anim
        # Suporte
        pygame.draw.rect(screen, (40, 38, 52), (x - 3, y + 40, 6, 80))
        # Tela
        pygame.draw.rect(screen, (20, 20, 30), (x - 55, y, 110, 44), border_radius=6)
        pygame.draw.rect(screen, (8,  14, 40), (x - 52, y + 3, 104, 38))
        # Texto rolando
        lines = ["Ola, criadores!", "Bem-vindos ao", "meu canal!"]
        idx = int(t * 0.8) % len(lines)
        s   = self._font_xs.render(lines[idx], True, (0, 255, 120))
        screen.blit(s, (x - s.get_width()//2, y + 14))
        pygame.draw.rect(screen, (50, 46, 65), (x - 55, y, 110, 44), 2, border_radius=6)

    def _draw_mixboard(self, screen, x, y):
        # Mesa da mesa de mixagem
        pygame.draw.rect(screen, (25, 22, 35), (x, y, 200, 140), border_radius=8)
        pygame.draw.rect(screen, (35, 32, 48), (x, y, 200, 140), 2, border_radius=8)
        # Faders (sliders verticais)
        for i in range(8):
            fx = x + 14 + i * 23
            pygame.draw.rect(screen, (40, 38, 55), (fx, y + 12, 8, 80), border_radius=3)
            fpos = y + 20 + int(abs(math.sin(self._anim * 0.5 + i)) * 55)
            pygame.draw.rect(screen, (180, 170, 200), (fx - 4, fpos, 16, 10), border_radius=3)
        # Knobs
        for i in range(6):
            kx = x + 18 + i * 30
            ky = y + 104
            pygame.draw.circle(screen, (50, 48, 65), (kx, ky), 10)
            ang = self._anim * 1.5 + i
            pygame.draw.line(screen, (180, 170, 200),
                             (kx, ky),
                             (kx + int(math.cos(ang) * 7), ky + int(math.sin(ang) * 7)), 2)
        # VU meters
        for i in range(2):
            mx = x + 156 + i * 22
            lv = int(abs(math.sin(self._anim * 3 + i * 1.3)) * 70)
            for seg in range(10):
                sy = y + 90 - seg * 8
                c  = (255, 60, 60) if seg > 7 else (255, 200, 0) if seg > 5 else (0, 200, 80)
                if seg * 7 < lv:
                    pygame.draw.rect(screen, c, (mx, sy, 14, 6), border_radius=1)
                else:
                    pygame.draw.rect(screen, (30, 28, 40), (mx, sy, 14, 6), border_radius=1)

    def _draw_player(self, screen, x, y):
        offset = [0, 8, 0, -8][self._walk_frame] if self._moving else 0
        skin = (255, 210, 170); body = (60, 100, 180)
        legs = (40, 40, 80);    hair = (60, 40, 20)
        shoe = (25, 25, 45)
        pygame.draw.ellipse(screen, (0,0,0), (x-22, y+30, 44, 12))
        pygame.draw.rect(screen, legs, (x-16, y+12, 13, 20+offset), border_radius=4)
        pygame.draw.rect(screen, legs, (x+3,  y+12, 13, 20-offset), border_radius=4)
        pygame.draw.rect(screen, shoe, (x-18, y+30+offset, 15, 8), border_radius=3)
        pygame.draw.rect(screen, shoe, (x+1,  y+30-offset, 15, 8), border_radius=3)
        pygame.draw.rect(screen, body, (x-18, y-16, 36, 30), border_radius=6)
        pygame.draw.rect(screen, tuple(max(0,c-20) for c in body), (x-18, y-16, 36, 5), border_radius=6)
        pygame.draw.rect(screen, body, (x-26, y-14, 10, 22), border_radius=4)
        pygame.draw.rect(screen, body, (x+16, y-14, 10, 22), border_radius=4)
        pygame.draw.circle(screen, skin, (x, y-28), 18)
        pygame.draw.rect(screen, hair, (x-18, y-46, 36, 14), border_radius=6)
        pygame.draw.rect(screen, hair, (x-18, y-46, 10, 22), border_radius=4)
        pygame.draw.circle(screen, (40,40,40), (x-6, y-28), 3)
        pygame.draw.circle(screen, (40,40,40), (x+6, y-28), 3)
        pygame.draw.circle(screen, WHITE, (x-5, y-29), 1)
        pygame.draw.circle(screen, WHITE, (x+7, y-29), 1)
        pygame.draw.arc(screen, (180,100,100), pygame.Rect(x-5, y-22, 10, 6), 3.14, 6.28, 2)

    def _rgb(self, hue):
        hue = hue % 360
        if hue < 120:   r=int(255*(120-hue)/120); g=int(255*hue/120);     b=0
        elif hue < 240: r=0;  g=int(255*(240-hue)/120); b=int(255*(hue-120)/120)
        else:           r=int(255*(hue-240)/120); g=0; b=int(255*(360-hue)/120)
        return (r, g, b)
