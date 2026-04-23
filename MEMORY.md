# MEMORY.md — Gamer Life 2D

> Leia este arquivo ao iniciar qualquer sessao de trabalho no projeto.
> Atualize ao final de cada sessao com o que foi feito.

---

## Estado Atual do Projeto

**Data da ultima atualizacao**: 2026-04-14
**Fase**: Planejamento concluido — pronto para implementacao

---

## O Que Foi Feito

### Sessao 1 — 2026-04-14 (Planejamento)
- [x] Levantamento completo de requisitos com o usuario
- [x] Definicao da stack tecnica: **Python 3 + Pygame**
- [x] Arquitetura completa definida (ver CLAUDE.md)
- [x] Criado `CLAUDE.md` com toda a documentacao do projeto
- [x] Criado `MEMORY.md` (este arquivo)

**Decisoes tomadas**:
- Resolucao: 1280x720
- Teclas do minigame: Q W E R T (em sequencias)
- 3 idiomas: PT-BR (padrao), EN, FR
- Precos: Computador $500, Cadeira $200, Comida $20/$50
- Penalidade de saude: começa apos 3 dias sem comer

---

## O Que Falta Fazer

### Prioridade Alta (Core do Jogo)
- [ ] `main.py` — ponto de entrada e loop principal
- [ ] `game/constants.py` — cores, FPS, tamanhos
- [ ] `game/settings.py` — carrega/salva configuracoes (audio, idioma)
- [ ] `game/player.py` — estado do jogador, next_day(), penalidades
- [ ] `game/localization.py` — sistema PT/EN/FR
- [ ] `game/scenes/base_scene.py` — classe base das cenas
- [ ] `game/scenes/main_menu.py` — menu inicial com configuracoes
- [ ] `game/ui/hud.py` — HUD com dinheiro, dias, fome, vida

### Prioridade Media (Mundo e Navegacao)
- [ ] `game/scenes/game_world.py` — mapa externo navegavel
- [ ] `game/ui/map_overlay.py` — overlay do mapa (tecla M)
- [ ] `game/scenes/house_scene.py` — interior da casa
- [ ] `game/scenes/plaza_scene.py` — praca com mercados

### Prioridade Baixa (Conteudo)
- [ ] `game/scenes/shop_scene.py` — interface de loja
- [ ] `game/scenes/work_scene.py` — cena de trabalho
- [ ] `game/minigames/video_editing.py` — minigame de edicao
- [ ] `data/save.json` — sistema de save/load
- [ ] Assets (sprites, sons, fontes)

---

## Arquitetura Resumida

```
main.py
  └── SceneManager
        ├── MainMenu       (configuracoes: audio, idioma)
        ├── GameWorld      (exploracao exterior, mapa M)
        ├── HouseScene     (casa com moveis atualizaveis)
        ├── PlazaScene     (praca: 2 mercados + chafariz)
        ├── ShopScene      (comprar itens)
        └── WorkScene      (minigame: pressionar Q W E R T)

Player
  - money, days, hunger, health
  - computer: "old"/"new", chair: "old"/"new"
  - next_day() → avança o tempo

HUD (em todas as cenas de jogo)
  - Dinheiro | Dias | Barra Fome | Barra Vida

Localization
  - locale: "pt" | "en" | "fr"
  - loc.get("key") retorna string no idioma atual
```

---

## Decisoes de Design Importantes

| Decisao | Escolha | Motivo |
|---------|---------|--------|
| Engine | Pygame | Simples, Python puro, sem dependencias pesadas |
| Perspectiva | Top-down 2D | Adequado para simulacao de vida |
| Salvamento | JSON | Facil de debugar e editar |
| Minigame keys | Q W E R T | Teclas proximas, faceis de pressionar |
| Penalidade fome | 3 dias sem comer = perde vida | Equilibrio entre desafio e diversao |
| Idioma padrao | PT-BR | Usuario e brasileiro |

---

## Notas para Proxima Sessao

1. Comecar por `main.py` + `constants.py` + `settings.py` (fundacao)
2. Depois `player.py` + `localization.py`
3. Depois o `main_menu.py` (primeira tela jogavel)
4. Testar idiomas no menu antes de avancar para as cenas de jogo
5. Sprites: usar `pygame.draw` inicialmente (retangulos coloridos) e substituir depois

---

## Comandos Uteis

```bash
# Instalar dependencias
pip install pygame

# Rodar o jogo
python main.py

# Estrutura de pastas a criar
mkdir -p game/scenes game/minigames game/ui assets/fonts assets/sounds assets/sprites data
```
