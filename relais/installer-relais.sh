#!/usr/bin/env bash
# Installe le relais Flux comme service Linux (Linux Mint, Ubuntu, Ubuntu Server, Debian).
#
#   sudo ./installer-relais.sh                 installation ou mise à jour (questions simples)
#   sudo ./installer-relais.sh --port 8443     sans question sur le port
#   sudo ./installer-relais.sh --desinstaller  retire le service (garde les réglages dans /var/lib/flux-relais)
#
# Après l'installation :
#   flux-relais statut                PC Flux connectés
#   sudo systemctl restart flux-relais
#   journalctl -u flux-relais -f      journal en direct
set -euo pipefail

DOSSIER_PROG=/opt/flux-relais
DOSSIER_DONNEES=/var/lib/flux-relais
UTILISATEUR=flux-relais
SERVICE=/etc/systemd/system/flux-relais.service
COMMANDE=/usr/local/bin/flux-relais
ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

PORT=""
DESINSTALLER=0
AUTO=0
while [ $# -gt 0 ]; do
  case "$1" in
    --port) PORT="${2:-}"; shift ;;
    --desinstaller) DESINSTALLER=1 ;;
    --auto|--oui) AUTO=1 ;;
    -h|--help) sed -n '2,13p' "$0"; exit 0 ;;
    *) echo "Option inconnue : $1"; exit 1 ;;
  esac
  shift
done

vert() { printf '\033[1;32m%s\033[0m\n' "$*"; }
bleu() { printf '\n\033[1;34m== %s\033[0m\n' "$*"; }
jaune() { printf '\033[1;33m%s\033[0m\n' "$*"; }
rouge() { printf '\033[1;31m%s\033[0m\n' "$*"; }
demander() {  # demander "question" "défaut" -> réponse
  local reponse
  if [ "$AUTO" = 1 ] || [ ! -t 0 ]; then echo "$2"; return; fi
  read -r -p "$1 [$2] : " reponse || true
  echo "${reponse:-$2}"
}

if [ "$(id -u)" -ne 0 ]; then
  echo "Il faut les droits d'administration : relance avec sudo…"
  exec sudo -- "$0" "$@"
fi

if ! command -v systemctl >/dev/null 2>&1; then
  rouge "systemd est introuvable : ce script vise Linux Mint, Ubuntu et Debian."
  echo "Sans systemd, lancez simplement : python3 flux_relais.py serveur --port 8443"
  exit 1
fi

# --- désinstallation -----------------------------------------------------------------------------
if [ "$DESINSTALLER" = 1 ]; then
  bleu "Désinstallation du relais Flux"
  systemctl disable --now flux-relais 2>/dev/null || true
  rm -f "$SERVICE" "$COMMANDE" /usr/local/bin/flux-relais-configurer
  rm -rf "$DOSSIER_PROG"
  systemctl daemon-reload
  vert "Service retiré. Réglages gardés dans $DOSSIER_DONNEES (supprimez ce dossier pour tout effacer)."
  exit 0
fi

[ -f "$ICI/flux_relais.py" ] || { rouge "flux_relais.py introuvable à côté de ce script."; exit 1; }

# --- 1. Python et cryptography ------------------------------------------------------------------------
bleu "1/5 · Python et le module cryptography"
if command -v apt-get >/dev/null 2>&1; then
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq || jaune "Mise à jour de la liste des paquets impossible, on continue."
  for p in python3 python3-cryptography curl; do
    dpkg -s "$p" >/dev/null 2>&1 || apt-get install -y -qq "$p" || jaune "Paquet $p non installé."
  done
fi
PYTHON=/usr/bin/python3
[ -x "$PYTHON" ] || PYTHON="$(command -v python3 || true)"
[ -n "$PYTHON" ] || { rouge "Python 3 est introuvable. Installez-le (sudo apt install python3) puis relancez."; exit 1; }
if ! "$PYTHON" -c "import cryptography" 2>/dev/null; then
  jaune "cryptography absent des paquets du système : installation dans un environnement séparé."
  apt-get install -y -qq python3-venv >/dev/null 2>&1 || true
  "$PYTHON" -m venv "$DOSSIER_PROG/venv"
  "$DOSSIER_PROG/venv/bin/pip" install -q --upgrade pip
  "$DOSSIER_PROG/venv/bin/pip" install -q -r "$ICI/requirements.txt"
  PYTHON="$DOSSIER_PROG/venv/bin/python"
fi
"$PYTHON" -c "import sys, cryptography; assert sys.version_info >= (3, 9)" \
  || { rouge "Il faut Python 3.9 ou plus récent avec cryptography."; exit 1; }
vert "OK : $("$PYTHON" --version)"

# --- 2. utilisateur et fichiers -----------------------------------------------------------------------
bleu "2/5 · Utilisateur système et fichiers"
id "$UTILISATEUR" >/dev/null 2>&1 || useradd --system --no-create-home --home-dir "$DOSSIER_DONNEES" \
  --shell /usr/sbin/nologin "$UTILISATEUR"
install -d -m 755 "$DOSSIER_PROG"
install -m 644 "$ICI/flux_relais.py" "$DOSSIER_PROG/flux_relais.py"
if [ -f "$ICI/configurer-relais.sh" ]; then
  install -m 755 "$ICI/configurer-relais.sh" "$DOSSIER_PROG/configurer-relais.sh"
  ln -sf "$DOSSIER_PROG/configurer-relais.sh" /usr/local/bin/flux-relais-configurer
fi
install -d -m 755 -o "$UTILISATEUR" -g "$UTILISATEUR" "$DOSSIER_DONNEES"  # statut lisible sans sudo
cat > "$COMMANDE" <<EOF
#!/bin/sh
# Commandes du relais Flux : statut, cles, autoriser CLE, retirer CLE, tester HOTE[:PORT]
exec "$PYTHON" "$DOSSIER_PROG/flux_relais.py" --dossier "$DOSSIER_DONNEES" "\$@"
EOF
chmod 755 "$COMMANDE"
vert "OK : programme dans $DOSSIER_PROG, réglages dans $DOSSIER_DONNEES"

# --- 3. réglages ---------------------------------------------------------------------------------------
bleu "3/5 · Réglages"
CONFIG="$DOSSIER_DONNEES/relais.json"
ANCIEN_PORT=""
if [ -f "$CONFIG" ]; then
  ANCIEN_PORT="$("$PYTHON" -c "import json,sys; print(json.load(open(sys.argv[1])).get('port', ''))" "$CONFIG" 2>/dev/null || true)"
fi
if [ -z "$PORT" ]; then
  echo "Port d'écoute du relais. 443 passe partout (même sur les WiFi d'hôtel ou d'entreprise),"
  echo "à condition que rien d'autre ne l'utilise sur cette machine (serveur web…)."
  PORT="$(demander "Port" "${ANCIEN_PORT:-443}")"
fi
case "$PORT" in ''|*[!0-9]*) rouge "Port invalide : $PORT"; exit 1 ;; esac
if [ "$PORT" -lt 1 ] || [ "$PORT" -gt 65535 ]; then rouge "Port invalide : $PORT"; exit 1; fi
DUCK_DOMAINE=""; DUCK_JETON=""
if [ ! -f "$CONFIG" ] || ! grep -q '"jeton": "[^"]' "$CONFIG" 2>/dev/null; then
  echo
  echo "Facultatif : si ce relais tourne chez vous (box internet), son adresse IP peut changer."
  echo "Un nom gratuit DuckDNS (https://www.duckdns.org) suit ces changements tout seul."
  DUCK_DOMAINE="$(demander "Nom DuckDNS, ex. monrelais (vide = aucun)" "")"
  DUCK_DOMAINE="${DUCK_DOMAINE%.duckdns.org}"
  if [ -n "$DUCK_DOMAINE" ]; then DUCK_JETON="$(demander "Jeton (token) DuckDNS" "")"; fi
fi
"$PYTHON" - "$CONFIG" "$PORT" "$DUCK_DOMAINE" "$DUCK_JETON" <<'EOF'
import json, os, sys
chemin, port, domaine, jeton = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
try:
    d = json.load(open(chemin, encoding="utf-8"))
except (OSError, ValueError):
    d = {}
d.setdefault("cles_autorisees", [])
d.setdefault("connexions_par_hote", 64)
d.setdefault("connexions_par_ip", 200)
d.setdefault("connexions_max", 5000)
d.setdefault("duckdns", {"domaine": "", "jeton": ""})
d["port"] = port
if domaine and jeton:
    d["duckdns"] = {"domaine": domaine, "jeton": jeton}
tmp = chemin + ".tmp"
with open(tmp, "w", encoding="utf-8") as f:
    json.dump(d, f, indent=2, ensure_ascii=False)
os.replace(tmp, chemin)
EOF
chown "$UTILISATEUR:$UTILISATEUR" "$CONFIG"
chmod 640 "$CONFIG"
vert "OK : port $PORT$([ -n "$DUCK_DOMAINE" ] && echo " · DuckDNS $DUCK_DOMAINE.duckdns.org")"

# --- 4. service --------------------------------------------------------------------------------------
bleu "4/5 · Service (démarre tout seul avec la machine)"
cat > "$SERVICE" <<EOF
[Unit]
Description=Relais Flux (accès hors WiFi pour FluxLite et Flux Remote)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=$UTILISATEUR
Group=$UTILISATEUR
ExecStart=$PYTHON $DOSSIER_PROG/flux_relais.py --dossier $DOSSIER_DONNEES serveur
Restart=always
RestartSec=3
Environment=PYTHONUNBUFFERED=1
AmbientCapabilities=CAP_NET_BIND_SERVICE
CapabilityBoundingSet=CAP_NET_BIND_SERVICE
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=$DOSSIER_DONNEES
PrivateTmp=true
PrivateDevices=true
ProtectKernelTunables=true
ProtectKernelModules=true
ProtectControlGroups=true
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
LimitNOFILE=65536

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable flux-relais >/dev/null 2>&1
systemctl restart flux-relais
if command -v ufw >/dev/null 2>&1 && ufw status 2>/dev/null | grep -q "Status: active\|État : actif"; then
  ufw allow "$PORT/tcp" comment "Relais Flux" >/dev/null && vert "Pare-feu (ufw) : port $PORT ouvert."
fi
sleep 2
if "$COMMANDE" tester "127.0.0.1:$PORT"; then
  vert "OK : le relais tourne."
else
  rouge "Le relais ne répond pas. Journal :"
  journalctl -u flux-relais -n 20 --no-pager || true
  exit 1
fi

# --- 5. suite -----------------------------------------------------------------------------------------
bleu "5/5 · Pour le rendre joignable depuis Internet"
IP_LOCALE="$(hostname -I 2>/dev/null | awk '{print $1}')"
IP_PUBLIQUE="$(curl -fsS -m 8 https://api.ipify.org 2>/dev/null || true)"
NOM="${DUCK_DOMAINE:+$DUCK_DOMAINE.duckdns.org}"
NOM="${NOM:-${IP_PUBLIQUE:-votre adresse publique}}"
cat <<EOF

  1. Box internet de CET endroit (une seule fois, uniquement chez vous, jamais chez vos clients) :
     redirigez le port $PORT (TCP) vers cette machine : ${IP_LOCALE:-son adresse locale}.
     (Sur un serveur loué chez un hébergeur, rien à faire : il est déjà joignable.)

  2. Site de Flux : dans le dépôt flux-web, fichier site/relais.json, mettez
        { "hote": "$NOM", "port": $PORT }
     Tous les PC Flux, téléphones FluxLite et Flux Remote le trouvent alors tout seuls.

  3. Vérifiez depuis un autre réseau (partage de connexion 4G par exemple) :
        python3 flux_relais.py tester $NOM:$PORT

  Commandes utiles :
     sudo flux-relais-configurer      menus : port, DuckDNS, PC autorisés, adresse pour le site
     flux-relais statut               PC Flux connectés
     sudo flux-relais autoriser CLÉ   n'accepter que vos clients (clé affichée dans Flux, page FluxLite)
     journalctl -u flux-relais -f     journal en direct
EOF
vert "Installation terminée."
