# AGENTS.md

HashRig: um único processo FastAPI (pacote `minerador`) que coleta mineradores Bitcoin (LuxOS/AxeOS/pools), grava em SQLite e serve o painel web. O `CLAUDE.md` é a referência detalhada de arquitetura e regras de negócio; o `DESIGN.md` é a referência de visual e acessibilidade. Leia o `CLAUDE.md` antes de mexer em collector, alertas, finanças ou front-end.

## Design (leia antes do front-end)

- **`DESIGN.md`** é a fonte única das regras visuais: cores/tokens, tipografia, componentes, acessibilidade, movimento e checklist.
- Antes de alterar `minerador/static/index.html`, leia ao menos as seções **2 (cores)**, **5 (a11y)** e **8 (checklist)**.
- Use as variáveis de `:root` (claro e escuro). Não invente cor, fonte, sombra ou animação; se a decisão mudar, atualize o `DESIGN.md` no mesmo commit.
- Skills de design/front-end disponíveis e quando usar cada uma: `docs/agents/design-frontend.md`.
- Validação mínima: `.venv/bin/pytest -q` e Lighthouse do painel com acessibilidade, boas práticas e SEO em **1,00**.

## Comandos

```bash
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/pytest                                            # todos os testes
.venv/bin/pytest tests/test_blocos.py::nome_do_teste -q     # um teste só
.venv/bin/python tools/simulador.py &                       # LuxOS :14028, AxeOS/pools :18081
.venv/bin/python -m minerador --config config.demo.toml     # painel em http://localhost:8080
.venv/bin/python -m minerador --config config.toml --telegram-test
.venv/bin/python -m minerador --procurar [192.168.1.0/24]   # só lê a rede e imprime [[miners]]
macos/build.sh                                              # app de barra de menu (SwiftUI)
```

- Não há linter, formatter, typecheck nem build do front-end.
- No Mac do usuário o painel real roda pelo launchd. Depois de mudar Python: `launchctl kickstart -k gui/$(id -u)/local.painel-de-controle`. **Não** use `pkill` + `nohup`: duplica o processo e a porta fica ocupada.
- `minerador/static/` é servido direto do disco: basta recarregar a página.
- Peça confirmação antes de commit ou push. Mensagens de commit em português.

## Arquitetura (o que não dá para adivinhar pelos nomes)

- `app.py`: cria o FastAPI e roda o `Collector` como task asyncio no `lifespan`. Escuta só em `127.0.0.1`; acesso remoto é por Tailscale (ou proxy do Umbrel). Nunca exponha na LAN.
- `sources/`: um módulo por fonte, sempre separando `parse(...)` (puro, testado com JSON fixo das APIs reais) de `fetch(...)` (I/O). Todos devolvem modelos de `models.py`.
- `collector.py`: laço de coleta, gravação no SQLite e `snapshot()` de `/api/status`. Guarda a última leitura boa de cada pool (`pool_grace_s`) para falha passageira de API não virar alarme falso.
- `alerts.py`, `finance.py`, `blocks.py`, `control.py`, `leda.py` têm regras próprias — leia o `CLAUDE.md` antes de alterá-los.
- `static/index.html` é o painel inteiro (HTML + CSS + JS puro, sem framework nem build). O gráfico e os cartões dependem de `/api/status`, `/api/history` e `/api/blocks`.
- Ao adicionar fonte ou campo novo, atualize também `tools/simulador.py` e os testes.
- `config.toml` não é versionado; `config.example.toml` documenta as chaves e `config.demo.toml` aponta para o simulador.

## Armadilhas

- Repositório **público**: nunca commite carteiras reais, IPs, tokens ou `config.toml`. Testes e config de demo usam endereços fictícios.
- Todo `POST` exige o cabeçalho `X-Minerador: 1` (proteção CSRF). O front-end e o app de barra de menu já o enviam.
- Front-end precisa ser leve (o Mac do usuário tem pouca RAM): animações só com `transform`/`opacity`, parar fora da tela, respeitar `prefers-reduced-motion` e a classe `html.leve`. Evite `backdrop-filter` e animações de `background-position`.
- O middleware de `app.py` força `Cache-Control: no-cache` em tudo que não é `/api/`; não remova sem motivo (o Safari mostrava ícones antigos).
- Swift (`macos/HashRigBarra.swift`): não concatene `String` com ternários encadeados (o compilador trava por minutos) e não use SF Symbols dentro de `Text` da barra — use o caractere `₿`.
- `tests/test_integracao.py` roda o `Collector` de verdade contra o simulador (TCP real em porta efêmera, HTTP via ASGI, sem rede). Testes de parser usam JSON fixo.
- A imagem Docker é publicada pelo CI a cada push no `main` que mexa em `minerador/`, `pyproject.toml`, `Dockerfile`, `deploy/umbrel/` ou `config.example.toml`. O app do Umbrel fica em outro repositório (`marconecerqueira/umbrel-loja`).

## GitNexus (grafo de código)

- Índice local em `.gitnexus/` (~28 MB), ignorado pelo git. **Não commitar.**
- Roda com **Node 22 isolado**, não com o Node do sistema: `~/.local/node-v22.23.5-darwin-x64/bin`. O Node 26 quebra os bindings nativos (`native worker abort`).
- Reindexar depois de mudanças grandes:
  ```bash
  cd "$HOME/Desktop/Painel de controle"
  PATH="$HOME/.local/node-v22.23.5-darwin-x64/bin:$PATH" gitnexus analyze --index-only
  ```
- MCP configurado no OpenCode (`~/.config/opencode/opencode.json`) com o Node 22 e `dist/cli/index.js`. Consultando de outro diretório, passar `repo` com o caminho deste projeto.
- **Sem busca full-text (BM25):** a extensão FTS do LadybugDB não tem build para macOS Intel (`osx_amd64` → 404). Consultas por símbolo, contexto e impacto funcionam.
- Swift (`macos/`) fica fora do grafo.
- Licença PolyForm Noncommercial: uso pessoal ok; comercial exige licença.

## Idioma

UI, logs, docstrings e mensagens de commit em **português (PT-BR)**. O nome visível do app é "HashRig"; o pacote Python continua `minerador` e a pasta no Pi continua `/home/umbrel/painel`.
