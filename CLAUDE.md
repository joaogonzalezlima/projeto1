# CLAUDE.md — Gamer Life 2D

## Visao Geral do Projeto

Jogo 2D de simulacao de vida onde o jogador e um gamer/criador de conteudo. Desenvolvido em **Python 3 + Pygame**.

---

## Stack Tecnica

- **Linguagem**: Python 3.10+
- **Framework**: Pygame 2.x
- **Salvamento**: JSON (data/save.json)
- **Localizacao**: Modulo interno (PT-BR, EN, FR)
- **Resolucao base**: 1280x720

---

## Estrutura de Diretorios

```
gamer-life/
├── main.py                   # Ponto de entrada
├── requirements.txt
├── CLAUDE.md
├── MEMORY.md
├── game/
│   ├── constants.py          # Constantes globais (cores, tamanhos, FPS)
│   ├── settings.py           # Config persistente (audio, idioma)
│   ├── player.py             # Estado e logica do jogador
│   ├── localization.py       # Sistema i18n (PT, EN, FR)
│   ├── scenes/
│   │   ├── base_scene.py     # Classe base para todas as cenas
│   │   ├── main_menu.py      # Tela inicial + configuracoes
│   │   ├── game_world.py     # Mapa principal (exploracao exterior)
│   │   ├── house_scene.py    # Interior da casa do jogador
│   │   ├── plaza_scene.py    # Praca com mercados e chafariz
│   │   ├── shop_scene.py     # Interface de compra
│   │   └── work_scene.py     # Local de trabalho (minigame)
│   ├── minigames/
│   │   └── video_editing.py  # Minigame de edicao de video
│   └── ui/
│       ├── hud.py            # HUD: dinheiro, dias, fome, vida
│       ├── map_overlay.py    # Mapa (tecla M)
│       └── dialog.py        # Caixas de dialogo/notificacao
├── assets/
│   ├── fonts/
│   ├── sounds/
│   └── sprites/
│       ├── player/
│       ├── tiles/
│       ├── furniture/
│       └── ui/
└── data/
    └── save.json
```

---

## Cenas e Fluxo do Jogo

```
Main Menu
   └── Nova Partida / Carregar
         └── Game World (mapa externo)
               ├── [M] Map Overlay (sobreposicao)
               ├── [Enter/E] House Scene (casa)
               │     └── Moveis atualizaveis
               ├── [Enter/E] Plaza Scene (praca)
               │     ├── Shop: Computadores & Cadeiras
               │     └── Shop: Comida
               └── [Enter/E] Work Scene (trabalho)
                     └── Minigame: Video Editing
```

---

## Sistemas Principais

### 1. Jogador (`game/player.py`)
- `money`: dinheiro atual
- `days`: dias jogados
- `hunger`: fome (0-100, diminui 1/dia)
- `health`: vida (0-100, diminui quando `hunger == 0` por 3 dias)
- `computer`: "old" | "new"
- `chair`: "old" | "new"
- Metodo `next_day()`: avanca 1 dia, aplica penalidades

### 2. HUD (`game/ui/hud.py`)
Exibido em todas as cenas de jogo (nao no menu):
- Canto superior esquerdo: dinheiro ($)
- Canto superior direito: dias jogados
- Barra de fome (icone + barra colorida)
- Barra de vida (icone + barra colorida)

### 3. Mapa Overlay (`game/ui/map_overlay.py`)
- Abre/fecha com tecla **M**
- Mostra mapa esquematico com:
  - Casa do jogador (marcado com icone de casa)
  - Praca (com chafariz, mercado tech, mercado comida)
  - Local de trabalho
  - Posicao atual do jogador (ponto piscante)

### 4. Casa do Jogador (`game/scenes/house_scene.py`)
Estado inicial:
- Computador velho (sprite: `sprites/furniture/computer_old.png`)
- Cadeira velha (sprite: `sprites/furniture/chair_old.png`)
- Geladeira (sprite: `sprites/furniture/fridge.png`)
- Cama (sprite: `sprites/furniture/bed.png`)

Apos compra:
- Computador novo: troca sprite para `computer_new.png`
- Cadeira nova: troca sprite para `chair_new.png`

### 5. Praca (`game/scenes/plaza_scene.py`)
- Chafariz no centro (animado)
- Mercado Tech: vende computadores e cadeiras
- Mercado Comida: vende itens de comida (restauram fome)
- Interacao com **E** ao se aproximar

### 6. Trabalho + Minigame (`game/scenes/work_scene.py` + `game/minigames/video_editing.py`)
- Minigame de "edicao de video": sequencias de teclas aparecem na tela
- Teclas do minigame: **Q W E R T** (em sequencias aleatorias)
- Cada sequencia completada = progresso no video
- Ao completar o video: ganhar dinheiro
- Dificuldade aumenta com os dias

### 7. Lojas (`game/scenes/shop_scene.py`)
Mercado Tech:
- Computador novo: $500
- Cadeira nova: $200

Mercado Comida:
- Refeicao basica: $20 (restaura 30 de fome)
- Refeicao completa: $50 (restaura 70 de fome)

### 8. Localizacao (`game/localization.py`)
- Idiomas: PT-BR (padrao), EN, FR
- Troca via menu de configuracoes
- Todas as strings do jogo passam por `loc.get("chave")`

### 9. Configuracoes (`game/settings.py`)
Persistido em `data/settings.json`:
- `volume`: 0-100
- `language`: "pt" | "en" | "fr"

---

## Convencoes de Codigo

- Nomes de variaveis e funcoes em **snake_case**
- Classes em **PascalCase**
- Constantes em **UPPER_SNAKE_CASE**
- Sem type hints desnecessarios — manter simples e legivel
- Cada cena herda de `BaseScene` e implementa: `handle_event()`, `update()`, `draw()`
- Transicoes de cena via `SceneManager.switch_to(scene_name)`

---

## Regras de Implementacao

1. **Nao criar assets de placeholder complexos** — usar `pygame.draw` para formas simples ate os sprites reais existirem
2. **Salvar automaticamente** ao trocar de cena ou avançar o dia
3. **Nunca hardcodar strings visíveis ao jogador** — sempre usar `localization.get()`
4. **Testar localmente** com `python main.py` antes de marcar qualquer tarefa como concluida
5. **Um arquivo por cena** — nao misturar logica de cenas diferentes

---

## Como Rodar

```bash
pip install pygame
python main.py
```

---

## Status Atual

Veja [MEMORY.md](MEMORY.md) para o estado atualizado do desenvolvimento.
