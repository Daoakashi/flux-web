# Site de Flux et relais Flux

Flux est réparti en quatre dépôts GitHub :

| Dépôt | Contenu | Publication |
|---|---|---|
| [**Daoakashi/Flux**](https://github.com/Daoakashi/Flux) | Le programme PC relié aux caméras (Windows et Linux) | *Actions › Publier une version de Flux* → `Flux-x.y.z-windows.zip` et `-linux.zip` |
| [**Daoakashi/FluxLite**](https://github.com/Daoakashi/FluxLite) | L'application Android | *Actions › Publier FluxLite* → APK signé, tag `v1.2.0`… |
| [**Daoakashi/FluxRemote**](https://github.com/Daoakashi/FluxRemote) | La télécommande pour PC (Windows et Linux) | *Actions › Publier Flux Remote* → archives Windows, Linux et sources, tag `v1.1.0`… |
| **Daoakashi/flux-web** (ce dépôt) | Le site et le relais Flux | automatique (GitHub Pages) |

Ce dépôt contient :

| Dossier | Contenu |
|---|---|
| `site/` | Le site internet : accueil, fonctionnalités, FluxLite, Flux Remote, télécharger, guide, nouveautés, à propos, confidentialité |
| `site/relais.json` | L'adresse du relais Flux, lue par Flux, FluxLite et Flux Remote |
| `relais/` | Le relais Flux pour l'accès hors WiFi, à installer sur un serveur Linux (voir `relais/LISEZMOI.md`) |
| `outils/generer_site.py` | Le générateur des pages HTML du site |
| `.github/workflows/site.yml` | Le robot **Mettre le site en ligne** |

Le site est hébergé gratuitement par **GitHub Pages** à l'adresse **https://daoakashi.github.io/flux-web**. FluxLite et Flux Remote y vérifient leurs mises à jour (`fluxlite/version.json` et `remote/version.json`). Le robot du site recopie ces fichiers depuis les dernières versions publiées dans leurs dépôts.

---

## 1. Mettre le site en ligne (une seule fois)

1. Le dépôt **public** `Daoakashi/flux-web` contient ce dossier.
   > Pour envoyer des modifications, utilisez GitHub Desktop ou le crayon *Edit* du site GitHub. L'envoi de fichiers par *Upload files* ignore le dossier `.github`, donc le robot ne serait pas mis à jour.
2. Dans le dépôt : **Settings › Pages › Build and deployment › Source** et choisissez **GitHub Actions**.
3. Onglet **Actions** › **Mettre le site en ligne** › **Run workflow**. Au bout de 1 à 2 minutes, le site est en ligne.

Ensuite, le site se remet en ligne tout seul :
- à chaque modification du dossier `site/` ;
- toutes les heures, pour prendre les nouvelles versions de FluxLite et de Flux Remote.

## 2. Publier une version

Tout se fait dans le dépôt du programme concerné. Les détails sont dans son README.

- **Flux** : mettez à jour `version.json` et le haut de `CHANGELOG.txt`, puis *Actions › Publier une version de Flux*. La page Télécharger affiche tout de suite les boutons Windows et Linux, et la page Nouveautés affiche les notes.
- **FluxLite** : une seule fois, créez le secret **`FLUXLITE_SIGNATURE`** dans le dépôt FluxLite. Ensuite, augmentez `versionCode` et `versionName`, puis *Actions › Publier FluxLite*.
- **Flux Remote** : augmentez `VERSION` dans `fluxremote/version.py`, puis *Actions › Publier Flux Remote*.

**Mise à jour immédiate du site (facultatif)** : sans rien faire, le site prend les nouvelles versions de FluxLite et de Flux Remote dans l'heure. Pour qu'il le fasse dès la publication :
1. créez un jeton GitHub sur github.com › *Settings › Developer settings › Fine-grained tokens* :
   - dépôt `flux-web` seulement ;
   - permission *Actions : Read and write* ;
2. ajoutez ce jeton comme secret **`SITE_TOKEN`** dans les dépôts FluxLite et FluxRemote.

## 3. Relais Flux : l'accès hors WiFi

Le relais permet aux téléphones et à Flux Remote de joindre les PC Flux depuis n'importe où, sans rien ouvrir chez vos clients. Un seul relais suffit pour tous.

1. Installez-le sur un PC Linux allumé en permanence (Linux Mint, Ubuntu Server) ou sur un serveur loué : `sudo bash relais/installer-relais.sh`. Guide complet : `relais/LISEZMOI.md`.
2. Réglez-le avec `sudo flux-relais-configurer` (port, DuckDNS, PC autorisés).
3. Publiez son adresse dans **`site/relais.json`**. Le configurateur la prépare (choix 5) :
   ```json
   { "hote": "fluxrelais.duckdns.org", "port": 443, "actif": true }
   ```

Flux (0.9.6 et plus), FluxLite (1.2.0 et plus) et Flux Remote (1.1.0 et plus) lisent ce fichier tout seuls. Tant que `hote` est vide, l'accès hors WiFi reste en attente : Flux l'indique dans sa page FluxLite. Un client peut aussi utiliser son propre relais : il saisit son adresse dans Flux (Réglages › FluxLite › Adresse du relais), et ses téléphones la reçoivent automatiquement.

## 4. Modifier le site

Les pages sont de simples fichiers HTML dans `site/`. Pour changer un texte, ouvrez le fichier sur GitHub, cliquez sur le crayon, modifiez, puis *Commit changes*. Le site se met à jour tout seul.

- Les pages sont produites par `outils/generer_site.py` (`pip install segno`, puis `python3 outils/generer_site.py site`). Modifiez de préférence ce script, puis relancez-le : sinon, une prochaine génération écraserait vos changements faits à la main dans les pages.
- Couleurs et mise en page : `site/assets/style.css`.
- Noms des dépôts GitHub utilisés par les pages Télécharger et Nouveautés : `site/assets/site.js`, au début du fichier.
- Les tarifs pourront être ajoutés avec la version 1.0 : une page `tarifs.html` sur le modèle d'`a-propos.html`, et un lien dans le menu de chaque page.

## 5. Nom de domaine personnel (plus tard, facultatif)

Vous pouvez acheter un domaine (par exemple `flux-securite.be`) et le relier dans **Settings › Pages › Custom domain**. GitHub redirige alors automatiquement `daoakashi.github.io/flux-web` vers le nouveau domaine, donc les applications déjà installées continuent de trouver leurs mises à jour. Pour les versions suivantes, mettez la nouvelle adresse dans :
- `SITE_URL` et `UPDATE_URL` (dépôt FluxLite, `app/build.gradle.kts`) ;
- `SITE` (dépôt FluxRemote, `fluxremote/version.py`) ;
- `SITE_RELAIS` (dépôt Flux, `flux/mobile_serveur.py`).

## Limites de l'hébergement gratuit

GitHub Pages est gratuit pour les dépôts publics : 1 Go pour le site et 100 Go de trafic par mois, largement suffisant. Les APK et les archives sont dans les *Releases* de chaque dépôt, qui acceptent des fichiers jusqu'à 2 Go. Le code des dépôts est public. La clé de signature de FluxLite, elle, reste protégée par son chiffrement et par le secret.
