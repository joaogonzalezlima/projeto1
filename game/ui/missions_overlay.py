import pygame, math
from game.constants import *

class MissionsOverlay:
    """Dialogo de missoes do NPC — abre quando jogador interage com o NPC."""

    M1_GOAL_WORK = 10
    M2_GOAL_HOME = 5

    def __init__(self, player, loc):
        self.player  = player
        self.loc     = loc
        self.visible = False
        self._anim   = 0.0
        self._sel    = 0       # 0 = missao 1, 1 = missao 2
        self._msg    = ""      # mensagem de feedback
        self._msg_t  = 0.0

        self._font_title = None
        self._font_med   = None
        self._font_s     = None
        self._font_xs    = None

    def _ensure_fonts(self):
        if self._font_title is None:
            self._font_title = pygame.font.SysFont("consolas", 24, bold=True)
            self._font_med   = pygame.font.SysFont("consolas", 18, bold=True)
            self._font_s     = pygame.font.SysFont("consolas", 15)
            self._font_xs    = pygame.font.SysFont("consolas", 13)

    # ── estado das missoes ──────────────────────────────────────
    def _m1_complete(self):
        return self.player.m1_progress >= self.M1_GOAL_WORK

    def _m2_complete(self):
        return (self.player.m2_home >= self.M2_GOAL_HOME
                and self.player.m2_work_done)

    def _has_notification(self):
        """Retorna True se há missão completa não resgatada."""
        return ((self._m1_complete() and not self.player.m1_claimed)
                or (self._m2_complete() and not self.player.m2_claimed))

    # ── interface ──────────────────────────────────────────────
    def open(self):
        self.visible = True
        self._sel = 0

    def handle_event(self, event):
        if not self.visible:
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.visible = False
            elif event.key in (pygame.K_LEFT, pygame.K_a):
                self._sel = 0
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                self._sel = 1
            elif event.key in (pygame.K_e, pygame.K_RETURN):
                self._try_claim()

    def _try_claim(self):
        p = self.player
        if self._sel == 0:
            if self._m1_complete() and not p.m1_claimed:
                p.earn(100)
                p.m1_claimed = True
                p.save()
                self._show_msg(self.loc.get("mission_claimed", reward=100))
            elif p.m1_claimed:
                self._show_msg(self.loc.get("mission_already_claimed"))
            else:
                self._show_msg(self.loc.get("mission_not_done"))
        else:
            if self._m2_complete() and not p.m2_claimed:
                p.earn(250)
                p.m2_claimed = True
                p.save()
                self._show_msg(self.loc.get("mission_claimed", reward=250))
            elif p.m2_claimed:
                self._show_msg(self.loc.get("mission_already_claimed"))
            else:
                self._show_msg(self.loc.get("mission_not_done"))

    def _show_msg(self, txt):
        self._msg   = txt
        self._msg_t = 2.5

    def update(self, dt):
        self._anim += dt
        if self._msg_t > 0:
            self._msg_t -= dt

    # ── draw ───────────────────────────────────────────────────
    def draw(self, screen):
        if not self.visible:
            return
        self._ensure_fonts()
        t = self._anim

        # Overlay escuro
        ov = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 200))
        screen.blit(ov, (0, 0))

        pw, ph = 860, 420
        px = (SCREEN_WIDTH  - pw) // 2
        py = (SCREEN_HEIGHT - ph) // 2

        pygame.draw.rect(screen, (10, 8, 20), (px, py, pw, ph), border_radius=14)
        for side in range(4):
            c = self._rgb(int(t*50) + side*90)
            if side == 0: pygame.draw.line(screen, c, (px,py),       (px+pw,py),       3)
            elif side==1: pygame.draw.line(screen, c, (px+pw,py),    (px+pw,py+ph),    3)
            elif side==2: pygame.draw.line(screen, c, (px+pw,py+ph), (px,py+ph),       3)
            else:         pygame.draw.line(screen, c, (px,py+ph),    (px,py),          3)

        # Cabecalho com NPC
        self._draw_npc_head(screen, px+50, py+36)
        title = self._font_title.render(self.loc.get("missions_title"), True, WHITE)
        screen.blit(title, (px+pw//2 - title.get_width()//2, py+18))
        sub = self._font_s.render(self.loc.get("missions_npc_name"), True, (160,140,200))
        screen.blit(sub, (px+pw//2 - sub.get_width()//2, py+48))
        pygame.draw.line(screen, (50,45,70), (px+20,py+68), (px+pw-20,py+68), 1)

        # Dois cartoes de missao
        card_w = (pw - 60) // 2
        card_h = 270
        card_y = py + 76

        self._draw_mission_card(screen,
            x=px+20, y=card_y, w=card_w, h=card_h,
            idx=0,
            title=self.loc.get("mission1_title"),
            desc=self.loc.get("mission1_desc"),
            progress=self.player.m1_progress,
            goal=self.M1_GOAL_WORK,
            reward=100,
            claimed=self.player.m1_claimed,
            selected=(self._sel == 0),
        )
        self._draw_mission_card(screen,
            x=px+40+card_w, y=card_y, w=card_w, h=card_h,
            idx=1,
            title=self.loc.get("mission2_title"),
            desc=self.loc.get("mission2_desc"),
            progress_home=self.player.m2_home,
            goal_home=self.M2_GOAL_HOME,
            work_done=self.player.m2_work_done,
            reward=250,
            claimed=self.player.m2_claimed,
            selected=(self._sel == 1),
        )

        # Feedback de recompensa
        if self._msg and self._msg_t > 0:
            alpha = min(1.0, self._msg_t / 0.5)
            ms = self._font_med.render(self._msg, True,
                                       tuple(int(c*alpha) for c in (80,255,120)))
            screen.blit(ms, (px+pw//2 - ms.get_width()//2, py+ph-52))

        # Controles
        pygame.draw.line(screen, (50,45,70), (px+20,py+ph-36), (px+pw-20,py+ph-36), 1)
        ctrl = self._font_xs.render(
            self.loc.get("missions_hint"), True, (70,65,95))
        screen.blit(ctrl, (px+pw//2 - ctrl.get_width()//2, py+ph-22))

    def _draw_mission_card(self, screen, x, y, w, h, idx, title, desc,
                           progress=0, goal=1,
                           progress_home=0, goal_home=1, work_done=False,
                           reward=0, claimed=False, selected=False):
        t = self._anim

        # Missao 2 tem dois requisitos
        is_m2 = (idx == 1)
        if is_m2:
            complete = (progress_home >= goal_home and work_done)
        else:
            complete = (progress >= goal)

        # Fundo do cartao
        if selected:
            pulse = int(abs(math.sin(t*2.5)) * 12)
            bg = (22+pulse, 18+pulse, 38+pulse)
        else:
            bg = (16, 14, 28)
        pygame.draw.rect(screen, bg, (x, y, w, h), border_radius=10)
        border_c = (self._rgb(int(t*60)) if selected
                    else ((50,200,80) if complete else (50,45,70)))
        pygame.draw.rect(screen, border_c, (x, y, w, h), 2, border_radius=10)

        # Badge de status no canto
        if claimed:
            badge_c, badge_txt = (50,180,80), "✓"
        elif complete:
            badge_c, badge_txt = (255,200,0), "!"
        else:
            badge_c, badge_txt = (60,55,80), "…"
        pygame.draw.circle(screen, badge_c, (x+w-18, y+18), 13)
        bs = self._font_xs.render(badge_txt, True, WHITE)
        screen.blit(bs, (x+w-18-bs.get_width()//2, y+18-bs.get_height()//2))

        # Titulo
        ts = self._font_med.render(title, True, (self._rgb(int(t*60)) if selected else WHITE))
        screen.blit(ts, (x+14, y+12))

        # Descricao (quebra em linhas de ~36 chars)
        desc_y = y + 40
        words, line = desc.split(), ""
        for word in words:
            test = line + (" " if line else "") + word
            if len(test) > 32:
                ds = self._font_xs.render(line, True, (160,150,180))
                screen.blit(ds, (x+14, desc_y))
                desc_y += 18; line = word
            else:
                line = test
        if line:
            ds = self._font_xs.render(line, True, (160,150,180))
            screen.blit(ds, (x+14, desc_y))
            desc_y += 18

        # Progresso
        bar_y = desc_y + 8
        bar_w = w - 28

        if not is_m2:
            # Barra unica
            self._draw_progress_bar(screen, x+14, bar_y, bar_w, progress, goal,
                                    self._rgb(120+idx*60))
            prog_txt = f"{progress}/{goal}"
            ps = self._font_xs.render(prog_txt, True, (160,155,185))
            screen.blit(ps, (x+14, bar_y+16))
        else:
            # Barra 1: videos em casa
            lbl1 = self._font_xs.render(
                self.loc.get("mission2_home_label"), True, (130,120,160))
            screen.blit(lbl1, (x+14, bar_y))
            self._draw_progress_bar(screen, x+14, bar_y+16, bar_w,
                                    progress_home, goal_home, (100,200,255))
            ps1 = self._font_xs.render(f"{progress_home}/{goal_home}", True, (160,155,185))
            screen.blit(ps1, (x+14, bar_y+32))

            # Requisito 2: trabalho feito
            lbl2 = self._font_xs.render(
                self.loc.get("mission2_work_label"), True, (130,120,160))
            screen.blit(lbl2, (x+14, bar_y+50))
            wc = (50,220,80) if work_done else (80,70,100)
            wt = "✓ OK" if work_done else "✗ Pendente"
            ws = self._font_xs.render(wt, True, wc)
            screen.blit(ws, (x+14, bar_y+66))

        # Recompensa
        rew_y = y + h - 44
        rew_lbl = self._font_xs.render(
            self.loc.get("mission_reward"), True, (100,90,130))
        screen.blit(rew_lbl, (x+14, rew_y))
        rew_val = self._font_med.render(f"$ {reward}", True, (220,200,60))
        screen.blit(rew_val, (x+14, rew_y+16))

        # Botao Resgatar
        if complete and not claimed and selected:
            btn_c = self._rgb(int(t*60))
            pygame.draw.rect(screen, btn_c,
                             (x+w-110, rew_y+8, 96, 28), border_radius=6)
            btn_txt = self._font_xs.render(
                self.loc.get("mission_claim"), True, (10,8,20))
            screen.blit(btn_txt,
                        (x+w-110+48-btn_txt.get_width()//2, rew_y+14))
        elif claimed:
            done_s = self._font_xs.render(
                self.loc.get("mission_done"), True, (50,180,80))
            screen.blit(done_s, (x+w-done_s.get_width()-14, rew_y+16))

    def _draw_progress_bar(self, screen, x, y, w, val, goal, color):
        fill = max(0, min(w, int(w * val / max(1, goal))))
        pygame.draw.rect(screen, (30,28,45), (x, y, w, 12), border_radius=5)
        if fill > 0:
            pygame.draw.rect(screen, color, (x, y, fill, 12), border_radius=5)
        pygame.draw.rect(screen, (60,55,80), (x, y, w, 12), 1, border_radius=5)

    def _draw_npc_head(self, screen, cx, cy):
        """Cabeca do NPC no canto do dialogo."""
        skin = (255, 200, 140)
        hair = (60, 30, 120)
        pygame.draw.circle(screen, skin, (cx, cy), 20)
        pygame.draw.rect(screen, hair, (cx-20, cy-20, 40, 14), border_radius=8)
        pygame.draw.rect(screen, hair, (cx-20, cy-20, 10, 24), border_radius=4)
        pygame.draw.circle(screen, (40,30,50), (cx-7, cy-6), 4)
        pygame.draw.circle(screen, (40,30,50), (cx+7, cy-6), 4)
        pygame.draw.arc(screen, (180,80,80),
                        pygame.Rect(cx-6, cy+2, 12, 8), math.pi, 2*math.pi, 2)
        # Estrela no chapeu
        pygame.draw.circle(screen, (255,200,0), (cx+8, cy-22), 5)

    def _rgb(self, hue):
        hue = hue % 360
        if hue < 120:   r=int(255*(120-hue)/120); g=int(255*hue/120);     b=0
        elif hue < 240: r=0;  g=int(255*(240-hue)/120); b=int(255*(hue-120)/120)
        else:           r=int(255*(hue-240)/120); g=0; b=int(255*(360-hue)/120)
        return (r,g,b)
