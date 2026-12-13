# DESIGN.md — Diretrizes de Visual e Acessibilidade do HashRig

Este documento consolida as regras de design, cores, tipografia e acessibilidade do HashRig. Use-o como referência ao alterar `minerador/static/index.html`.

> **Para agentes:** leia este arquivo antes de mexer no front-end. As regras daqui vêm antes de preferências estéticas da tarefa. Se uma decisão visual mudar, atualize o `DESIGN.md` no mesmo commit.

---

## 1. Princípios

- **Leveza**: o Mac do usuário tem pouca RAM. Animações apenas com `transform`/`opacity`, parar quando fora da tela (classe `paused`), respeitar `prefers-reduced-motion` e a classe `html.leve`.
- **Sem backdrop-filter**: pesa na renderização. Cartões usam `color-mix` com transparência, não `backdrop-filter`.
- **Sem animação de `background-position`**: forçar repintura. Fundo anima apenas com `transform`.
- **UI, logs, docstrings e commits em português (PT-BR).**

---

## 2. Cores (tokens CSS em `:root`)

Variáveis definidas no topo de `index.html`. Não invente cores novas fora dos tokens.

| Token | Uso | Modo escuro (`prefers-color-scheme: dark`) |
|-------|-----|--------------------------------------------|
| `--page` | Fundo da página | `#0A111A` |
| `--surface` | Fundo de cartões/diálogos | `#111C2A` |
| `--ink` | Texto principal | `#F8FAFC` |
| `--ink-2` | Texto secundário | `#CBD5E1` |
| `--muted` | Texto auxiliar (mínimo WCAG AA 4.5:1) | `#94A3B8` |
| `--hair` | Bordas finas | `#1E2E42` |
| `--track` | Fundo de barras/métricas | `#192638` |
| `--good` / `--good-text` | Sucesso / positivo | `#10B981` / `#34D399` |
| `--warning` | Atenção | `#FAB219` |
| `--serious` | Sério | `#FB923C` |
| `--critical` / `--loss-text` | Crítico / negativo | `#EF4444` / `#F87171` |
| `--accent` | Destaque, links, foco | `#10B981` |
| `--cyan` | Fluxo de ar / telemetria | `#38BDF8` |
| `--glass` | Cartão vidro (72% superfície) | `color-mix(...)` |
| `--glass-edge` | Borda dos cartões vidro | `color-mix(...)` |

**Regra de contraste**: texto `--muted` deve manter pelo menos 4.5:1 contra o fundo em ambos os modos. No modo claro os valores são `--muted: #52627A` (5,66:1 sobre `--page`) e `--accent: #15803D` (4,58:1); no escuro, `--muted: #94A3B8` e `--accent: #22C55E`.

---

## 3. Tipografia

- Fonte principal: **Barlow** (servida localmente em `static/fonts/`).
- Fonte condensada: **Barlow Semi Condensed** (títulos, números grandes, métricas).
- Tamanho base: `15px/1.45`.
- Títulos de seção (`h2`): maiúsculas, espaçadas (`letter-spacing: .14em`), cor `--ink-2`.
- Números em colunas e telemetria (TH/s, €, Watts, datas): fonte monoespaçada (`--mono`) com `font-variant-numeric: tabular-nums` (`.num`, `.v`, `.hb-num`, `.nq2-hash b`, `.totals .v`, `.fin-cmp-val`).

---

## 4. Componentes visuais

### Cartões de máquina (`.card.mcard`)
- Fundo vidro (`--glass`), borda `--glass-edge`, `border-radius: 12px`, padding `16px`.
- `aria-label` deve incluir: nome da máquina, status (online/offline/etc.) e hashrate quando disponível.
- Título do card (`card-title`) com nome da máquina.
- Subtítulo (`msub`) com tipo, modelo, moeda, modo, firmware — separados por ` · `.
- Status em pílula (`.pill.online`, `.pill.warning`, `.pill.offline`, `.pill.unknown`, `.pill.idle`).

### Cartões NERDQaxe (`.mcard.nq2`)
- Visor de máquina com ponto de status piscando (`Ao vivo` em verde, `Atenção` em ouro, `Offline` em vermelho — só o ponto pisca), nome grande (`nq2-name`), data e hora ao vivo com segundos, shares, gráfico largo de hashrate (`nq2-chart`) com eficiência (`J/TH`) e hashrate gigante (`nq2-hash`).
- Blocos laterais: ventoinha girando com RPM (`nq2-tile.fan`), bolsa com água de temperatura (`nq2-tile.nq2-temp`) em 3 faixas de cor (`cold` azul, `mid` verde, `hot` vermelho) e quadro elétrico/ASIC (`nq2-tile.asic`) com chip do núcleo, voltagem (`V`), corrente (`A`) e gráfico embaixo.
- Rodapé (`nq2-ipbar`) com o IP local da máquina (ou conexão da pool para máquinas sem IP) e tempo da leitura.
- Animações de ponto, ventoinha, ondas e bolhas respeitam `html.leve`, `prefers-reduced-motion` e `.paused`.

### Bays do rack (`.bay`)
- Link `<a>` apontando para `#m-<id>`; o nome acessível vem do próprio conteúdo (nome, hashrate, estado e valor), sem `aria-label` — assim o texto visível nunca diverge do que o leitor de tela anuncia.
- LED (`.led`) é decorativo (`aria-hidden="true"`); o estado aparece como texto em `.bay-state`.
- `.bay-bar` é `role="progressbar"` com `aria-valuenow/min/max` e `aria-label`.

### Métricas (`.metric`)
- `.metric .k` = rótulo (cor `--muted`).
- `.metric .v` = valor (fonte condensada, `tabular-nums`).
- Classes de estado: `.warning` (ouro), `.critical` (vermelho), `.gain` (verde), `.loss` (vermelho).

### Barras de progresso (`.meter`, `.bay-bar`, `role="progressbar"`)
- Sempre com `aria-valuenow`, `aria-valuemin`, `aria-valuemax` e `aria-label` descritivo.

### SVGs e ícones
- Decorativos: `aria-hidden="true"`.
- Informativos (gráficos, sparklines): `role="img"` + `aria-label` descritivo.
- Fan SVG da NQ2: `aria-hidden="true"`.

---

## 5. Acessibilidade (a11y)

### Navegação por teclado
- Todos os elementos interativos são `<button>` ou `<a>`.
- `:focus-visible` com `outline: 2px solid var(--accent)` e `outline-offset: 2px` em botões, links, inputs, selects e cards (`.card:focus-within` realça a borda).
- Link "Pular para o conteúdo principal" (`.skip-link`) no topo do `<body>`.
- `<main id="main-content">` como landmark principal.

### Leitores de tela
- Cards `<article>` com `aria-label` descritivo (nome + status + hashrate).
- LEDs de status funcionais têm `aria-label="Status: ..."` + `role="status"`; LEDs puramente decorativos usam `aria-hidden="true"`.
- O estado sempre existe como texto visível ao lado do LED (evita anúncio repetido a cada atualização).
- Meters com `role="progressbar"` e valores `aria-valuenow/min/max`.
- SVGs informativos com `role="img"` + `aria-label`.
- Links externos (`target="_blank"`): incluir `<span class="visually-hidden">(abre em nova aba)</span>`.
- Alertas: banner com `role="alert"`, cada item com ícone SVG `aria-hidden="true"` e botão de fechar com `aria-label`.

### Redução de movimento
- Respeitar `prefers-reduced-motion: reduce` e `html.leve`.
- Animações só com `transform`/`opacity`.
- `html.leve *` zera animações e transições.

### Idioma
- `<html lang="pt-BR">`.
- Todos os textos visíveis em português.

---

## 6. Layout

- `.grid` com `flex-wrap`, `flex: 1 1 330px` — sem colunas vazias nem buracos entre cartões de alturas diferentes.
- Rack (topo) usa `grid-template-columns: repeat(auto-fit, minmax(160px, 1fr))`.
- NQ2 visor ocupa largura total (`flex: 1 1 100%`).
- `main` com `max-width: 1160px`, padding `20px 16px 56px`, centralizado.

---

## 7. Modo leve (`html.leve`)

- Interruptor no topo, salvo em `localStorage` (`minerador.leve`).
- Zera animações de `.neo`/`.wx`, tira brilhos externos.
- Globo desenha um quadro só quando algo muda.
- Toda animação nova deve respeitar `leve`.

---

## 8. Checklist antes de alterar o visual

- [ ] Contraste de texto verificado (WCAG AA 4.5:1 mínimo).
- [ ] `:focus-visible` funciona em todos os interativos.
- [ ] `aria-label` descritivo em cards e SVGs informativos; LEDs decorativos com o estado em texto.
- [ ] Ícones são SVG (sem emoji como ícone).
- [ ] `prefers-reduced-motion` e `html.leve` respeitados.
- [ ] Sem `backdrop-filter` nem animação de `background-position`.
- [ ] Testado em modo claro e escuro.
- [ ] Testado em celular (largura < 560px).

---

## 9. Como os agentes usam este arquivo

- `AGENTS.md` (OpenCode, Codex, Cursor e outros) e `CLAUDE.md` (Claude Code) apontam para cá. O `DESIGN.md` é a **fonte única** das regras visuais.
- Antes de alterar o front-end, leia pelo menos: **2 (cores)**, **5 (acessibilidade)** e **8 (checklist)**.
- Não invente cor, fonte, sombra, raio ou animação fora dos tokens de `:root`. Se precisar de algo novo, proponha e atualize este documento.
- Validação mínima depois de qualquer mudança visual:
  1. `.venv/bin/pytest -q`
  2. Lighthouse do painel com acessibilidade, boas práticas e SEO em **1,00** e zero falhas.
  3. Conferir **modo claro e escuro** e uma largura de celular.
- O `design-system/hashrig/MASTER.md` é o artefato gerado pela skill de UI (tokens e paleta sugeridos). Ele **não substitui** este arquivo: em caso de conflito, vale o `DESIGN.md`.
- Regra de ouro: se o código e este documento discordarem, um dos dois está errado — corrija o código ou atualize o documento na mesma mudança.
