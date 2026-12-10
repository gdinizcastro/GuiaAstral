#!/usr/bin/env bash
# Instala ou atualiza o serviço GuiaAstral num VPS Ubuntu 24.04.
#
# Uso (no servidor, como root):
#   bash instalar.sh servico.guiaastral.shop
#
# Pode rodar de novo a qualquer momento para atualizar o código: a configuração
# em /etc/guiaastral e os dados em /var/lib/guiaastral são preservados.
set -euo pipefail

DOMINIO="${1:-}"
REPO="https://github.com/gdinizcastro/GuiaAstral.git"
RAMO="${RAMO:-main}"
APP=/opt/guiaastral
DADOS=/var/lib/guiaastral
CONF=/etc/guiaastral

if [[ $EUID -ne 0 ]]; then echo "Rode como root (sudo bash instalar.sh DOMINIO)"; exit 1; fi
if [[ -z "$DOMINIO" ]]; then echo "Informe o domínio do serviço, ex.: bash instalar.sh servico.guiaastral.shop"; exit 1; fi

echo "==> Instalando pacotes do sistema"
apt-get update -q
DEBIAN_FRONTEND=noninteractive apt-get install -y -q \
  git python3-venv python3-pip \
  libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 \
  fonts-ebgaramond fonts-lato fonts-dejavu-core \
  caddy ufw

echo "==> Memória de troca (swap) de 1 GB, por segurança"
if ! swapon --show | grep -q /swapfile; then
  fallocate -l 1G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile
  grep -q /swapfile /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

echo "==> Usuário e pastas"
id guiaastral >/dev/null 2>&1 || useradd --system --home "$DADOS" --shell /usr/sbin/nologin guiaastral
mkdir -p "$DADOS/dados" "$DADOS/textos" "$DADOS/marca" "$CONF"
chown -R guiaastral:guiaastral "$DADOS"

echo "==> Código"
if [[ -d "$APP/.git" ]]; then
  git -C "$APP" fetch -q origin "$RAMO" && git -C "$APP" checkout -q "$RAMO" && git -C "$APP" reset -q --hard "origin/$RAMO"
else
  git clone -q --branch "$RAMO" "$REPO" "$APP"
fi
python3 -m venv "$APP/.venv"
"$APP/.venv/bin/pip" install -q --upgrade pip
"$APP/.venv/bin/pip" install -q "$APP/servico"

echo "==> Configuração"
if [[ ! -f "$CONF/guiaastral.env" ]]; then
  cp "$APP/deploy/guiaastral.env.exemplo" "$CONF/guiaastral.env"
  sed -i "s|^SEGREDO_WEBHOOK=.*|SEGREDO_WEBHOOK=$(openssl rand -hex 32)|" "$CONF/guiaastral.env"
  echo "    Criei $CONF/guiaastral.env (com um SEGREDO_WEBHOOK novo). Preencha o resto com: nano $CONF/guiaastral.env"
fi
chown root:guiaastral "$CONF/guiaastral.env"
chmod 640 "$CONF/guiaastral.env"

echo "==> Serviço"
cp "$APP/deploy/guiaastral.service" /etc/systemd/system/guiaastral.service
systemctl daemon-reload
systemctl enable -q guiaastral
systemctl restart guiaastral

echo "==> HTTPS com Caddy em https://$DOMINIO"
sed "s|DOMINIO|$DOMINIO|" "$APP/deploy/Caddyfile.modelo" > /etc/caddy/Caddyfile
systemctl reload caddy || systemctl restart caddy

echo "==> Firewall (SSH, HTTP e HTTPS)"
ufw allow OpenSSH >/dev/null
ufw allow 80/tcp >/dev/null
ufw allow 443/tcp >/dev/null
ufw --force enable >/dev/null

sleep 3
if curl -fsS http://127.0.0.1:8000/saude >/dev/null; then
  echo "Pronto! Teste no navegador: https://$DOMINIO/saude"
else
  echo "O serviço não respondeu. Veja o motivo com: journalctl -u guiaastral -n 50"
  exit 1
fi
