#!/usr/bin/env bash
# Configure le relais Flux (fichier relais.json) avec des menus simples.
#
#   sudo bash configurer-relais.sh                         relais installé (/var/lib/flux-relais/relais.json)
#   bash configurer-relais.sh --fichier ./relais.json      autre fichier (relais lancé à la main)
#   bash configurer-relais.sh --site ~/flux-web écrit aussi site/relais.json dans ce dossier
#
# Les changements sont pris en compte par le relais dans les 10 secondes (sauf le port : redémarrage proposé).
set -uo pipefail

FICHIER=/var/lib/flux-relais/relais.json
DEPOT_SITE=""
while [ $# -gt 0 ]; do
  case "$1" in
    --fichier) FICHIER="${2:-}"; shift ;;
    --site) DEPOT_SITE="${2:-}"; shift ;;
    -h|--help) sed -n '2,9p' "$0"; exit 0 ;;
    *) echo "Option inconnue : $1"; exit 1 ;;
  esac
  shift
done

command -v python3 >/dev/null 2>&1 || { echo "Python 3 est nécessaire : sudo apt install python3"; exit 1; }

# Relais installé : il faut les droits pour modifier son fichier (lisible seulement par le relais).
if [ -f "$FICHIER" ] && [ ! -w "$FICHIER" ] && [ "$(id -u)" -ne 0 ]; then
  echo "Il faut les droits d'administration pour modifier $FICHIER : relance avec sudo…"
  exec sudo -- bash "$0" --fichier "$FICHIER" ${DEPOT_SITE:+--site "$DEPOT_SITE"}
fi
if [ ! -f "$FICHIER" ]; then
  mkdir -p "$(dirname "$FICHIER")" 2>/dev/null || { echo "Dossier inaccessible : $(dirname "$FICHIER")"; exit 1; }
  echo '{}' > "$FICHIER" || exit 1
fi

gras() { printf '\033[1m%s\033[0m\n' "$*"; }
vert() { printf '\033[1;32m%s\033[0m\n' "$*"; }
jaune() { printf '\033[1;33m%s\033[0m\n' "$*"; }
rouge() { printf '\033[1;31m%s\033[0m\n' "$*"; }
pause() { echo; read -r -p "Entrée pour continuer…" _ || true; }
lire() {  # lire "question" "défaut" -> réponse
  local r
  read -r -p "$1${2:+ [$2]} : " r || true
  echo "${r:-$2}"
}

# Toutes les modifications passent par ce petit outil Python : JSON toujours valide, droits du fichier gardés.
py() {
  python3 - "$FICHIER" "$@" <<'EOF'
import json, os, sys

ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
DEFAUTS = {"port": 443, "cles_autorisees": [], "connexions_par_hote": 64, "connexions_par_ip": 200,
           "connexions_max": 5000, "duckdns": {"domaine": "", "jeton": ""}}


def normaliser(c):
    t = "".join(x for x in str(c).upper() if x not in " -_.")
    return t.translate(str.maketrans({"O": "0", "I": "1", "L": "1", "U": "V"}))


def formater(c):
    return "-".join(c[i:i + 4] for i in range(0, len(c), 4))


chemin, action, args = sys.argv[1], sys.argv[2], sys.argv[3:]
try:
    with open(chemin, encoding="utf-8") as f:
        d = json.load(f)
    if not isinstance(d, dict):
        d = {}
except (OSError, ValueError):
    d = {}
for k, v in DEFAUTS.items():
    d.setdefault(k, v)
modifie = True

if action == "voir":
    modifie = False
    duck = d.get("duckdns") or {}
    print(f"  Port                      : {d['port']}")
    print(f"  DuckDNS                   : {(duck.get('domaine') + '.duckdns.org') if duck.get('domaine') else 'aucun'}"
          + (" (jeton enregistré)" if duck.get("jeton") else ""))
    cles = d["cles_autorisees"]
    print(f"  PC Flux acceptés          : {'tous' if not cles else str(len(cles)) + ' clé(s) autorisée(s)'}")
    for c in cles:
        print(f"      • {formater(normaliser(c))}")
    print(f"  Connexions par PC Flux    : {d['connexions_par_hote']}")
    print(f"  Connexions par adresse IP : {d['connexions_par_ip']}")
    print(f"  Connexions au total       : {d['connexions_max']}")
elif action == "get":
    modifie = False
    v = d
    for k in args[0].split("."):
        v = v.get(k, "") if isinstance(v, dict) else ""
    print(v)
elif action == "port":
    d["port"] = int(args[0])
elif action == "limite":
    d[args[0]] = int(args[1])
elif action == "duckdns":
    d["duckdns"] = {"domaine": args[0].strip().removesuffix(".duckdns.org"), "jeton": args[1].strip()}
elif action == "ajouter":
    c = normaliser(args[0])
    if len(c) != 32 or any(x not in ALPHABET for x in c):
        sys.exit(2)
    if c not in [normaliser(x) for x in d["cles_autorisees"]]:
        d["cles_autorisees"].append(c)
elif action == "retirer":
    i = int(args[0]) - 1
    if not 0 <= i < len(d["cles_autorisees"]):
        sys.exit(2)
    del d["cles_autorisees"][i]
elif action == "tous":
    d["cles_autorisees"] = []

if modifie:
    try:
        avant = os.stat(chemin)
    except OSError:
        avant = None
    tmp = chemin + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=2, ensure_ascii=False)
    os.chmod(tmp, 0o640)
    if avant is not None and os.geteuid() == 0:
        os.chown(tmp, avant.st_uid, avant.st_gid)
    os.replace(tmp, chemin)
EOF
}

service_installe() { command -v systemctl >/dev/null 2>&1 && systemctl list-unit-files flux-relais.service >/dev/null 2>&1 \
  && systemctl list-unit-files flux-relais.service | grep -q flux-relais; }

redemarrer() {
  if service_installe; then
    systemctl restart flux-relais && vert "Relais redémarré." || rouge "Redémarrage impossible (sudo ?)."
  else
    jaune "Service non installé : relancez le relais vous-même (python3 flux_relais.py serveur)."
  fi
}

menu_port() {
  echo "443 passe partout (même les WiFi d'hôtel ou d'entreprise) s'il est libre sur cette machine."
  local p
  p="$(lire "Nouveau port" "$(py get port)")"
  case "$p" in ''|*[!0-9]*) rouge "Port invalide."; return ;; esac
  if [ "$p" -lt 1 ] || [ "$p" -gt 65535 ]; then rouge "Port invalide."; return; fi
  py port "$p" && vert "Port $p enregistré."
  if command -v ufw >/dev/null 2>&1 && ufw status 2>/dev/null | grep -qi "active\|actif"; then
    ufw allow "$p/tcp" comment "Relais Flux" >/dev/null 2>&1 && vert "Pare-feu : port $p ouvert."
  fi
  jaune "Pensez à changer aussi la redirection de port de la box, et site/relais.json."
  [ "$(lire "Redémarrer le relais maintenant ? (o/n)" "o")" = "o" ] && redemarrer
}

menu_duckdns() {
  echo "DuckDNS donne un nom fixe (ex. monrelais.duckdns.org) même si l'adresse de la box change."
  echo "Compte et jeton sur https://www.duckdns.org (connexion avec Google ou GitHub)."
  echo "Laissez le nom vide pour ne plus utiliser DuckDNS."
  local nom jeton
  nom="$(lire "Nom DuckDNS (sans .duckdns.org)" "$(py get duckdns.domaine)")"
  if [ -z "$nom" ]; then py duckdns "" "" && vert "DuckDNS désactivé."; return; fi
  jeton="$(lire "Jeton (token)" "")"
  [ -n "$jeton" ] || jeton="$(py get duckdns.jeton)"
  [ -n "$jeton" ] || { rouge "Il faut le jeton."; return; }
  py duckdns "$nom" "$jeton" && vert "DuckDNS : $nom.duckdns.org (mis à jour toutes les 5 minutes par le relais)."
}

menu_cles() {
  while true; do
    echo
    gras "PC Flux autorisés"
    echo "Vide = tous les PC Flux peuvent utiliser ce relais (ils ne voient rien des autres)."
    echo "Dès qu'une clé est ajoutée, seules les clés listées sont acceptées."
    python3 - "$FICHIER" <<'EOF'
import json, sys
try:
    cles = json.load(open(sys.argv[1], encoding="utf-8")).get("cles_autorisees") or []
except (OSError, ValueError):
    cles = []
print("  (aucune : tous acceptés)" if not cles else "")
for i, c in enumerate(cles, 1):
    c = str(c)
    print(f"  {i}. " + "-".join(c[j:j + 4] for j in range(0, len(c), 4)))
EOF
    echo
    echo "  a) Ajouter une clé (affichée dans Flux, page FluxLite)"
    echo "  r) Retirer une clé"
    echo "  t) Tout accepter (vider la liste)"
    echo "  q) Retour"
    case "$(lire "Choix" "q")" in
      a) local c; c="$(lire "Clé du PC Flux" "")"
         if py ajouter "$c"; then vert "Clé ajoutée."; else rouge "Clé invalide (32 caractères, comme dans Flux)."; fi ;;
      r) local n; n="$(lire "Numéro à retirer" "")"
         if py retirer "$n"; then vert "Clé retirée."; else rouge "Numéro invalide."; fi ;;
      t) py tous && vert "Tous les PC Flux sont acceptés." ;;
      *) return ;;
    esac
  done
}

menu_limites() {
  local v
  v="$(lire "Connexions simultanées vers un même PC Flux" "$(py get connexions_par_hote)")"
  [[ "$v" =~ ^[0-9]+$ ]] && py limite connexions_par_hote "$v"
  v="$(lire "Connexions simultanées depuis une même adresse IP" "$(py get connexions_par_ip)")"
  [[ "$v" =~ ^[0-9]+$ ]] && py limite connexions_par_ip "$v"
  v="$(lire "Connexions au total" "$(py get connexions_max)")"
  [[ "$v" =~ ^[0-9]+$ ]] && py limite connexions_max "$v"
  vert "Limites enregistrées."
}

menu_site() {
  local port domaine hote fichier
  port="$(py get port)"
  domaine="$(py get duckdns.domaine)"
  hote="${domaine:+$domaine.duckdns.org}"
  if [ -z "$hote" ]; then hote="$(curl -fsS -m 8 https://api.ipify.org 2>/dev/null || true)"; fi
  hote="$(lire "Adresse publique du relais (nom ou IP)" "$hote")"
  [ -n "$hote" ] || { rouge "Adresse vide."; return; }
  local json
  json="$(printf '{\n  "hote": "%s",\n  "port": %s,\n  "actif": true\n}\n' "$hote" "$port")"
  echo
  gras "Contenu de site/relais.json :"
  echo "$json"
  if [ -z "$DEPOT_SITE" ]; then
    DEPOT_SITE="$(lire "Dossier du dépôt flux-web sur ce PC (vide = juste afficher)" "")"
  fi
  if [ -n "$DEPOT_SITE" ]; then
    fichier="${DEPOT_SITE%/}/site/relais.json"
    if [ -d "$(dirname "$fichier")" ]; then
      echo "$json" > "$fichier" && vert "Écrit dans $fichier. Envoyez-le sur GitHub (GitHub Desktop : Commit puis Push)."
      [ -n "${SUDO_UID:-}" ] && chown "$SUDO_UID:${SUDO_GID:-$SUDO_UID}" "$fichier" 2>/dev/null
    else
      rouge "Dossier introuvable : $(dirname "$fichier")"
    fi
  else
    echo "Copiez ce contenu dans site/relais.json sur GitHub (crayon « Edit », puis « Commit changes »)."
  fi
}

menu_statut() {
  if command -v flux-relais >/dev/null 2>&1; then flux-relais statut; else
    python3 "$(dirname "$0")/flux_relais.py" --dossier "$(dirname "$FICHIER")" statut
  fi
}

while true; do
  clear 2>/dev/null || true
  gras "Relais Flux · configuration"
  echo "Fichier : $FICHIER"
  echo
  py voir
  echo
  echo "  1) Port"
  echo "  2) DuckDNS (nom fixe gratuit)"
  echo "  3) PC Flux autorisés (liste blanche)"
  echo "  4) Limites de connexions"
  echo "  5) Adresse à publier sur le site (site/relais.json)"
  echo "  6) Statut : PC Flux connectés"
  echo "  7) Redémarrer le relais"
  echo "  8) Journal en direct (Ctrl+C pour revenir)"
  echo "  0) Quitter"
  echo
  case "$(lire "Choix" "0")" in
    1) menu_port; pause ;;
    2) menu_duckdns; pause ;;
    3) menu_cles ;;
    4) menu_limites; pause ;;
    5) menu_site; pause ;;
    6) menu_statut; pause ;;
    7) redemarrer; pause ;;
    8) if service_installe; then journalctl -u flux-relais -f -n 30 || true; else jaune "Service non installé."; pause; fi ;;
    *) echo "Les changements sont appliqués par le relais dans les 10 secondes."; exit 0 ;;
  esac
done
