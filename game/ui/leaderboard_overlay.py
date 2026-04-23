import pygame, math, json, os, threading, urllib.request, urllib.error, hashlib, time
from game.constants import *

# ─────────────────────────────────────────────────────────────
#  CONFIG — preencha apos criar o Firebase (veja LEADERBOARD_SETUP.md)
# ─────────────────────────────────────────────────────────────
FIREBASE_URL = ""   # ex: "https://SEU-PROJETO-default-rtdb.firebaseio.com"
CONFIG_PATH  = os.path.join("data", "online_config.json")

MEDALS = ["1°", "2°", "3°", "4°", "5°", "6°"]
MEDAL_COLORS = [
    (255, 215,   0),
    (192, 192, 192),
    (205, 127,  50),
    (160, 150, 180),
    (140, 130, 160),
    (120, 110, 140),
]


def _load_config():
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"firebase_url": "", "player_name": ""}


def _save_config(cfg):
    os.makedirs("data", exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)


def _player_id(name):
    """ID unico baseado no nome (hash curto)."""
    return hashlib.md5(name.encode()).hexdigest()[:12]


class LeaderboardOverlay:
    """Tabela de liderança online — abre/fecha com tecla B."""

    TOP_N        = 6
    FETCH_INTERVAL = 30.0   # segundos entre atualizacoes automaticas

    def __init__(self, player, loc):
        self.player   = player
        self.loc      = loc
        self.visible  = False
        self._anim    = 0.0

        # Estado da rede
        self._board        = []       # lista de dicts ordenada
        self._loading      = False
        self._last_fetch   = 0.0
        self._status_msg   = ""
        self._setup_mode   = False    # tela de configuracao de nome
        self._name_input   = ""
        self._name_active  = False

        # Config
        self._cfg = _load_config()

        # Fonts
        self._font_title = None
        self._font_big   = None
        self._font_med   = None
        self._font_s     = None
        self._font_input = None

    # ── fonts ──────────────────────────────────────────────────
    def _ensure_fonts(self):
        if self._font_title is None:
            self._font_title = pygame.font.SysFont("consolas", 24, bold=True)
            self._font_big   = pygame.font.SysFont("consolas", 19, bold=True)
            self._font_med   = pygame.font.SysFont("consolas", 16)
            self._font_s     = pygame.font.SysFont("consolas", 13)
            self._font_input = pygame.font.SysFont("consolas", 22, bold=True)

    # ── firebase helpers ────────────────────────────────────────
    def _firebase_url(self):
        url = self._cfg.get("firebase_url", "").strip().rstrip("/")
        return url if url else None

    def _fetch_board_thread(self):
        url = self._firebase_url()
        if not url:
            self._status_msg = "Firebase nao configurado."
            self._loading = False
            return
        try:
            req = urllib.request.urlopen(f"{url}/leaderboard.json", timeout=6)
            data = json.loads(req.read().decode())
            entries = []
            if data:
                for pid, val in data.items():
                    entries.append({
                        "name":      val.get("name", "???"),
                        "followers": int(val.get("followers", 0)),
                        "days":      int(val.get("days", 1)),
                        "is_player": pid == _player_id(self._cfg.get("player_name", "")),
                    })
            entries.sort(key=lambda e: e["followers"], reverse=True)
            self._board = entries
            self._status_msg = ""
        except urllib.error.URLError:
            self._status_msg = "Sem conexao com a internet."
        except Exception as e:
            self._status_msg = f"Erro: {e}"
        self._loading = False

    def _submit_score_thread(self):
        url  = self._firebase_url()
        name = self._cfg.get("player_name", "").strip()
        if not url or not name:
            return
        pid  = _player_id(name)
        data = json.dumps({
            "name":      name,
            "followers": self.player.followers,
            "days":      self.player.days,
        }).encode()
        try:
            req = urllib.request.Request(
                f"{url}/leaderboard/{pid}.json",
                data=data,
                method="PUT",
                headers={"Content-Type": "application/json"},
            )
            urllib.request.urlopen(req, timeout=6)
        except Exception:
            pass

    def _start_fetch(self):
        if self._loading:
            return
        self._loading = True
        threading.Thread(target=self._fetch_board_thread, daemon=True).start()

    def _submit_score(self):
        threading.Thread(target=self._submit_score_thread, daemon=True).start()

    # ── public interface ────────────────────────────────────────
    def toggle(self):
        self.visible = not self.visible
        if self.visible:
            name = self._cfg.get("player_name", "").strip()
            if not name:
                self._setup_mode = True
                self._name_input = ""
            else:
                self._setup_mode = False
                self._submit_score()
                self._start_fetch()

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_b:
            self.toggle()
            return

        if not self.visible:
            return

        if self._setup_mode:
            self._handle_name_input(event)
            return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.visible = False
            elif event.key == pygame.K_r:
                self._start_fetch()

    def _handle_name_input(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RETURN:
                name = self._name_input.strip()
                if name:
                    self._cfg["player_name"] = name
                    # Herdar URL do config global se existir
                    fb = self._cfg.get("firebase_url", "").strip()
                    if not fb:
                        # Tenta ler do arquivo de config do jogo
                        cfg2 = _load_config()
                        if cfg2.get("firebase_url"):
                            self._cfg["firebase_url"] = cfg2["firebase_url"]
                    _save_config(self._cfg)
                    self._setup_mode = False
                    self._submit_score()
                    self._start_fetch()
            elif event.key == pygame.K_ESCAPE:
                self.visible = False
            elif event.key == pygame.K_BACKSPACE:
                self._name_input = self._name_input[:-1]
            elif event.type == pygame.KEYDOWN:
                pass
        if event.type == pygame.TEXTINPUT:
            if len(self._name_input) < 16:
                self._name_input += event.text

    def update(self, dt):
        if not self.visible:
            return
        self._anim += dt
        # Auto-refresh
        if not self._setup_mode and not self._loading:
            if time.time() - self._last_fetch > self.FETCH_INTERVAL:
                self._last_fetch = time.time()
                self._start_fetch()

    # ── draw ────────────────────────────────────────────────────
    def draw(self, screen):
        if not self.visible:
            return
        self._ensure_fonts()

        # Overlay
        ov = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 215))
        screen.blit(ov, (0, 0))

        pw, ph = 680, 530
        px = (SCREEN_WIDTH  - pw) // 2
        py = (SCREEN_HEIGHT - ph) // 2

        pygame.draw.rect(screen, (10, 8, 20), (px, py, pw, ph), border_radius=16)
        t = self._anim
        for side in range(4):
            c = self._rgb_color(int(t*50) + side*90)
            if side == 0: pygame.draw.line(screen, c, (px,py),       (px+pw,py),       3)
            elif side==1: pygame.draw.line(screen, c, (px+pw,py),    (px+pw,py+ph),    3)
            elif side==2: pygame.draw.line(screen, c, (px+pw,py+ph), (px,py+ph),       3)
            else:         pygame.draw.line(screen, c, (px,py+ph),    (px,py),          3)

        if self._setup_mode:
            self._draw_setup(screen, px, py, pw, ph)
        else:
            self._draw_board(screen, px, py, pw, ph)

    def _draw_setup(self, screen, px, py, pw, ph):
        t = self._anim

        # Titulo
        title = self._font_title.render(
            self.loc.get("lb_set_name_title"), True, WHITE)
        screen.blit(title, (px+pw//2-title.get_width()//2, py+30))

        # Instrucao
        inst = self._font_med.render(
            self.loc.get("lb_set_name_hint"), True, (160, 150, 190))
        screen.blit(inst, (px+pw//2-inst.get_width()//2, py+75))

        # Caixa de texto
        box_w, box_h = 440, 52
        box_x = px + pw//2 - box_w//2
        box_y = py + 120
        border_c = self._rgb_color(int(t*60))
        pygame.draw.rect(screen, (20, 18, 32), (box_x, box_y, box_w, box_h), border_radius=8)
        pygame.draw.rect(screen, border_c,     (box_x, box_y, box_w, box_h), 2, border_radius=8)

        display = self._name_input
        if int(t * 2) % 2 == 0:
            display += "|"
        ns = self._font_input.render(display, True, WHITE)
        screen.blit(ns, (box_x+14, box_y+12))

        # Contador de caracteres
        cnt = self._font_s.render(f"{len(self._name_input)}/16", True, (80,75,100))
        screen.blit(cnt, (box_x+box_w-cnt.get_width()-8, box_y+box_h+6))

        # Nota sobre Firebase
        need_fb = not self._firebase_url()
        if need_fb:
            fb_lbl = self._font_s.render(
                self.loc.get("lb_no_firebase"), True, (200, 160, 60))
            screen.blit(fb_lbl, (px+pw//2-fb_lbl.get_width()//2, py+200))
            fb2 = self._font_s.render(
                "data/online_config.json  →  firebase_url", True, (140, 120, 80))
            screen.blit(fb2, (px+pw//2-fb2.get_width()//2, py+220))

        # Enter para confirmar
        conf = self._font_s.render(
            self.loc.get("lb_confirm"), True, (80, 75, 100))
        screen.blit(conf, (px+pw//2-conf.get_width()//2, py+ph-28))

    def _draw_board(self, screen, px, py, pw, ph):
        t = self._anim

        # Troféu
        tx, ty = px+pw//2, py+34
        pygame.draw.rect(screen, (180,140,15), (tx-16,ty-10,32,26), border_radius=4)
        pygame.draw.rect(screen, (220,190,50), (tx-12,ty-14,24, 8), border_radius=3)
        pygame.draw.rect(screen, (160,120,10), (tx- 6,ty+15,12, 5))
        pygame.draw.rect(screen, (160,120,10), (tx-12,ty+19,24, 4), border_radius=2)
        pygame.draw.arc(screen, (160,120,10), pygame.Rect(tx-26,ty-4,12,18),  math.pi/2, 3*math.pi/2, 3)
        pygame.draw.arc(screen, (160,120,10), pygame.Rect(tx+14,ty-4,12,18), -math.pi/2,   math.pi/2, 3)

        # Titulo
        title = self._font_title.render(self.loc.get("leaderboard_title"), True, WHITE)
        screen.blit(title, (px+pw//2-title.get_width()//2, py+60))

        pygame.draw.line(screen, (50,45,70), (px+20,py+92), (px+pw-20,py+92), 1)

        # Loading / erro
        if self._loading:
            lbl = self._font_med.render(self.loc.get("lb_loading"), True, (160,150,190))
            screen.blit(lbl, (px+pw//2-lbl.get_width()//2, py+200))
        elif self._status_msg:
            err = self._font_med.render(self._status_msg, True, (220,80,80))
            screen.blit(err, (px+pw//2-err.get_width()//2, py+200))
            retry = self._font_s.render(self.loc.get("lb_retry"), True, (100,90,130))
            screen.blit(retry, (px+pw//2-retry.get_width()//2, py+226))
        elif not self._board:
            empty = self._font_med.render(self.loc.get("lb_empty"), True, (100,90,130))
            screen.blit(empty, (px+pw//2-empty.get_width()//2, py+200))
        else:
            self._draw_rows(screen, px, py, pw)

        # Nome do jogador atual
        name = self._cfg.get("player_name","")
        if name:
            you_lbl = self._font_s.render(
                f"{self.loc.get('lb_playing_as')} {name}", True, (80,75,110))
            screen.blit(you_lbl, (px+16, py+ph-38))

        # Fechar / atualizar
        pygame.draw.line(screen, (50,45,70), (px+20,py+ph-38), (px+pw-20,py+ph-38), 1)
        close = self._font_s.render(self.loc.get("b_close"), True, (70,65,95))
        screen.blit(close, (px+pw//2-close.get_width()//2, py+ph-22))
        r_hint = self._font_s.render(self.loc.get("lb_refresh"), True, (60,56,85))
        screen.blit(r_hint, (px+pw-r_hint.get_width()-16, py+ph-22))

    def _draw_rows(self, screen, px, py, pw):
        t    = self._anim
        top  = self._board[:self.TOP_N]
        max_fol = top[0]["followers"] if top else 1

        # Cabecalhos
        col_pos  = px + 24
        col_name = px + 80
        col_fol  = px + pw - 140

        h1 = self._font_s.render("#",                              True, (100,90,130))
        h2 = self._font_s.render(self.loc.get("lb_col_creator"),  True, (100,90,130))
        h3 = self._font_s.render(self.loc.get("lb_col_followers"),True, (100,90,130))
        screen.blit(h1, (col_pos,  py+96))
        screen.blit(h2, (col_name, py+96))
        screen.blit(h3, (col_fol,  py+96))

        row_h = 58
        row_y = py + 114

        for rank, entry in enumerate(top):
            is_me   = entry["is_player"]
            mc      = MEDAL_COLORS[rank] if rank < len(MEDAL_COLORS) else (100,90,120)
            med_str = MEDALS[rank] if rank < len(MEDALS) else f"{rank+1}°"

            # Fundo
            if is_me:
                pulse = int(abs(math.sin(t*2.5))*18)
                bg = (20+pulse, 28+pulse, 50+pulse)
                pygame.draw.rect(screen, bg, (px+10,row_y,pw-20,row_h-4), border_radius=8)
                pygame.draw.rect(screen, self._rgb_color(int(t*60)),
                                 (px+10,row_y,pw-20,row_h-4), 2, border_radius=8)
            elif rank == 0:
                pygame.draw.rect(screen, (28,24,10), (px+10,row_y,pw-20,row_h-4), border_radius=8)
                pygame.draw.rect(screen, (90,70,8),  (px+10,row_y,pw-20,row_h-4), 1, border_radius=8)
            else:
                pygame.draw.rect(screen, (15,13,24), (px+10,row_y,pw-20,row_h-4), border_radius=8)

            # Posicao
            ms = self._font_big.render(med_str, True, mc)
            screen.blit(ms, (col_pos, row_y+row_h//2-ms.get_height()//2))

            # Nome
            nc = self._rgb_color(int(t*60)) if is_me else (200,195,220)
            name_display = entry["name"]
            if is_me:
                name_display = f"{name_display} ★"
            ns = self._font_big.render(name_display, True, nc)
            screen.blit(ns, (col_name, row_y+8))

            # Dias
            days_s = self._font_s.render(
                f"{self.loc.get('hud_day')} {entry['days']}", True, (80,75,110))
            screen.blit(days_s, (col_name, row_y+30))

            # Seguidores
            fol_s = self._font_med.render(
                self._fmt(entry["followers"]), True, (220,215,240))
            screen.blit(fol_s, (col_fol, row_y+8))

            # Barra proporcional
            bar_w   = pw - 190
            bar_x   = col_name
            bar_y2  = row_y + 44
            fill    = max(4, int(bar_w * min(1.0, entry["followers"]/max_fol)))
            bar_c   = self._rgb_color(int(t*60)) if is_me else (80,140,220)
            pygame.draw.rect(screen, (28,26,42), (bar_x,bar_y2,bar_w,8), border_radius=4)
            pygame.draw.rect(screen, bar_c,      (bar_x,bar_y2,fill, 8), border_radius=4)

            row_y += row_h

        # Posicao do jogador fora do top 6
        player_pos = next((i for i,e in enumerate(self._board) if e["is_player"]), -1)
        if player_pos >= self.TOP_N:
            pygame.draw.line(screen, (50,45,70),
                             (px+20, row_y+4), (px+pw-20, row_y+4), 1)
            you_txt = self.loc.get("lb_your_pos",
                                   pos=player_pos+1,
                                   fol=self._fmt(self.player.followers))
            ys = self._font_med.render(you_txt, True, (100,200,255))
            screen.blit(ys, (px+pw//2-ys.get_width()//2, row_y+10))

    def _fmt(self, n):
        if n >= 1_000_000: return f"{n/1_000_000:.2f}M"
        if n >= 1_000:     return f"{n/1_000:.1f}K"
        return str(n)

    def _rgb_color(self, hue):
        hue = hue % 360
        if hue < 120:   r=int(255*(120-hue)/120); g=int(255*hue/120);     b=0
        elif hue < 240: r=0;  g=int(255*(240-hue)/120); b=int(255*(hue-120)/120)
        else:           r=int(255*(hue-240)/120); g=0; b=int(255*(360-hue)/120)
        return (r,g,b)
