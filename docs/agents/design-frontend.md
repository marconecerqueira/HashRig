# Skills de design e front-end

Lista curada das skills disponíveis para mexer na interface do Painel de Controle.
Regra que vale sempre: **`DESIGN.md` manda**. Skill sugere, `DESIGN.md` decide.

## Para que serve cada uma

| Skill | Onde vive | Use quando | Não use para |
|---|---|---|---|
| **ui-ux-pro-max** | `.opencode/skills/` | escolher paleta, tipografia, revisar contraste, acessibilidade, responsividade, gráficos | gerar logo ou ícone final |
| **design** | `.opencode/skills/` | criar ícone, logo, identidade, mockup de marca | mudar layout de página existente |
| **design-system** | `.opencode/skills/` | tokens (primitivo → semântico → componente), especificação de componente | decisão de produto |
| **ui-styling** | `.opencode/skills/` | componentes acessíveis, tema claro/escuro, utilitários de layout | projeto que não usa shadcn/Tailwind (o painel é HTML+CSS puro) |
| **brand** | `.opencode/skills/` | tom de voz, coerência de marca, material de divulgação | código do painel |
| **banner-design** | `.opencode/skills/` | banners, imagens de divulgação, hero | interface do app |
| **slides** | `.opencode/skills/` | apresentação em HTML | tela do painel |
| **browser-qa** | global (ECC) | testar a UI no navegador: console, layout, acessibilidade | escrever o código |
| **click-path-audit** | global (ECC) | revisar se cada botão termina no estado certo | tarefas visuais |
| **loop-design-check** | global (ECC) | revisar um processo automático antes de confiar nele | design visual |
| **inherit-legacy-style** | global (ECC) | extrair convenções de um código antigo para não quebrar estilo | projeto novo |
| **plan-canvas** | global (ECC) | revisar um plano com anotações antes de executar | implementação |

## Combinações que funcionam neste projeto

**Mudança visual de tela**
1. `ui-ux-pro-max` — conferir contraste, hierarquia e acessibilidade.
2. `DESIGN.md` — validar tokens e checklist.
3. `browser-qa` — testar claro/escuro e largura de celular.

**Ícone ou logo**
1. `design` — gerar as opções.
2. `ui-ux-pro-max` — checar se a paleta e a tipografia batem.
3. Prévia em página HTML e aprovação do dono **antes** de substituir os arquivos.

**Componente novo**
1. `design-system` — definir tokens.
2. `ui-ux-pro-max` — checar estados (hover, foco, erro, vazio).
3. `DESIGN.md` — registrar se virar padrão.

## Arquivos de ícone do painel

| Arquivo | Uso |
|---|---|
| `minerador/static/icon.svg` | favicon e PWA (`any`) |
| `minerador/static/icon-192.png` | PWA 192 px |
| `minerador/static/icon-512.png` | PWA 512 px, `any maskable` |
| `minerador/static/apple-touch-icon.png` | iPhone (180 px) |
| `minerador/static/favicon-32.png` | navegador antigo (32 px) |
| `macos/AppIcon.icns` | app de barra de menu |

Trocar o ícone = trocar **todos** os arquivos acima e subir a versão em `?v=` no
`manifest.webmanifest` e no `<head>` do `index.html`, senão o navegador continua
mostrando o antigo em cache.
