#!/bin/bash
# Atualiza o HashRig no Raspberry Pi (Portugal) a partir do Mac.
# Pede a senha do Pi UMA vez (o Docker no Pi exige sudo) e faz tudo nessa sessão.
# Se algo falhar, volta ao container anterior sozinho.
set -euo pipefail

PI="umbrel@100.108.202.92"
SRC="$(cd "$(dirname "$0")/.." && pwd)"   # a pasta do projeto, onde este script estiver
NOVA="hashrig:$(date +%Y-%m-%d-%H%M)"   # nome único por deploy: a imagem anterior fica guardada para voltar atrás
REMOTO="/tmp/hashrig-remoto-$$.sh"

echo "1/6 · testar ligação ao Pi"
ssh -o BatchMode=yes -o ConnectTimeout=10 "$PI" 'echo "   ligação ok"' || {
  echo "   ERRO: sem ligação. Confira se o Tailscale está ligado."; exit 1; }

echo "2/6 · enviar o código"
cd "$SRC"
tar --no-xattrs -czf - minerador deploy pyproject.toml config.example.toml Dockerfile README.md LICENSE \
  | ssh "$PI" 'mkdir -p ~/painel && tar -xzf - -C ~/painel'
echo "   enviado"

echo "3/6 · preparar o script que roda no Pi"
cat > "$REMOTO" <<REMOTE
set -euo pipefail
cd /home/umbrel/painel

echo "   containers a correr:"
docker ps --format "     {{.Names}} | {{.Image}} | {{.Status}}"

LINHA=\$(docker ps --format "{{.Names}}|{{.Image}}" | grep -Ei "hashrig|painel" | head -1 || true)
NOME=\$(echo "\$LINHA" | cut -d"|" -f1)
ANTIGA=\$(echo "\$LINHA" | cut -d"|" -f2)
if [ -z "\${NOME:-}" ]; then
  echo "   ERRO: não encontrei o container do painel. Nada foi alterado."; exit 1
fi
echo "   container do painel: \$NOME (imagem \$ANTIGA)"

echo "   construindo a imagem $NOVA ..."
docker build -q -t "$NOVA" . >/dev/null
echo "   imagem construída"

REDE=\$(docker inspect -f '{{.HostConfig.NetworkMode}}' "\$NOME")
REINICIO=\$(docker inspect -f '{{.HostConfig.RestartPolicy.Name}}' "\$NOME")
VOLUMES=\$(docker inspect -f '{{range .Mounts}}-v {{.Source}}:{{.Destination}} {{end}}' "\$NOME")
echo "   rede=\$REDE  reinício=\$REINICIO  volumes=\${VOLUMES:-nenhum}"

echo "   parando o container antigo (a porta 8080 é dele) ..."
docker stop "\$NOME" >/dev/null
docker rename "\$NOME" "\${NOME}-old"
docker run -d --name "\$NOME" --restart "\$REINICIO" --network "\$REDE" \$VOLUMES "$NOVA" >/dev/null

pagina() {
  if command -v curl >/dev/null 2>&1; then curl -s --max-time 10 http://127.0.0.1:8080/
  else python3 -c "import urllib.request;print(urllib.request.urlopen('http://127.0.0.1:8080/',timeout=10).read().decode())"
  fi
}

echo "   esperando o painel responder (até 90 s) ..."
HTML=""
for i in \$(seq 1 18); do
  sleep 5
  HTML=\$(pagina || true)
  if [ -n "\$HTML" ]; then
    echo "   respondeu depois de \$((i*5)) s"
    break
  fi
done

if [ -z "\$HTML" ]; then
  echo "   o painel não respondeu. Últimas linhas do log do container novo:"
  docker logs --tail 25 "\$NOME" 2>&1 | sed 's/^/     /' || true
fi
# verificação genérica: a página respondeu e é o HashRig (não depende de nenhum desenho específico)
if [ -n "\$HTML" ] && [ "\$(echo "\$HTML" | grep -c '<title>HashRig</title>' || true)" != "0" ]; then
  echo "   SUCESSO: painel no ar e a responder como HashRig."
  echo "   (bytes=\${#HTML})"
  docker rm -f "\${NOME}-old" >/dev/null 2>&1 || true
  echo "   container antigo removido (a imagem \$ANTIGA continua no Pi para voltar atrás)."
  echo "   para voltar atrás: a imagem anterior é \$ANTIGA."
  docker ps --format "     {{.Names}} | {{.Image}} | {{.Status}}" | grep -E "\$NOME"
else
  echo "   PROBLEMA: a página não respondeu como HashRig."
  echo "   --- diagnóstico (antes de reverter) ---"
  echo "   estado do container novo:"
  docker inspect -f '     status={{.State.Status}} exit={{.State.ExitCode}} erro={{.State.Error}}' "\$NOME" 2>&1 || true
  echo "   containers na porta 8080 agora:"
  docker ps --format "     {{.Names}} | {{.Image}} | {{.Status}}" 2>&1 | sed 's/^/   /' || true
  echo "   bytes recebidos: \${#HTML}"
  echo "   título entregue: \$(echo "\$HTML" | grep -o '<title>[^<]*</title>' | head -1)"
  echo "   primeiras linhas do log do container novo:"
  docker logs --tail 30 "\$NOME" 2>&1 | sed 's/^/     /' || true
  echo "   --- fim do diagnóstico ---"
  docker rm -f "\$NOME" >/dev/null 2>&1 || true
  docker rename "\${NOME}-old" "\$NOME"
  docker start "\$NOME" >/dev/null
  echo "   revertido: o painel está como antes."
  exit 1
fi
REMOTE

ssh "$PI" 'cat > ~/painel/atualizar-remoto.sh' < "$REMOTO"
rm -f "$REMOTO"

echo "4/6 · rodar no Pi (vai pedir a senha; ao digitar nada aparece)"
echo "      senha = a mesma do painel do umbrelOS"
ssh -t "$PI" 'sudo --prompt="Senha do Pi: " bash ~/painel/atualizar-remoto.sh'

echo "5/6 · conferir do Mac (pelo Tailscale)"
CODIGO=$(curl -s -o /dev/null -w "%{http_code}" --max-time 20 http://100.108.202.92:8080/ || echo 000)
echo "   resposta http: $CODIGO"
curl -s --max-time 20 http://100.108.202.92:8080/ | grep -o '<title>[^<]*</title>' | head -1

echo "6/6 · pronto"
