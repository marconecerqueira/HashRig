# Instalar o HashRig no Raspberry Pi

> **Roteiro criado em 05/12/2026.** Opção escolhida: **serviço `systemd` do usuário
> `umbrel`** (Opção B do `docs/04-plano-painel-no-pi.md`).
> Regra: **um comando por vez**, ler a saída antes de seguir.
> Precisa de senha **uma única vez** (instalar o `python3.13-venv`).

---

## Antes de começar

Confira no Mac:

```bash
ssh -o BatchMode=yes umbrel@100.108.202.92 'echo ok'
```

Se responder `ok`, a chave SSH está funcionando e você pode seguir.
Se pedir senha ou der erro, pare aqui e resolva o acesso primeiro.

**O que NÃO fazer:**
- Não copiar o `.venv` do Mac (é de outro sistema; não funciona no Pi).
- Não copiar o `config.toml` junto com o código: ele tem segredos e vai separado.
- Não copiar o `minerador.db` de demonstração: o Pi começa com banco novo.
- Não deixar o Painel do Mac e o do Pi ligados ao mesmo tempo com o mesmo bot do
  Telegram: você receberia alertas duplicados.

---

## Passo 1 — Copiar o código (sem segredos, sem lixo)

No Mac, dentro da pasta do projeto:

```bash
cd "$HOME/Desktop/Painel de controle"
tar --no-xattrs -czf - minerador deploy pyproject.toml config.example.toml Dockerfile README.md LICENSE \
  | ssh umbrel@100.108.202.92 'mkdir -p ~/painel && tar -xzf - -C ~/painel'
```

Copiamos **só o que o Pi precisa** (1,6 MB). Ficam de fora, de propósito:
`.venv`, `.git`, `macos`, `build`, `minerador.egg-info`, `design-system`, `tests`,
bancos de dados, logs e o `config.toml`.

Confira no Pi:

```bash
ssh umbrel@100.108.202.92 'ls ~/painel; echo; du -sh ~/painel'
```

Devem aparecer `Dockerfile`, `minerador/`, `deploy/`, `pyproject.toml`, `tests/` e
NÃO deve aparecer `config.toml`.

---

## Passo 2 — Habilitar a criação de ambiente virtual (a única senha)

```bash
ssh -t umbrel@100.108.202.92 'sudo apt-get install -y python3.13-venv'
```

Digite a senha do painel do umbrelOS no seu Mac (nada aparece na tela enquanto digita).
Se já estiver instalado, o `apt` apenas avisa e não faz nada.

**Por que precisa:** o Python do Pi vem sem `pip` e sem `ensurepip`; sem este pacote é
impossível criar o ambiente isolado onde o Painel vai rodar.

---

## Passo 3 — Criar o ambiente e instalar o Painel

```bash
ssh umbrel@100.108.202.92 'cd ~/painel && python3 -m venv .venv && .venv/bin/pip install --upgrade pip && .venv/bin/pip install .'
```

Demora 1–3 minutos no Pi. A saída deve terminar com algo como
`Successfully installed fastapi-… httpx-… minerador-0.1.0 …`.

Confira:

```bash
ssh umbrel@100.108.202.92 '~/painel/.venv/bin/minerador --help | head -5'
```

---

## Passo 4 — Copiar a configuração (com segredos) e preparar os dados

No Mac:

```bash
scp "$HOME/Desktop/Painel de controle/config.toml" umbrel@100.108.202.92:/home/umbrel/painel/config.toml
```

No Pi, proteger o arquivo e criar a pasta de dados:

```bash
ssh umbrel@100.108.202.92 'chmod 600 ~/painel/config.toml && mkdir -p ~/painel/data && ls -l ~/painel/config.toml'
```

A permissão deve aparecer como `-rw-------` (só o dono lê).

**Ajustar o caminho do banco** para absoluto, dentro de `data/`. Abra o arquivo:

```bash
ssh umbrel@100.108.202.92 'nano ~/painel/config.toml'
```

Na seção `[server]`, deixe assim (só essa linha muda):

```toml
db_path = "/home/umbrel/painel/data/minerador.db"
```

Salvar: `Ctrl+O`, `Enter`, `Ctrl+X`.

---

## Passo 5 — Testar à mão, antes de criar o serviço

```bash
ssh umbrel@100.108.202.92 'cd ~/painel && .venv/bin/python -m minerador --config config.toml'
```

Deve aparecer `Uvicorn running on http://0.0.0.0:8080`.

Agora, **no Mac**, abra no navegador:

```
http://umbrel:8080
```

Se o painel abrir, está funcionando. Volte ao Terminal e pare com `Ctrl+C`.

Se não abrir, veja a seção "Problemas comuns" no fim deste roteiro.

---

## Passo 6 — Criar o serviço que inicia sozinho

```bash
ssh umbrel@100.108.202.92 'mkdir -p ~/.config/systemd/user && cp ~/painel/deploy/hashrig.service ~/.config/systemd/user/hashrig.service && systemctl --user daemon-reload && systemctl --user enable --now hashrig.service'
```

Confira o estado:

```bash
ssh umbrel@100.108.202.92 'systemctl --user status hashrig.service --no-pager | head -12'
```

Deve dizer `Active: active (running)`.

### Garantir que roda sem ninguém logado

O `linger` já foi ativado em 05/12/2026 (o timer de saúde usa isso). Confirme:

```bash
ssh umbrel@100.108.202.92 'loginctl show-user umbrel -p Linger'
```

Precisa responder `Linger=yes`. Se responder `no`:

```bash
ssh -t umbrel@100.108.202.92 'sudo loginctl enable-linger umbrel'
```

---

## Passo 7 — Desligar o Painel do Mac (evitar duplicidade)

Depois que o do Pi estiver estável:

```bash
launchctl bootout gui/$(id -u)/local.painel-de-controle
```

Para religar no Mac algum dia (parando o do Pi antes):

```bash
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/local.painel-de-controle.plist
```

---

## Passo 8 — Teste final: reiniciar o Pi

```bash
ssh -t umbrel@100.108.202.92 'sudo reboot'
```

Espere ~1 minuto e confira:

```bash
ssh umbrel@100.108.202.92 'systemctl --user is-active hashrig.service; ss -tlnH | grep 8080'
```

Depois abra `http://umbrel:8080` no iPhone, **com o Wi-Fi desligado** (só 4G + Tailscale).
Se abrir, a Fase 5 (parte B) está cumprida.

---

## Ver logs e acompanhar

```bash
# últimas linhas
ssh umbrel@100.108.202.92 'journalctl --user -u hashrig.service -n 40 --no-pager'

# ao vivo (sair com Ctrl+C)
ssh -t umbrel@100.108.202.92 'journalctl --user -u hashrig.service -f'
```

---

## Atualizar o Painel depois de mexer no código

No Mac:

```bash
cd "$HOME/Desktop/Painel de controle"
tar --no-xattrs -czf - minerador deploy pyproject.toml config.example.toml Dockerfile README.md LICENSE \
  | ssh umbrel@100.108.202.92 'tar -xzf - -C ~/painel'
```

No Pi (reinstalar e reiniciar):

```bash
ssh umbrel@100.108.202.92 'cd ~/painel && .venv/bin/pip install -q . && systemctl --user restart hashrig.service'
```

O `config.toml` e o banco **não são tocados** por esse comando.

---

## Desinstalar (voltar atrás)

```bash
ssh umbrel@100.108.202.92 'systemctl --user disable --now hashrig.service; rm -f ~/.config/systemd/user/hashrig.service; systemctl --user daemon-reload'
```

O código continua em `~/painel`; apague com `rm -rf ~/painel` se quiser (isso apaga
o banco e o config — faça backup antes).

---

## Problemas comuns

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| `python3 -m venv` falha com `ensurepip` | Falta o pacote | Repetir o Passo 2 |
| `pip install .` falha por rede | Pi sem internet | Conferir a ponte do Mac / Tailscale |
| `Address already in use` na 8080 | Já existe um processo na porta | `ss -tlnp \| grep 8080` e parar o processo antigo |
| Painel abre mas sem dados dos mineradores | Pi fora da rede dos mineradores | Normal na França; resolver em Portugal |
| Serviço `failed` | Caminho errado no `ExecStart` | `journalctl --user -u hashrig.service -n 30` |
| Painel some depois de reiniciar | `linger` desligado | Passo 6, conferir `Linger=yes` |
| Microfone da Leda bloqueado | Página HTTP, não segura | Usar HTTPS (`tailscale serve`) ou Leda só por texto |
| Alertas duplicados no Telegram | Mac e Pi ligados juntos | Passo 7 |

---

## O que este roteiro NÃO resolve

- **Microfone da Leda:** exige HTTPS. Hoje é feito no Mac com
  `tailscale serve --https=8443`. No Pi, isso pede `sudo` e será tratado na Fase 5.2.
- **Mineradores na LAN:** só funcionam quando o Pi estiver na mesma rede que eles.
- **Ícone na tela do umbrelOS:** é a Opção A, para depois (Fase 5.3).
- **Senha do umbrelOS na frente do painel:** só a Opção A dá isso. Aqui a proteção é o
  middleware (só `127.0.0.1` e `100.64.0.0/10`) mais a Tailscale.
