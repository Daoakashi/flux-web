# Relais Flux : l'accès hors WiFi

Le relais permet à **FluxLite** (téléphone) et à **Flux Remote** (PC) de joindre un PC Flux depuis n'importe où (4G, autre site, autre WiFi), **sans rien ouvrir sur la box de vos clients**.

```
 Téléphone FluxLite ──┐                          ┌── PC Flux du magasin A  (connexion sortante)
 Flux Remote ─────────┼──►  RELAIS FLUX  ◄───────┼── PC Flux du magasin B
                      │   (votre serveur Linux)  └── PC Flux du magasin C
```

- Chaque PC Flux se connecte **lui-même** au relais. Une box accepte toujours une connexion qui sort, même en 4G ou derrière un CGNAT. Il prouve son identité avec la clé privée de son serveur : personne ne peut se faire passer pour lui.
- Hors WiFi, le téléphone demande au relais « le PC dont la clé est… ». Le relais met les deux en relation.
- **Le chiffrement reste de bout en bout** entre le téléphone et le PC Flux, avec la vérification de la clé, comme sur le WiFi. Le relais ne fait que passer des octets chiffrés : il ne voit ni les images, ni les mots de passe, ni les alertes.
- **Un seul relais suffit pour tous vos clients.** Son adresse est publiée sur le site (`site/relais.json`) : tous les PC Flux, téléphones et Flux Remote la trouvent tout seuls.
- Logiciel libre de droits : Python et `cryptography` (licence Apache 2.0), rien d'autre. Aucune licence payante.

## Où l'installer

| Où | Coût | Ce qu'il faut |
|---|---|---|
| **Votre PC sous Linux Mint**, chez vous | 0 € | Le PC allumé 24 h/24, et **une** redirection de port sur **votre** box (une seule fois, jamais chez les clients) |
| **Un vieux PC ou un mini-PC sous Ubuntu Server** | 0 € (électricité) | Pareil, idéal pour un serveur toujours allumé |
| **Un serveur loué** (Hetzner, OVH… ou Oracle Cloud « Always Free ») | 0 à ~5 €/mois | Rien sur aucune box : il est déjà joignable |

Pour commencer, votre PC Linux Mint convient très bien. Pour vendre Flux, un serveur loué en Europe est plus fiable, car il ne s'éteint jamais et a une adresse fixe.

Côté réseau, une personne qui regarde une caméra utilise environ 1 à 2 Mbit/s, et seulement pendant qu'elle regarde. Les alertes ne pèsent presque rien. Une connexion fibre ou câble de maison suffit pour plusieurs dizaines de clients.

## Installation (Linux Mint, Ubuntu, Ubuntu Server, Debian)

1. Copiez le dossier `relais` sur la machine.
2. Ouvrez un terminal dans ce dossier, puis lancez :
   ```bash
   sudo bash installer-relais.sh
   ```
3. Répondez aux deux questions :
   - **Port** : gardez `443` si rien d'autre ne l'utilise sur cette machine. Ce port passe partout, même sur les WiFi d'hôtel ou d'entreprise.
   - **DuckDNS** (facultatif, conseillé chez vous) : voir plus bas.

Le script installe ce qu'il faut, crée le service `flux-relais` (qui démarre tout seul avec la machine), ouvre le port dans le pare-feu `ufw` s'il est actif, vérifie que le relais répond, puis vous dit quoi faire ensuite.

Pour mettre à jour le relais plus tard, remplacez `flux_relais.py` et relancez le même script : vos réglages sont gardés.

## Le rendre joignable depuis Internet

### a. Redirection de port sur VOTRE box (seulement si le relais est chez vous)

Dans l'interface de votre box (par exemple Proximus 192.168.1.1, Telenet, VOO, Orange), cherchez **Redirection de ports** ou **NAT/PAT**, puis :

- port externe **443** (ou celui choisi), protocole **TCP** ;
- vers l'**adresse locale de votre PC Linux** (le script l'affiche, par exemple `192.168.1.42`), port **443**.

C'est la seule box à toucher, une seule fois. Chez vos clients, il n'y a rien à faire.

> Si votre connexion est en 4G/5G ou chez un opérateur sans adresse publique (CGNAT), la redirection ne marchera pas. Prenez alors un serveur loué.

### b. Une adresse qui ne change pas : DuckDNS (gratuit)

L'adresse IP d'une box change de temps en temps. DuckDNS vous donne un nom fixe, et le relais le met à jour tout seul toutes les 5 minutes.

1. Sur https://www.duckdns.org, connectez-vous (avec un compte Google ou GitHub).
2. Créez un nom, par exemple `fluxrelais`, ce qui donne `fluxrelais.duckdns.org`.
3. Copiez votre **token**, affiché en haut de la page.
4. Lancez `sudo flux-relais-configurer`, choix **2) DuckDNS**, puis donnez le nom et le token.

### c. Publier l'adresse sur le site

Dans le dépôt **flux-web**, modifiez `site/relais.json`. Le configurateur le prépare pour vous (choix **5**) :

```json
{
  "hote": "fluxrelais.duckdns.org",
  "port": 443,
  "actif": true
}
```

Le site se met à jour tout seul. Ensuite :

- **Flux** se connecte au relais dans la minute (page FluxLite › Accès hors WiFi, voyant vert) ;
- **FluxLite** et **Flux Remote** l'utilisent dès qu'ils ne sont plus sur le réseau du PC Flux.

Si vous changez un jour de relais, il suffit de modifier ce fichier.

### d. Vérifier

Depuis un autre réseau, par exemple un portable en partage de connexion 4G :

```bash
python3 flux_relais.py tester fluxrelais.duckdns.org
```

## Commandes utiles

```bash
sudo flux-relais-configurer             # menus : port, DuckDNS, PC autorisés, limites, adresse du site
flux-relais statut                      # PC Flux connectés, connexions en cours
journalctl -u flux-relais -f            # journal en direct
sudo systemctl restart flux-relais      # redémarrer
sudo systemctl stop flux-relais         # arrêter
sudo flux-relais autoriser 7X51-S5WV-…  # n'accepter que certains PC Flux (liste blanche)
sudo flux-relais retirer 7X51-S5WV-…
flux-relais cles                        # voir la liste
sudo bash installer-relais.sh --desinstaller
```

**Liste blanche** : par défaut, tout PC Flux peut utiliser votre relais. Il ne peut de toute façon rien voir des autres, car chaque connexion est chiffrée avec sa propre clé. Si vous voulez le réserver à vos clients, autorisez leurs clés une par une. La clé de chaque PC est affichée dans Flux, page FluxLite. Dès que la liste contient une clé, seules les clés listées sont acceptées.

## Réglages (`/var/lib/flux-relais/relais.json`)

Le plus simple est le configurateur à menus :

```bash
sudo flux-relais-configurer
# ou, depuis ce dossier :  sudo bash configurer-relais.sh
# pour écrire aussi site/relais.json dans votre copie du site :
sudo bash configurer-relais.sh --site ~/Documents/GitHub/flux-web
```

Il modifie le fichier sans risque d'erreur de syntaxe, garde ses droits, ouvre le port dans le pare-feu et propose de redémarrer le relais quand le port change. Vous pouvez aussi modifier le fichier à la main :

| Réglage | Par défaut | Rôle |
|---|---|---|
| `port` | 443 | Port d'écoute (redémarrer le service après un changement) |
| `cles_autorisees` | `[]` | Liste blanche des PC Flux (vide = tous) |
| `connexions_par_hote` | 64 | Connexions simultanées vers un même PC Flux |
| `connexions_par_ip` | 200 | Connexions simultanées depuis une même adresse |
| `connexions_max` | 5000 | Total |
| `duckdns` | vide | `{"domaine": "fluxrelais", "jeton": "…"}` |

Les changements sont pris en compte dans les 10 secondes, sauf le port, qui demande un redémarrage.

## Sécurité et vie privée

- Le relais ne stocke rien : ni images, ni comptes, ni historique des connexions des téléphones. Il garde seulement en mémoire la liste des PC Flux connectés (fichier `statut.json`).
- Le service tourne sous un utilisateur dédié, sans droits, avec seulement le droit d'écouter sur le port 443.
- Un PC Flux ne peut s'inscrire qu'en signant un défi avec sa clé privée.
- Mettez la machine à jour régulièrement (`sudo apt update && sudo apt upgrade`).

## Sans installation (pour essayer)

```bash
sudo apt install python3-cryptography
python3 flux_relais.py serveur --port 8443
```

Puis, dans Flux : Réglages › FluxLite › Adresse du relais = `adresse-de-ce-pc:8443`.
