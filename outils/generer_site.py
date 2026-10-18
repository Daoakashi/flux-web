"""Génère les pages du site Flux (HTML statique) dans site/. En-tête et pied de page communs."""
import os
import sys

import segno

SORTIE = sys.argv[1]
URL_SITE = "https://daoakashi.github.io/flux-web"
BASE = "/flux-web/"  # chemin du site sur GitHub Pages (dépôt flux-web) : sert aux adresses absolues de la page 404
DEPOT_FLUX = "https://github.com/Daoakashi/Flux"
DEPOT_SITE = "Daoakashi/flux-web"

# --------------------------------------------------------------------------------------------
# Logo et icônes (au trait, grille de 24, comme dans l'application)
# --------------------------------------------------------------------------------------------
LOGO = """<svg viewBox="0 0 24 24" aria-hidden="true"><defs><linearGradient id="lg" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#2F7BFF"/><stop offset="1" stop-color="#1D4ED8"/></linearGradient></defs>
<rect width="24" height="24" rx="7" fill="url(#lg)"/>
<g fill="none" stroke-width="1.9" stroke-linecap="round"><path d="M5 9c2.3-2 4.7-2 7 0s4.7 2 7 0" stroke="#fff"/>
<path d="M5 13c2.3-2 4.7-2 7 0s4.7 2 7 0" stroke="#B9D3FF"/><path d="M5 17c2.3-2 4.7-2 7 0s4.7 2 7 0" stroke="#22D3EE"/></g></svg>"""

def ico(chemin, taille=None):
    t = f' width="{taille}" height="{taille}"' if taille else ""
    return (f'<svg viewBox="0 0 24 24"{t} fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
            f'stroke-linejoin="round" aria-hidden="true">{chemin}</svg>')

I = {
    "telecharger": '<path d="M12 3.5V15M7.5 10.5 12 15l4.5-4.5M4.5 19.5h15"/>',
    "telephone": '<rect x="6.5" y="2.5" width="11" height="19" rx="2.6"/><path d="M10.5 18.3h3"/>',
    # Pictogrammes des systèmes : dessins originaux (fenêtre d'application, terminal, téléphone), pas de logos de marque
    "windows": '<rect x="2.5" y="4" width="19" height="16" rx="2.5"/><path d="M2.5 8.5h19"/><path d="M5.3 6.25h.01M7.5 6.25h.01M9.7 6.25h.01" stroke-width="2.3"/><path d="M6 12.5h7M6 15.8h11"/>',
    "linux": '<rect x="2.5" y="4" width="19" height="16" rx="2.5"/><path d="M6.5 9.5l3.2 2.5-3.2 2.5M12.5 15h5"/>',
    "android": '<rect x="6.5" y="2.5" width="11" height="19" rx="2.6"/><path d="M10.5 18.6h3"/><path d="M9.4 10c1.6-1.5 3.6-1.5 5.2 0M10.6 12.3c.9-.8 1.9-.8 2.8 0"/>',
    "cameras": '<rect x="3" y="6.5" width="13" height="11" rx="2.5"/><path d="M16 10.5l5-3v9l-5-3"/>',
    "journal": '<rect x="4.5" y="3.5" width="15" height="17" rx="2.5"/><path d="M8 8.5h8M8 12h8M8 15.5h8"/>',
    "compte": '<circle cx="12" cy="7" r="3.5"/><path d="M4.5 20.5c0-5 3.5-7.3 7.5-7.3s7.5 2.3 7.5 7.3"/>',
    "cloche": '<path d="M5 17c1.4-1.4 1.6-3 1.6-5.8C6.6 7.4 8.8 4.6 12 4.6s5.4 2.8 5.4 6.6c0 2.8.2 4.4 1.6 5.8zM12 2.6v2M9 20c1-1 2-1 3 0s2 1 3 0"/>',
    "grille": '<rect x="3.5" y="3.5" width="7.5" height="7.5" rx="1.8"/><rect x="13" y="3.5" width="7.5" height="7.5" rx="1.8"/><rect x="3.5" y="13" width="7.5" height="7.5" rx="1.8"/><rect x="13" y="13" width="7.5" height="7.5" rx="1.8"/>',
    "pilotage": '<rect x="3" y="4.5" width="18" height="6.5" rx="3.25"/><circle cx="16.8" cy="7.75" r="1.6" fill="currentColor"/><rect x="3" y="13" width="18" height="6.5" rx="3.25"/><circle cx="7.2" cy="16.25" r="1.8"/>',
    "github": '<path d="M9 19c-4 1.3-4-2-6-2.5M15 21v-3.5c0-1 .1-1.4-.5-2 2.8-.3 5.5-1.4 5.5-6a4.6 4.6 0 0 0-1.3-3.2 4.2 4.2 0 0 0-.1-3.2s-1.1-.3-3.5 1.3a12 12 0 0 0-6.2 0C6.5 2.8 5.4 3.1 5.4 3.1a4.2 4.2 0 0 0-.1 3.2A4.6 4.6 0 0 0 4 9.5c0 4.6 2.7 5.7 5.5 6-.6.6-.6 1.2-.5 2V21"/>',
    "menu": '<path d="M4 7h16M4 12h16M4 17h16"/>',
    "ecran": '<rect x="3" y="4" width="18" height="12.5" rx="2"/><path d="M8.5 20h7M12 16.5V20"/>',
}

# --------------------------------------------------------------------------------------------
# Scènes de caméra (silhouettes, jamais de vraies personnes : rien à flouter, rien à déclarer)
# --------------------------------------------------------------------------------------------
def silhouette(x, y, s, teinte="#2B3E5E"):
    """Personne debout, pieds en (x, y), hauteur ~ 150*s (dessin à l'échelle 1, mis à l'échelle par transform)."""
    return (f'<g transform="translate({x} {round(y - 36 * s, 1)}) scale({s})" fill="{teinte}">'
            '<circle cx="0" cy="-134" r="13"/>'
            '<path d="M-21 -116h42c7 0 11 4 12 11l5 50c0 4-2 6-6 6h-6l-4-34-1 36-1 77c0 4-3 6-6 6h-5c-3 0-5-2-6-6l-4-58-4 58'
            'c-1 4-3 6-6 6h-5c-3 0-6-2-6-6l-1-77-1-36-4 34h-6c-4 0-6-2-6-6l5-50c1-7 5-11 12-11z"/></g>')

def crochets(x1, y1, x2, y2, couleur, l=12, e=2.4):
    d = (f"M{x1} {y1 + l}V{y1}H{x1 + l}M{x2 - l} {y1}H{x2}V{y1 + l}M{x2} {y2 - l}V{y2}H{x2 - l}"
         f"M{x1 + l} {y2}H{x1}V{y2 - l}")
    return f'<path d="{d}" fill="none" stroke="{couleur}" stroke-width="{e}" stroke-linecap="round"/>'

def etiquette(x, y, texte, couleur, sombre="#05222A", taille=11):
    larg = round(len(texte) * taille * 0.56 + 14)
    return (f'<g><rect x="{x}" y="{y - taille - 9}" width="{larg}" height="{taille + 9}" rx="{(taille + 9) / 2}" fill="{couleur}"/>'
            f'<text x="{x + 7}" y="{y - 6}" font-size="{taille}" font-weight="600" fill="{sombre}" '
            f'font-family="IBM Plex Sans, Segoe UI, sans-serif">{texte}</text></g>')

def scene(id_, personnes, voiture=True, zone=True, anim=False, nuit=False, cadrage=0):
    """personnes : [(x, y_pieds, échelle, score)]. Vue 640×400."""
    ciel = ("#0B1730", "#16294A") if nuit else ("#12223D", "#1F3558")
    s = [f'<svg viewBox="0 0 640 400" role="img" aria-label="Vue d’une caméra avec les personnes détectées par Flux">',
         f'<defs><linearGradient id="{id_}c" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{ciel[0]}"/>'
         f'<stop offset="1" stop-color="{ciel[1]}"/></linearGradient>'
         f'<linearGradient id="{id_}s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1A2C47"/>'
         f'<stop offset="1" stop-color="#0E1A2E"/></linearGradient>'
         f'<linearGradient id="{id_}v" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F5C46A" stop-opacity=".55"/>'
         f'<stop offset="1" stop-color="#F5A524" stop-opacity=".12"/></linearGradient></defs>',
         f'<rect width="640" height="400" fill="url(#{id_}c)"/>']
    dx = -cadrage
    # bâtiment : façade, vitrine éclairée, porte
    s.append(f'<g transform="translate({dx} 0)"><rect x="40" y="40" width="470" height="240" fill="#172843"/>'
             f'<rect x="40" y="40" width="470" height="14" fill="#1E3456"/>')
    for i in range(5):
        s.append(f'<rect x="{70 + i * 88}" y="74" width="54" height="40" rx="3" fill="#0E1A2E"/>')
    s.append('<rect x="70" y="140" width="210" height="140" rx="4" fill="url(#%sv)"/>' % id_)
    s.append('<rect x="70" y="140" width="210" height="140" rx="4" fill="none" stroke="#2C4468" stroke-width="3"/>')
    s.append('<rect x="320" y="150" width="96" height="130" rx="3" fill="#0C1626"/>'
             '<rect x="324" y="154" width="42" height="122" fill="#132540"/><rect x="370" y="154" width="42" height="122" fill="#132540"/></g>')
    # sol et perspective
    s.append(f'<rect y="280" width="640" height="120" fill="url(#{id_}s)"/>')
    for i in range(7):
        s.append(f'<path d="M{-60 + i * 130} 400L{150 + i * 60} 280" stroke="#22385A" stroke-width="1"/>')
    s.append('<path d="M0 312H640M0 352H640" stroke="#1F3352" stroke-width="1"/>')
    if zone:
        s.append(f'<rect x="{306 + dx}" y="140" width="128" height="200" fill="#F5A524" fill-opacity=".06" stroke="#F5A524" '
                 f'stroke-width="2" stroke-dasharray="8 6" rx="4"/>')
        s.append(etiquette(312 + dx, 334, "Entrée", "#F5A524", "#3A2500", 11))
    if voiture:
        vx = 470 + dx
        s.append(f'<g><path d="M{vx} 330c0-14 8-22 20-24l26-26c6-6 12-8 22-8h56c10 0 16 4 22 10l20 24c14 2 22 10 22 24v14c0 6-4 10-10 10H{vx + 10}c-6 0-10-4-10-10z" fill="#24395C"/>'
                 f'<path d="M{vx + 50} 306l20-20c4-4 8-5 14-5h44c6 0 10 2 14 7l15 18z" fill="#0E1A2E"/>'
                 f'<circle cx="{vx + 46}" cy="352" r="15" fill="#0A1220"/><circle cx="{vx + 146}" cy="352" r="15" fill="#0A1220"/>'
                 f'<rect x="{vx + 84}" y="326" width="40" height="12" rx="2" fill="#E7EEF8"/></g>')
        s.append(crochets(vx - 6, 262, vx + 196, 372, "#F472B6", 14, 2.2))
        s.append(etiquette(vx - 6, 256, "Véhicule 91%", "#F472B6", "#3D0A24", 11))
        s.append(crochets(vx + 80, 322, vx + 128, 342, "#FBBF24", 6, 1.8))
    for i, (x, y, k, score) in enumerate(personnes):
        s.append(silhouette(x + dx, y, k))
        h = 183 * k  # de la tête aux pieds
        x1, y1, x2, y2 = round(x + dx - 44 * k), round(y - h - 8 * k), round(x + dx + 44 * k), round(y + 6 * k)
        bloc = crochets(x1, y1, x2, y2, "#22D3EE", max(8, round(14 * k)), 2.4) + etiquette(x1, y1 - 3, f"Personne {score}%", "#22D3EE")
        if anim:
            s.append(f'<g class="cible" style="--n:{i}">{bloc}</g>')
        else:
            s.append(bloc)
    s.append("</svg>")
    return "".join(s)

SCENE_HEROS = scene("h", [(150, 330, 1.0, 92), (255, 318, 0.86, 88), (372, 300, 0.72, 84)], anim=True)

def mini(id_, personnes, voiture=False, zone=False, nuit=False, cadrage=0):
    return scene(id_, personnes, voiture, zone, False, nuit, cadrage)

# --------------------------------------------------------------------------------------------
# Téléphone FluxLite (maquette en HTML)
# --------------------------------------------------------------------------------------------
def telephone():
    tuiles = [
        ("Entrée", True, "2", mini("t1", [(200, 330, 1.2, 94), (330, 320, 1.0, 90)], zone=True)),
        ("Parking", False, "", mini("t2", [], voiture=True, zone=False, cadrage=200)),
        ("Caisse 3", False, "", mini("t3", [], voiture=False, zone=False, nuit=True)),
        ("Réserve", True, "1", mini("t4", [(380, 330, 1.25, 89)], zone=False, nuit=True, cadrage=60)),
    ]
    h = ['<div class="tel" role="img" aria-label="Application FluxLite : quatre caméras en direct, dont deux détectent quelqu’un">',
         '<div class="ecran"><div class="barre-sys"><span>9:41</span><span>5G ▮▮▮</span></div>',
         f'<div class="tete"><span style="width:26px;height:26px;flex:none">{LOGO}</span><div style="flex:1"><b>Caméras</b>'
         '<small>Magasin Centre · 4 en direct</small></div>'
         f'<span class="rond">{ico(I["grille"])}</span><span class="rond">{ico(I["cloche"])}</span></div>',
         '<div class="ruban"><span style="--c:#22D3EE"><i></i>Entrée 2</span><span><i></i>Parking</span>'
         '<span><i></i>Caisse 3</span><span style="--c:#22D3EE"><i></i>Réserve 1</span></div><div class="grille">']
    for nom, alerte, n, svg in tuiles:
        etat = f'<span style="color:#22D3EE">{n}</span>' if alerte else '<span style="color:#2BD07A">●</span>'
        h.append(f'<div class="tuile{" alerte" if alerte else ""}">{svg}<div><span>{nom}</span>{etat}</div></div>')
    h.append('</div><div class="dock">'
             f'<span class="actif">{ico(I["cameras"])}Caméras</span><span>{ico(I["journal"])}</span><span>{ico(I["compte"])}</span>'
             '</div></div></div>')
    return "".join(h)

# --------------------------------------------------------------------------------------------
# Gabarit commun
# --------------------------------------------------------------------------------------------
NAV = [("index.html", "Accueil"), ("fonctionnalites.html", "Fonctionnalités"), ("fluxlite.html", "FluxLite"),
       ("remote.html", "Flux Remote"), ("guide.html", "Guide"), ("nouveautes.html", "Nouveautés"), ("a-propos.html", "À propos")]

def page(fichier, titre, description, corps, script=True):
    liens = "".join(f'<a href="{f}"{" aria-current=\"page\"" if f == fichier else ""}>{t}</a>' for f, t in NAV)
    titre_complet = "Flux · surveillance vidéo intelligente" if fichier == "index.html" else f"{titre} · Flux"
    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titre_complet}</title>
<meta name="description" content="{description}">
<meta name="theme-color" content="#0A1220">
<meta property="og:title" content="{titre_complet}">
<meta property="og:description" content="{description}">
<meta property="og:type" content="website">
<meta property="og:url" content="{URL_SITE}/{'' if fichier == 'index.html' else fichier}">
<link rel="icon" href="assets/logo.svg" type="image/svg+xml">
<link rel="preload" href="assets/polices/chakra-petch-latin-600-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="assets/style.css">
</head>
<body>
<a class="sr" href="#contenu">Aller au contenu</a>
<header class="entete"><div class="conteneur">
<a class="marque" href="index.html">{LOGO}Flux</a>
<button class="burger" aria-expanded="false" aria-controls="nav" aria-label="Menu">{ico(I["menu"], 22)}</button>
<nav class="nav" id="nav" aria-label="Navigation principale">{liens}
<a class="btn btn-plein" href="telecharger.html"{' aria-current="page"' if fichier == 'telecharger.html' else ''}>{ico(I["telecharger"])}Télécharger</a></nav>
</div></header>
<main id="contenu">
{corps}
</main>
<footer class="pied-page"><div class="conteneur">
<div><a class="marque" href="index.html">{LOGO}Flux</a>
<p style="margin-top:14px;max-width:24em">Surveillance vidéo intelligente qui tourne sur votre propre ordinateur, avec FluxLite pour les alertes sur téléphone.</p></div>
<div><h3>Produit</h3><ul><li><a href="fonctionnalites.html">Fonctionnalités</a></li><li><a href="fluxlite.html">Application FluxLite</a></li>
<li><a href="remote.html">Flux Remote pour PC</a></li><li><a href="telecharger.html">Télécharger</a></li>
<li><a href="nouveautes.html">Nouveautés</a></li></ul></div>
<div><h3>Aide</h3><ul><li><a href="guide.html">Guide d’installation</a></li><li><a href="guide.html#faq">Questions fréquentes</a></li>
<li><a href="mailto:dms.security.list@gmail.com?subject=Flux%20%C2%B7%20Feedback">Feedback par mail</a></li>
<li><a href="{DEPOT_FLUX}/issues">Signaler un problème</a></li></ul></div>
<div><h3>Projet</h3><ul><li><a href="a-propos.html">À propos</a></li><li><a href="confidentialite.html">Confidentialité</a></li>
<li><a href="mentions-legales.html">Mentions légales</a></li>
<li><a href="{DEPOT_FLUX}">Flux sur GitHub</a></li><li><a href="https://github.com/Daoakashi/FluxLite">FluxLite sur GitHub</a></li>
<li><a href="https://github.com/Daoakashi/FluxRemote">Flux Remote sur GitHub</a></li></ul></div>
<div class="bas"><span>© <span data-annee>2026</span> DMS Security · Flux est un logiciel libre (GNU AGPL-3.0), développé avec l’aide d’outils d’intelligence artificielle. Version de développement : les offres arriveront avec la version 1.0.</span>
<span>Ce site n’utilise ni cookie ni traceur.</span></div>
</div></footer>
{'<script src="assets/site.js" defer></script>' if script else ''}
</body>
</html>
"""

# --------------------------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------------------------
ACCUEIL = f"""
<section class="heros"><div class="conteneur">
<div>
<h1>Vos caméras repèrent enfin ce qui compte.</h1>
<p class="lede">Flux analyse vos caméras de surveillance en direct, repère les personnes et les véhicules, et vous alerte
sur votre téléphone. Tout se passe sur votre ordinateur : aucune image n’est envoyée dans un cloud.</p>
<div class="actions"><a class="btn btn-plein" href="telecharger.html">{ico(I["telecharger"])}Télécharger Flux</a>
<a class="btn btn-ligne" href="fluxlite.html">{ico(I["telephone"])}Découvrir FluxLite</a></div>
<div class="plateformes"><span>{ico(I["windows"])}Windows</span><span>{ico(I["linux"])}Linux</span><span>{ico(I["android"])}Android</span></div>
</div>
<div class="vue">{SCENE_HEROS}
<div class="balayage" aria-hidden="true"></div>
<div class="osd haut" aria-hidden="true"><span><i></i><b class="compteur"></b></span><span>1920×1080</span></div>
<div class="osd droite" aria-hidden="true"><span>YOLO26 · 25 images/s</span></div>
</div>
</div></section>

<section class="section"><div class="conteneur">
<div class="intro"><h2>Ce que Flux reconnaît</h2>
<p>Chaque couleur de cadre a un sens, dans le logiciel comme ici. Vous savez d’un coup d’œil ce qui se passe à l’image.</p></div>
<div class="legende">
<article class="c-personne"><h3>Personnes</h3><p>Détectées et suivies d’une image à l’autre, même de loin ou dans la pénombre grâce à l’amélioration basse lumière.</p></article>
<article class="c-visage"><h3>Visages et expressions</h3><p>Les visages sont reconnus parmi les personnes que vous avez enregistrées. Les inconnus reçoivent un nom provisoire que vous pouvez changer.</p></article>
<article class="c-vehicule"><h3>Véhicules</h3><p>Voitures, camionnettes, deux-roues : repérés à l’entrée du parking ou devant le quai de livraison.</p></article>
<article class="c-zone"><h3>Zones et plaques</h3><p>Dessinez une porte, une allée, une caisse. Flux note qui entre et qui sort de chaque zone et lit les plaques d’immatriculation.</p></article>
</div>
<p style="margin-top:36px"><a href="fonctionnalites.html">Toutes les fonctionnalités</a></p>
</div></section>

<section class="section"><div class="conteneur">
<div class="intro"><h2>Trois étapes, et Flux veille</h2></div>
<ol class="etapes">
<li><h3>Installez Flux sur un PC</h3><p>Un double-clic sur l’installateur. Une carte NVIDIA accélère tout, mais un mini-PC sans carte graphique suffit.</p></li>
<li><h3>Ajoutez vos caméras</h3><p>Caméras IP, ONVIF, RTSP ou simple webcam. Flux trouve les caméras ONVIF du réseau tout seul.</p></li>
<li><h3>Recevez les alertes</h3><p>Sur FluxLite, par mail, WhatsApp, Telegram ou SMS, avec la photo et une courte vidéo du passage.</p></li>
</ol>
</div></section>

<section class="section"><div class="conteneur deux">
<div>{telephone()}</div>
<div>
<h2>FluxLite, vos caméras dans la poche</h2>
<p class="lede">L’application Android compagnon de Flux. Chaque client voit seulement les caméras qui le concernent.</p>
<ul class="liste-coche">
<li><strong>Vidéo en direct</strong> de chaque caméra, en grand et en paysage.</li>
<li><strong>Alertes avec photo</strong>, une cloche pour couper le son ou mettre en pause quelques heures.</li>
<li><strong>Contrôle à distance</strong> : coupez la détection ou les mails du PC depuis votre téléphone.</li>
<li><strong>Connexion chiffrée</strong>, liée à la clé unique de votre PC Flux.</li>
<li><strong>Partout</strong> : sur le WiFi du site comme en 4G, sans rien ouvrir dans la box.</li>
</ul>
<div class="actions"><a class="btn btn-ligne" href="fluxlite.html">En savoir plus sur FluxLite</a></div>
</div>
</div></section>

<section class="section"><div class="conteneur deux inverse">
<div><img class="capture" src="assets/images/remote-cameras.jpg" width="1400" height="880" loading="lazy"
alt="Flux Remote : quatre caméras en direct, l’une détecte deux personnes, une autre a sa détection coupée"></div>
<div>
<h2>Flux Remote, la télécommande sur ordinateur</h2>
<p class="lede">Depuis le bureau, l’accueil ou chez vous : le mur de caméras, les alertes près de l’horloge et toutes les commandes de Flux, sur Windows et Linux.</p>
<ul class="liste-coche">
<li><strong>Mur de caméras</strong> et vidéo directe dans des fenêtres séparées, en plein écran ou toujours au premier plan.</li>
<li><strong>Toutes les commandes</strong> : détection, caméras, niveau de scan, mails, WhatsApp, délais.</li>
<li><strong>Même compte et même clé</strong> que FluxLite.</li>
</ul>
<div class="actions"><a class="btn btn-ligne" href="remote.html">Découvrir Flux Remote</a></div>
</div>
</div></section>

<section class="section"><div class="conteneur">
<div class="local">
<div><h2>Vos images restent chez vous</h2>
<p class="discret">Flux fonctionne sur votre ordinateur, pas sur un serveur distant. Les vidéos, la base des visages et le journal
ne quittent jamais le PC, sauf les alertes que vous choisissez d’envoyer. Pas d’abonnement cloud, pas de données revendues.</p>
<p><a href="confidentialite.html">Données personnelles et RGPD</a></p></div>
<svg class="schema-local" viewBox="0 0 420 200" role="img" aria-label="Les caméras sont reliées au PC Flux ; seules les alertes chiffrées vont vers les téléphones">
<g fill="none" stroke-width="2" stroke-linecap="round">
<path d="M70 50H160M70 100H160M70 150H160" stroke="#2C4468"/>
<path d="M262 100H350" stroke="#22D3EE" stroke-dasharray="6 6"/></g>
<g fill="#1A2B47" stroke="#2C4468" stroke-width="1.5">
<rect x="20" y="34" width="50" height="32" rx="7"/><rect x="20" y="84" width="50" height="32" rx="7"/><rect x="20" y="134" width="50" height="32" rx="7"/>
<rect x="160" y="52" width="102" height="96" rx="14" fill="#142B52" stroke="#2F7BFF"/>
<rect x="350" y="70" width="44" height="76" rx="10"/></g>
<g font-family="IBM Plex Sans, Segoe UI, sans-serif" font-size="12" fill="#A3B4CC" text-anchor="middle">
<text x="45" y="190">Caméras</text><text x="211" y="96" fill="#E7EEF8" font-size="15" font-weight="600">PC Flux</text>
<text x="211" y="116">analyse sur place</text><text x="372" y="168">FluxLite</text>
<text x="306" y="90" fill="#22D3EE">alertes</text><text x="306" y="122" fill="#22D3EE">chiffrées</text></g>
</svg>
</div>
</div></section>

<section class="section appel"><div class="conteneur">
<h2>Essayez Flux sur vos propres caméras.</h2>
<a class="btn btn-plein" href="telecharger.html">{ico(I["telecharger"])}Télécharger gratuitement</a>
</div></section>
"""

FONCTIONNALITES = f"""
<section class="page-tete"><div class="conteneur">
<h1>Fonctionnalités</h1>
<p class="lede">Tout ce que fait Flux aujourd’hui. Le logiciel est en version de développement : de nouvelles fonctions arrivent à chaque mise à jour.</p>
</div></section>

<section class="section" style="padding-top:24px"><div class="conteneur">
<div class="intro"><h2>Détection</h2></div>
<div class="legende">
<article class="c-personne"><h3>Personnes et suivi</h3><p>Modèles YOLO26 et RT-DETR, au choix entre quatre niveaux : Rapide, Équilibré, Précis et Maximum. Chaque personne est suivie et comptée.</p></article>
<article class="c-visage"><h3>Reconnaissance des visages</h3><p>Détecteur YuNet et comparaison SFace. Liste noire avec alerte prioritaire, création automatique des inconnus.</p></article>
<article class="c-visage"><h3>Expressions</h3><p>L’expression de chaque visage, lissée d’une image à l’autre pour rester stable.</p></article>
<article class="c-vehicule"><h3>Véhicules</h3><p>Voitures, camions, bus, motos et vélos, avec leur propre couleur de cadre.</p></article>
<article class="c-zone"><h3>Lecture des plaques</h3><p>Les plaques sont lues et comparées à votre liste noire, avec ou sans tirets.</p></article>
<article class="c-zone"><h3>Zones précises</h3><p>Autant de rectangles nommés que vous voulez par caméra. Les entrées, sorties et stationnements prolongés sont notés au journal.</p></article>
<article class="c-accent"><h3>Basse lumière</h3><p>Éclaircissement automatique quand l’image est sombre, avec double analyse pour ne rien perdre.</p></article>
<article class="c-accent"><h3>Interrupteur de détection</h3><p>Coupez l’analyse de toutes les caméras ou d’une seule : l’image reste visible, sans alerte. Aussi depuis FluxLite.</p></article>
</div>
</div></section>

<section class="section"><div class="conteneur">
<div class="intro"><h2>Alertes et preuves</h2></div>
<div class="legende">
<article class="c-succes"><h3>Partout où vous êtes</h3><p>FluxLite, mail, WhatsApp, Telegram, SMS, appel téléphonique, ntfy, Discord et webhook. Un délai anti-spam par caméra.</p></article>
<article class="c-succes"><h3>Vidéos des passages</h3><p>Flux garde les dernières secondes en mémoire : chaque alerte produit une courte vidéo MP4 qui montre aussi ce qui s’est passé juste avant.</p></article>
<article class="c-succes"><h3>Journal et catégories</h3><p>Toutes les actions classées, filtrables et exportables en CSV. Créez vos propres catégories et choisissez lesquelles déclenchent une notification.</p></article>
</div>
</div></section>

<section class="section"><div class="conteneur">
<div class="intro"><h2>Caméras et affichage</h2></div>
<div class="legende">
<article class="c-accent"><h3>Toutes les sources</h3><p>Caméras ONVIF trouvées automatiquement, RTSP, RTMP, webcams, fichiers vidéo et liens en ligne.</p></article>
<article class="c-accent"><h3>Murs vidéo</h3><p>Groupes de caméras côte à côte, plein écran sur un moniteur dédié, et vignettes de zones agrandies.</p></article>
<article class="c-accent"><h3>Lecteur vidéo</h3><p>Analysez après coup un enregistrement ou une vidéo en ligne avec la même détection.</p></article>
</div>
</div></section>

<section class="section"><div class="conteneur">
<div class="intro"><h2>Installation et matériel</h2></div>
<div class="config">
<div><h3>Avec une carte NVIDIA</h3><p>Tous les niveaux de scan, y compris Précis et Maximum, et de nombreuses caméras en même temps.</p></div>
<div><h3>Sans carte graphique</h3><p>Mini-PC Intel ou AMD : moteur OpenVINO choisi automatiquement, analyse en veille quand rien ne bouge.</p></div>
<div><h3>Mises à jour</h3><p>Flux vérifie les nouvelles versions au démarrage et les installe en gardant vos réglages, votre base et vos modèles.</p></div>
</div>
<div class="actions"><a class="btn btn-plein" href="telecharger.html">{ico(I["telecharger"])}Télécharger Flux</a></div>
</div></section>
"""

FLUXLITE = f"""
<section class="page-tete"><div class="conteneur deux">
<div>
<h1>FluxLite</h1>
<p class="lede">L’application Android qui relie votre téléphone au PC Flux : les caméras en direct, les alertes en temps réel et le contrôle à distance.</p>
<div class="actions"><a class="btn btn-plein" href="telecharger.html#fluxlite">{ico(I["telecharger"])}Télécharger l’APK</a>
<a class="btn btn-ligne" href="guide.html#fluxlite">Comment l’installer</a></div>
<p class="petit" style="margin-top:18px">Android 8 ou plus récent, optimisée pour Android 15 et 16.</p>
</div>
<div>{telephone()}</div>
</div></section>

<section class="section"><div class="conteneur">
<div class="legende">
<article class="c-personne"><h3>Les caméras en direct</h3><p>Trois affichages : fil, grille ou mosaïque. Touchez une caméra pour la voir en plein écran, zoomer à deux doigts et tourner en paysage.</p></article>
<article class="c-zone"><h3>La cloche</h3><p>Alertes sonores, silencieuses ou coupées, délai entre deux alertes et pause d’une à vingt-quatre heures. Chaque caméra a aussi sa propre cloche.</p></article>
<article class="c-visage"><h3>Le journal</h3><p>Toutes les alertes sur une ligne de temps, avec leur photo, filtrables par caméra.</p></article>
<article class="c-accent"><h3>Contrôle à distance</h3><p>Pour les comptes autorisés : coupez ou relancez la détection, les mails, WhatsApp et les autres notifications de Flux. Chaque action est notée avec votre nom.</p></article>
<article class="c-succes"><h3>Votre compte</h3><p>Mot de passe, appareils connectés, export de vos données et suppression du compte, directement depuis l’application.</p></article>
<article class="c-accent"><h3>Mises à jour automatiques</h3><p>FluxLite vérifie ce site à chaque ouverture et propose la nouvelle version, sans passer par le Play Store.</p></article>
</div>
</div></section>

<section class="section"><div class="conteneur deux">
<div>
<h2>Un compte par personne, une entreprise par client</h2>
<p class="discret">Chaque PC Flux sert aussi de petit serveur privé. Vos clients créent leur compte depuis l’application, vous le validez dans Flux
et vous choisissez les caméras visibles par chaque entreprise.</p>
<ul class="liste-coche">
<li><strong>Entreprise A</strong> voit ses caméras, <strong>Entreprise B</strong> les siennes.</li>
<li>Comptes suspendus, mots de passe réinitialisés et appareils déconnectés depuis le PC.</li>
<li>Le droit de contrôle à distance s’accorde compte par compte.</li>
</ul>
</div>
<div>
<h2>Sécurité</h2>
<ul class="liste-coche">
<li><strong>Clé du serveur</strong> : FluxLite vérifie l’empreinte unique de votre PC à chaque connexion et refuse tout autre ordinateur.</li>
<li><strong>Chiffrement TLS</strong> de bout en bout entre le téléphone et le PC, même sur un Wi-Fi public.</li>
<li><strong>Mots de passe</strong> jamais stockés, seulement leur empreinte. Blocage après cinq essais ratés.</li>
<li><strong>Captures d’écran bloquées</strong> par défaut, rien d’affiché sur l’écran verrouillé.</li>
</ul>
</div>
</div></section>
"""

REMOTE = f"""
<section class="page-tete"><div class="conteneur deux">
<div>
<h1>Flux Remote</h1>
<p class="lede">La télécommande de Flux pour ordinateur. Elle se connecte au PC qui fait tourner Flux, avec la même clé et le même compte que FluxLite.</p>
<div class="actions"><a class="btn btn-plein" href="telecharger.html#remote">{ico(I["telecharger"])}Télécharger Flux Remote</a>
<a class="btn btn-ligne" href="guide.html#remote">Comment la relier</a></div>
<p class="petit" style="margin-top:18px">Windows 10 et 11, Linux Mint, Ubuntu et Debian. Gratuit pendant la phase de développement.</p>
</div>
<div><img class="capture" src="assets/images/remote-tableau.jpg" width="1400" height="880"
alt="Tableau de bord de Flux Remote : caméras en direct, personnes à l’image, alertes du jour et actions rapides"></div>
</div></section>

<section class="section"><div class="conteneur">
<div class="legende">
<article class="c-personne"><h3>Tableau de bord</h3><p>Caméras en direct, personnes à l’image, alertes du jour, personnes connues et état de la détection, d’un seul regard.</p></article>
<article class="c-accent"><h3>Mur de caméras</h3><p>Une à quatre colonnes. Double-clic pour ouvrir une caméra en vidéo directe dans sa fenêtre : plein écran, toujours au premier plan, capture.</p></article>
<article class="c-zone"><h3>Alertes près de l’horloge</h3><p>Notification et son à chaque alerte, avec la caméra au clic. Sonores, silencieuses ou coupées, en pause, avec un délai, caméra par caméra.</p></article>
<article class="c-visage"><h3>Journal</h3><p>Toutes les alertes avec leur photo, recherche, filtre par caméra et export pour tableur.</p></article>
<article class="c-succes"><h3>Discrète</h3><p>Se range dans la zone de notification, démarre avec l’ordinateur si vous le voulez, et une seule fenêtre à la fois.</p></article>
<article class="c-accent"><h3>Mises à jour automatiques</h3><p>Flux Remote propose la nouvelle version au démarrage, la vérifie et l’installe toute seule.</p></article>
</div>
</div></section>

<section class="section"><div class="conteneur deux">
<div>
<h2>Toutes les commandes de Flux</h2>
<p class="discret">Pour les comptes que le responsable du PC Flux autorise. Chaque commande est notée dans le journal de Flux avec le nom de la personne.</p>
<ul class="liste-coche">
<li><strong>Détection</strong> de toutes les caméras ou d’une seule, et le niveau de scan.</li>
<li><strong>Caméras</strong> : démarrer, arrêter, enregistrer une vidéo des dernières secondes sur le PC.</li>
<li><strong>Notifications</strong> : mails, WhatsApp, Telegram, SMS, appel, ntfy, Discord, webhook.</li>
<li><strong>Délais</strong> entre deux notifications et entre deux mails.</li>
<li><strong>Mode discret</strong> : tout couper en un clic, tout réactiver en un autre.</li>
</ul>
</div>
<div><img class="capture" src="assets/images/remote-controle.jpg" width="1400" height="880" loading="lazy"
alt="Page Contrôle de Flux Remote : détection, niveau de scan, délais et interrupteurs par caméra"></div>
</div></section>

<section class="section"><div class="conteneur">
<div class="intro"><h2>Sécurité et licences</h2></div>
<div class="config">
<div><h3>Connexion chiffrée</h3><p>Flux Remote vérifie la clé unique du PC Flux avant d’envoyer quoi que ce soit, puis chiffre tous les échanges.</p></div>
<div><h3>Session protégée</h3><p>Sous Windows, la session est chiffrée par le système et liée à votre compte Windows. Elle se révoque depuis Flux ou depuis l’onglet Compte.</p></div>
<div><h3>Composants libres</h3><p>Python, Qt pour Python (LGPL) et cryptography (Apache 2.0) : aucune licence payante, distribution commerciale permise.</p></div>
</div>
</div></section>
"""

QR_APK = segno.make(f"{URL_SITE}/telecharger.html#fluxlite", error="m").svg_inline(scale=4, border=1, dark="#0A1220", light="#ffffff")
QR_APK = QR_APK.replace("<svg ", '<svg role="img" aria-label="QR code vers cette page" ', 1)

TELECHARGER = f"""
<section class="page-tete"><div class="conteneur">
<h1>Télécharger</h1>
<p class="lede">Flux s’installe sur le PC relié aux caméras. Flux Remote le pilote depuis un autre ordinateur, FluxLite depuis un téléphone Android. Tous sont gratuits pendant la phase de développement.</p>
</div></section>

<section class="section" style="padding-top:16px"><div class="conteneur">
<h2 class="titre-systemes">Choisissez votre système</h2>
<div class="systemes">
<article class="systeme" data-systeme="windows" style="--c: var(--accent-vif)">
<div class="pictogramme">{ico(I["windows"])}</div>
<div class="texte"><h3>Windows <span class="badge-systeme">Votre système</span></h3><p>Windows 10 et 11</p></div>
<div class="liens">
<a class="btn btn-plein" data-dl="flux-windows" href="#flux" aria-disabled="true">{ico(I["telecharger"])}Flux</a>
<a class="btn btn-ligne" data-dl="remote-windows" href="#remote" aria-disabled="true">{ico(I["telecharger"])}Flux Remote</a>
</div>
</article>
<article class="systeme" data-systeme="linux" style="--c: var(--zone)">
<div class="pictogramme">{ico(I["linux"])}</div>
<div class="texte"><h3>Linux <span class="badge-systeme">Votre système</span></h3><p>Linux Mint, Ubuntu, Debian</p></div>
<div class="liens">
<a class="btn btn-plein" data-dl="flux-linux" href="#flux" aria-disabled="true">{ico(I["telecharger"])}Flux</a>
<a class="btn btn-ligne" data-dl="remote-linux" href="#remote" aria-disabled="true">{ico(I["telecharger"])}Flux Remote</a>
</div>
<p class="petit">Serveur : <a href="https://github.com/{DEPOT_SITE}/tree/HEAD/relais">relais Flux</a> pour l’accès hors WiFi.</p>
</article>
<article class="systeme" data-systeme="android" style="--c: var(--personne)">
<div class="pictogramme">{ico(I["android"])}</div>
<div class="texte"><h3>Android <span class="badge-systeme">Votre système</span></h3><p>Android 8 ou plus récent</p></div>
<div class="liens">
<a class="btn btn-plein" data-dl="apk" href="#fluxlite" aria-disabled="true">{ico(I["telecharger"])}FluxLite</a>
</div>
</article>
</div>

<div class="offres">
<article class="offre" id="flux">
<h2>Flux pour PC</h2>
<p class="version" id="flux-version">Recherche de la dernière version…</p>
<p class="discret">Une version pour Windows 10 et 11, une pour Linux Mint, Ubuntu et Debian. L’installateur s’occupe de Python, des modèles et des dépendances.</p>
<pre class="notes" id="flux-notes" hidden></pre>
<div class="pied">
<div class="actions" style="margin-top:0">
<a class="btn btn-plein" id="flux-windows" data-dl="flux-windows" href="{DEPOT_FLUX}/releases" aria-disabled="true">{ico(I["windows"])}Windows</a>
<a class="btn btn-ligne" id="flux-linux" data-dl="flux-linux" href="{DEPOT_FLUX}/releases" aria-disabled="true">{ico(I["linux"])}Linux</a></div>
<p class="petit" style="margin-top:12px">Décompressez l’archive, puis lancez <code>installer.bat</code> (Windows) ou <code>bash installer.sh</code> (Linux).
<a href="guide.html#windows">Guide pas à pas</a></p>
</div>
</article>
<article class="offre" id="remote">
<h2>Flux Remote pour PC</h2>
<p class="version" id="remote-version">Recherche de la dernière version…</p>
<p class="discret">La télécommande de Flux sur un autre ordinateur. Windows 10 et 11, Linux Mint, Ubuntu et Debian. PC Flux 0.9.1 ou plus récent.</p>
<pre class="notes" id="remote-notes" hidden></pre>
<div class="pied">
<div class="actions" style="margin-top:0">
<a class="btn btn-plein" id="remote-windows" data-dl="remote-windows" href="#" aria-disabled="true">{ico(I["windows"])}Windows</a>
<a class="btn btn-ligne" id="remote-linux" data-dl="remote-linux" href="#" aria-disabled="true">{ico(I["linux"])}Linux</a></div>
<p class="petit" style="margin-top:12px">Décompressez l’archive dans un dossier à vous, puis lancez <code>FluxRemote</code>.
<a href="guide.html#remote">Guide pas à pas</a></p>
<p class="petit" hidden>Comme Flux, avec Python : <a id="remote-sources" href="#">version à installer</a> avec <code>installer.bat</code> ou <code>installer.sh</code>.</p>
</div>
</article>
<article class="offre" id="fluxlite">
<h2>FluxLite pour Android</h2>
<p class="version" id="apk-version">Recherche de la dernière version…</p>
<p class="discret">Android 8 ou plus récent. Un PC Flux 0.8 ou plus récent est nécessaire (0.9 pour le contrôle à distance).</p>
<pre class="notes" id="apk-notes" hidden></pre>
<div class="pied">
<a class="btn btn-plein" id="apk-lien" data-dl="apk" href="#" aria-disabled="true">{ico(I["android"])}Télécharger l’APK</a>
<div class="qr">{QR_APK}<p class="petit" style="margin:0">Sur ordinateur ? Scannez ce code avec le téléphone pour ouvrir cette page dessus.</p></div>
<p class="empreinte" id="apk-empreinte"></p>
</div>
</article>
</div>
</div></section>

<section class="section"><div class="conteneur">
<div class="intro"><h2>Installer l’APK sur le téléphone</h2>
<p>FluxLite ne passe pas par le Play Store. Android demande donc une autorisation la première fois, c’est normal.</p></div>
<ol class="etapes">
<li><h3>Téléchargez</h3><p>Ouvrez cette page sur le téléphone et touchez « Télécharger l’APK ».</p></li>
<li><h3>Autorisez la source</h3><p>Touchez le fichier téléchargé. Android propose « Paramètres » : activez « Autoriser cette source », puis revenez.</p></li>
<li><h3>Installez</h3><p>Touchez « Installer ». Si Play Protect affiche « Appli non analysée », choisissez « Plus d’infos » puis « Installer quand même ».</p></li>
<li><h3>Reliez-la à Flux</h3><p>Dans Flux, ouvrez la page FluxLite et scannez son QR code depuis l’application.</p></li>
</ol>
</div></section>

<section class="section"><div class="conteneur">
<div class="intro"><h2>Matériel conseillé pour le PC</h2></div>
<div class="config">
<div><h3>Minimum</h3><ul><li>Processeur 4 cœurs (Intel N100, Celeron, Ryzen)</li><li>8 Go de mémoire</li><li>10 Go d’espace libre</li></ul></div>
<div><h3>Recommandé</h3><ul><li>Carte graphique NVIDIA (RTX 3050 ou plus)</li><li>16 Go de mémoire</li><li>Disque SSD pour les vidéos des passages</li></ul></div>
<div><h3>Réseau</h3><ul><li>PC et caméras sur le même réseau</li><li>Accès Internet pour les mises à jour et les alertes</li></ul></div>
</div>
<p class="petit" style="margin-top:28px">Anciennes versions et code source : <a href="{DEPOT_FLUX}/releases">versions de Flux sur GitHub</a>.</p>
</div></section>
"""

GUIDE = f"""
<section class="page-tete"><div class="conteneur">
<h1>Guide</h1>
<p class="lede">De l’installation à la première alerte sur votre téléphone.</p>
</div></section>
<section class="section" style="padding-top:8px"><div class="conteneur colonnes">
<nav class="sommaire" aria-label="Sommaire du guide">
<a href="#windows">Installer sur Windows</a><a href="#linux">Installer sur Linux</a><a href="#camera">Ajouter une caméra</a>
<a href="#alertes">Configurer les alertes</a><a href="#fluxlite">Relier FluxLite</a><a href="#remote">Flux Remote</a><a href="#distance">Accès hors du site</a>
<a href="#maj">Mises à jour</a><a href="#faq">Questions fréquentes</a></nav>
<div class="prose">
<h2 id="windows" style="margin-top:0">Installer sur Windows</h2>
<ol>
<li>Téléchargez Flux depuis la page <a href="telecharger.html">Télécharger</a> et décompressez l’archive dans un dossier à vous, par exemple <code>Documents\\Flux</code>.</li>
<li>Double-cliquez sur <code>installer.bat</code>. Il installe Python, Microsoft Visual C++, PyTorch, les dépendances et les modèles, puis crée un raccourci sur le bureau. Comptez 10 à 20 minutes.</li>
<li>Acceptez les autorisations de Windows quand elles apparaissent.</li>
<li>Lancez Flux avec le raccourci du bureau.</li>
</ol>
<h2 id="linux">Installer sur Linux</h2>
<p>Linux Mint, Ubuntu et Debian. Ouvrez un terminal dans le dossier décompressé et tapez <code>bash installer.sh</code>. L’installateur crée une icône dans le menu et propose le démarrage automatique, utile pour un mini-PC dédié.</p>
<h2 id="camera">Ajouter une caméra</h2>
<ol>
<li>Page <strong>Caméras</strong>, bouton <strong>Ajouter</strong>.</li>
<li>Choisissez <strong>Caméra ONVIF</strong> pour que Flux cherche les caméras du réseau, ou <strong>Caméra, fichier ou lien</strong> pour une adresse RTSP ou une webcam.</li>
<li>Touchez <strong>Démarrer</strong>. Dessinez des zones sur l’image si vous voulez surveiller une porte ou une allée.</li>
</ol>
<div class="note info">La pastille <strong>Détection</strong> en haut de la page coupe l’analyse de toutes les caméras. Chaque caméra a aussi la sienne. Les images restent affichées, mais aucune alerte n’est envoyée.</div>
<h2 id="alertes">Configurer les alertes</h2>
<p>Dans <strong>Réglages › Alertes et mail</strong> et <strong>Réglages › Notifications</strong>, activez les canaux que vous voulez : mail, WhatsApp, Telegram, SMS, ntfy, Discord. Chaque canal a un bouton de test. Réglez le délai entre deux alertes pour ne pas être submergé.</p>
<h2 id="fluxlite">Relier FluxLite</h2>
<ol>
<li>Dans Flux, ouvrez la page <strong>FluxLite</strong> et activez le serveur. Windows demande d’autoriser Flux dans le pare-feu : acceptez pour le réseau privé.</li>
<li>Installez FluxLite sur le téléphone (<a href="telecharger.html#fluxlite">voir Télécharger</a>), puis touchez <strong>Scanner le QR code</strong>.</li>
<li>Acceptez les conditions d’utilisation et créez votre compte.</li>
<li>Dans Flux, onglet <strong>Comptes</strong>, validez le compte et rattachez-le à une entreprise. Dans l’onglet <strong>Entreprises</strong>, cochez les caméras visibles.</li>
<li>Pour permettre le contrôle à distance, faites un clic droit sur le compte et choisissez <strong>Autoriser le pilotage à distance</strong>.</li>
</ol>
<h2 id="remote">Flux Remote sur un autre ordinateur</h2>
<ol>
<li>Téléchargez Flux Remote (<a href="telecharger.html#remote">Télécharger</a>) et décompressez-le dans un dossier à vous, par exemple <code>Documents\\Flux Remote</code>. Évitez « Program Files » : Flux Remote doit pouvoir s’y mettre à jour.</li>
<li>Lancez <code>FluxRemote</code> (ou, pour la version Python, d’abord <code>installer.bat</code> / <code>bash installer.sh</code>, puis <code>FluxRemote.bat</code> / <code>./FluxRemote.sh</code>). Si Windows affiche « Windows a protégé votre ordinateur », choisissez « Informations complémentaires » puis « Exécuter quand même ».</li>
<li>Dans Flux, page <strong>FluxLite</strong>, cliquez sur <strong>Copier le lien pour Flux Remote</strong> et collez-le dans Flux Remote. Vous pouvez aussi saisir l’adresse, le port et la clé.</li>
<li>Acceptez les conditions, connectez-vous avec votre compte FluxLite ou créez-en un, puis faites-le valider dans Flux.</li>
</ol>
<h2 id="distance">Accès hors du site</h2>
<p>Sur le Wi-Fi du site, FluxLite et Flux Remote se connectent directement au PC Flux. Depuis la 4G ou un autre bâtiment, ils passent tout seuls par le <strong>relais Flux</strong> : rien à ouvrir dans la box, aucun VPN, le même QR code.</p>
<ul>
<li>Le PC Flux se connecte lui-même au relais (connexion sortante, acceptée par toutes les box, même en 4G) et prouve son identité avec sa clé.</li>
<li>Les échanges restent chiffrés de bout en bout entre le téléphone et le PC Flux : le relais ne voit ni les images, ni les mots de passe, ni les alertes.</li>
<li>Dans Flux, page <strong>FluxLite</strong>, la section <strong>Accès hors WiFi</strong> indique si le PC est joignable par Internet. Elle se désactive d’un clic.</li>
</ul>
<h2 id="maj">Mises à jour</h2>
<p>Flux vérifie GitHub à chaque démarrage et propose la nouvelle version dans <strong>Réglages › Mises à jour</strong>. Vos réglages, votre base, vos modèles et la clé FluxLite ne sont jamais remplacés. FluxLite vérifie ce site à chaque ouverture et propose sa mise à jour dans l’onglet <strong>Compte</strong>.</p>

<h2 id="faq">Questions fréquentes</h2>
<details class="faq"><summary>Faut-il une carte graphique NVIDIA ?</summary><div>Non. Sans carte NVIDIA, Flux utilise le moteur OpenVINO, conçu pour les processeurs Intel et AMD. Choisissez alors les niveaux Rapide ou Équilibré.</div></details>
<details class="faq"><summary>Mes images partent-elles sur Internet ?</summary><div>Non. L’analyse se fait sur le PC. Seules les alertes que vous configurez sont envoyées (mail, messageries, FluxLite), avec la photo si vous l’avez choisi.</div></details>
<details class="faq"><summary>FluxLite ne trouve pas le serveur</summary><div>Vérifiez que le serveur est activé dans la page FluxLite de Flux et que Windows a autorisé Flux dans le pare-feu. Hors du site, vérifiez dans la même page que l’<strong>Accès hors WiFi</strong> est vert : voyez <a href="#distance">Accès hors du site</a>.</div></details>
<details class="faq"><summary>« Ce serveur ne présente pas la bonne clé »</summary><div>FluxLite refuse de se connecter à un ordinateur qui n’est pas le vôtre. Si vous avez réinstallé Flux sans garder le dossier <code>fluxlite</code>, la clé a changé : dans FluxLite, Compte › Serveur › Changer de serveur, puis scannez le nouveau QR code.</div></details>
<details class="faq"><summary>Je ne vois pas le bouton de contrôle à distance</summary><div>Il apparaît seulement pour les comptes autorisés, avec un PC Flux 0.9 ou plus récent. Demandez au responsable du PC d’activer « Autoriser le pilotage à distance » sur votre compte.</div></details>
<details class="faq"><summary>Est-ce légal de filmer avec Flux ?</summary><div>Oui, dans le respect du RGPD et des règles de votre pays : informez les personnes filmées par un panneau, ne filmez pas au-delà de votre propriété et limitez la durée de conservation. En Belgique, déclarez vos caméras sur <a href="https://www.declarationcamera.be">declarationcamera.be</a>.</div></details>
<details class="faq"><summary>Flux Remote se ferme quand je clique sur la croix ?</summary><div>Non : par défaut, il se range dans la zone de notification, près de l’horloge, pour continuer à recevoir les alertes. Pour le quitter, faites un clic droit sur son icône puis « Quitter ». Ce comportement se change dans Réglages.</div></details>
<details class="faq"><summary>Combien coûte Flux ?</summary><div>Flux est gratuit pendant sa phase de développement. Les offres professionnelles arriveront avec la version 1.0.</div></details>
</div>
</div></section>
"""

NOUVEAUTES = """
<section class="page-tete"><div class="conteneur">
<h1>Nouveautés</h1>
<p class="lede">L’historique des versions, tiré directement des notes publiées avec chaque mise à jour.</p>
</div></section>
<section class="section" style="padding-top:8px"><div class="conteneur">
<div class="onglets" role="tablist" aria-label="Logiciel">
<button role="tab" aria-selected="true" aria-controls="versions-flux" id="o-flux">Flux pour PC</button>
<button role="tab" aria-selected="false" aria-controls="versions-fluxlite" id="o-lite">FluxLite</button>
<button role="tab" aria-selected="false" aria-controls="versions-remote" id="o-remote">Flux Remote</button>
</div>
<div class="versions" id="versions-flux" role="tabpanel" aria-labelledby="o-flux"><p class="discret">Chargement des notes de version…</p></div>
<div class="versions" id="versions-fluxlite" role="tabpanel" aria-labelledby="o-lite" hidden>
<article><div><h3>FluxLite 1.1.0</h3></div><div><ul>
<li>Contrôle à distance de Flux : détection de toutes les caméras ou d’une seule, notifications, mails, WhatsApp, Telegram, SMS (comptes autorisés, PC Flux 0.9 ou plus récent).</li>
<li>Badge « Détection coupée » sur les caméras et bandeau quand la détection est en pause sur le PC.</li>
<li>Mises à jour automatiques depuis le site officiel, avec un bandeau quand une nouvelle version est disponible.</li>
<li>Lien vers le site dans l’onglet Compte.</li></ul></div></article>
<article><div><h3>FluxLite 1.0.0</h3></div><div><ul>
<li>Première version : caméras en direct, plein écran avec zoom et rotation, alertes avec photo, cloche, journal, compte, conditions d’utilisation et RGPD.</li></ul></div></article>
</div>
<div class="versions" id="versions-remote" role="tabpanel" aria-labelledby="o-remote" hidden>
<article><div><h3>Flux Remote 1.0.0</h3></div><div><ul>
<li>Première version : tableau de bord, mur de caméras et vidéo directe, contrôle à distance de Flux, journal avec export, alertes dans la zone de notification, compte, réglages et mises à jour automatiques.</li></ul></div></article>
</div>
</div></section>
"""

A_PROPOS = f"""
<section class="page-tete"><div class="conteneur">
<h1>À propos</h1>
<p class="lede">Flux est né d’une idée simple : une caméra de surveillance devrait signaler ce qu’elle voit, au lieu de tout enregistrer en attendant qu’on cherche.</p>
</div></section>
<section class="section" style="padding-top:8px"><div class="conteneur prose">
<h2 style="margin-top:0">Pour qui</h2>
<p>Flux s’adresse aux sociétés de sécurité et aux commerces, des petites boutiques aux grandes surfaces. Le PC Flux tourne sur place,
et chaque client suit ses propres caméras avec FluxLite.</p>
<h2>Nos principes</h2>
<ul>
<li><strong>Sur place d’abord.</strong> L’analyse se fait sur votre ordinateur. Vous gardez la main sur vos images.</li>
<li><strong>Respect de la vie privée.</strong> Les visages et les plaques sont des données personnelles : Flux limite leur conservation et vous aide à respecter le RGPD.</li>
<li><strong>Simple à installer.</strong> Un installateur qui fait tout, des réglages adaptés à votre machine, des mises à jour qui ne cassent rien.</li>
<li><strong>Utilisable sans matériel coûteux.</strong> Un mini-PC sans carte graphique suffit pour commencer.</li>
</ul>
<h2>Où en est le projet</h2>
<p>Flux est en version de développement (alpha). Chaque mise à jour apporte de nouvelles fonctions et des corrections, publiées dans les
<a href="nouveautes.html">nouveautés</a>. La prochaine grande étape est la <strong>version 1.0 stable</strong>, qui arrivera avec les offres professionnelles.</p>
<h2>Technologies</h2>
<p>Python et PySide6 pour le logiciel, YOLO26 et RT-DETR pour la détection, YuNet et SFace pour les visages, OpenCV, PyTorch avec CUDA
et OpenVINO pour les calculs. FluxLite est écrite en Kotlin avec Jetpack Compose.</p>
<h2>Logiciel libre et intelligence artificielle</h2>
<p>Flux, FluxLite, Flux Remote, l’interface web et le relais sont des logiciels libres publiés par DMS Security sous licence
<strong>GNU AGPL-3.0</strong> : le code est public sur GitHub. Ils ont été conçus et développés <strong>avec l’aide d’outils
d’intelligence artificielle</strong> (assistant de programmation), sous la direction et la vérification de leur auteur. Les analyses
d’images tournent sur le PC du client : aucune image n’est envoyée à un service d’IA.</p>
<p><strong>Crédits :</strong> conception, choix des fonctions, tests et validation par DMS Security. Code et textes écrits en partie
avec l’assistant d’IA Claude (Anthropic), qui cède à l’utilisateur ses droits éventuels sur ce qu’il produit. La licence AGPL-3.0
couvre l’apport humain ; les parties produites uniquement par l’IA peuvent ne pas être protégées par le droit d’auteur.</p>
<h2>Contact et feedback</h2>
<p>Une question, une idée ou un problème ? Utilisez le bouton <strong>Feedback</strong> dans chaque programme, écrivez à
<a href="mailto:dms.security.list@gmail.com">dms.security.list@gmail.com</a> ou ouvrez un ticket sur
<a href="{DEPOT_FLUX}/issues">GitHub</a>.</p>
</div></section>
"""

MENTIONS = f"""
<section class="page-tete"><div class="conteneur">
<h1>Mentions légales</h1>
<p class="lede">Qui édite Flux, et selon quelles règles.</p>
</div></section>
<section class="section" style="padding-top:8px"><div class="conteneur prose">
<h2 style="margin-top:0">Éditeur</h2>
<p><strong>DMS Security</strong><br>Adresse : [à compléter]<br>Numéro d’entreprise (BCE) : [à compléter]<br>
Contact : <a href="mailto:dms.security.list@gmail.com">dms.security.list@gmail.com</a></p>
<h2>Hébergement</h2>
<p>GitHub, Inc., 88 Colin P. Kelly Jr. Street, San Francisco, CA 94107, États-Unis (GitHub Pages).</p>
<h2>Licence des logiciels</h2>
<p>Flux, FluxLite, Flux Remote, l’interface web de Flux et le relais Flux sont des logiciels libres publiés sous la
<a href="https://www.gnu.org/licenses/agpl-3.0.html">GNU Affero General Public License v3.0</a>, sans garantie. Le code source est public :
<a href="{DEPOT_FLUX}">Flux</a>, <a href="https://github.com/Daoakashi/FluxLite">FluxLite</a>,
<a href="https://github.com/Daoakashi/FluxRemote">Flux Remote</a>, <a href="https://github.com/Daoakashi/flux-web">site et relais</a>.
Les noms « Flux », « FluxLite » et « Flux Remote » et le logo désignent les logiciels de DMS Security : une version modifiée et
redistribuée par un tiers doit porter un autre nom.</p>
<h2>Intelligence artificielle</h2>
<p>Les logiciels et ce site ont été conçus et développés avec l’aide d’outils d’intelligence artificielle, sous la direction et la
vérification de leur auteur. Flux utilise lui-même des modèles d’IA pour analyser les images, sur le PC du client, sans rien envoyer à un
service externe.</p>
<h2>Textes juridiques</h2>
<p>Conditions de vente, conditions d’utilisation des applications, accord de sous-traitance RGPD, obligations des clients (loi caméras),
modèles de registre et d’analyse d’impact, règlement européen sur l’IA : dossier
<a href="{DEPOT_FLUX}/tree/main/juridique">juridique</a> du dépôt de Flux.</p>
<h2>Droit applicable</h2>
<p>Droit belge.</p>
</div></section>
"""

CONFIDENTIALITE = f"""
<section class="page-tete"><div class="conteneur">
<h1>Confidentialité</h1>
<p class="lede">Ce que ce site, Flux et FluxLite font de vos données. Version du 18 octobre 2026. Éditeur : DMS Security.</p>
</div></section>
<section class="section" style="padding-top:8px"><div class="conteneur prose">
<h2 style="margin-top:0">Ce site</h2>
<p>Ce site n’utilise ni cookie, ni outil de mesure d’audience, ni traceur publicitaire. Les polices sont hébergées avec le site.
Il est hébergé par GitHub Pages (GitHub, Inc.), qui enregistre l’adresse IP des visiteurs pour la sécurité de son service.
Les pages Télécharger et Nouveautés interrogent GitHub pour afficher les dernières versions.</p>
<h2>Le logiciel Flux</h2>
<p>Flux fonctionne sur l’ordinateur de l’utilisateur. Les images, les vidéos, la base des visages et le journal y restent.
Le responsable du traitement est l’entreprise ou la personne qui installe et utilise Flux, pas l’éditeur du logiciel.
Flux contacte GitHub pour vérifier les mises à jour, sans envoyer aucune donnée personnelle.</p>
<h2>L’application FluxLite</h2>
<p>FluxLite se connecte uniquement au PC Flux que vous avez appairé, en connexion chiffrée. Votre compte (nom, prénom, adresse mail,
empreinte du mot de passe, appareil, dates de connexion) est stocké sur ce PC, sous la responsabilité de son exploitant.
L’application vérifie aussi ce site pour ses mises à jour, sans transmettre d’information sur vous.</p>
<h2>L’accès hors WiFi (relais Flux)</h2>
<p>Hors du réseau du PC Flux, FluxLite et Flux Remote passent par le relais Flux. Le relais ne fait que transmettre des données
chiffrées de bout en bout entre votre appareil et le PC Flux : il ne peut lire ni les images, ni les alertes, ni les identifiants.
Il voit seulement, le temps de la connexion, l’adresse IP de l’appareil et la clé publique du PC Flux joint. Il ne garde aucun
historique de ces connexions. L’exploitant d’un PC Flux peut désactiver cet accès dans Flux.</p>
<p>Depuis l’onglet Compte de l’application, vous pouvez exporter vos données et supprimer votre compte. Pour toute autre demande,
adressez-vous au responsable de votre serveur Flux.</p>
<h2>Feedback</h2>
<p>Le bouton Feedback des programmes ouvre votre messagerie ou GitHub avec un message que vous relisez avant de l’envoyer : rien n’est envoyé
automatiquement. Les messages reçus par mail (adresse, contenu, versions du programme et du système) servent seulement à vous répondre et à
améliorer Flux, et sont conservés trois ans au plus après le dernier échange. Un ticket GitHub est public.</p>
<h2>Vos droits</h2>
<p>Vous disposez d’un droit d’accès, de rectification, d’effacement, de limitation, d’opposition et de portabilité. Vous pouvez saisir
l’Autorité de protection des données (Belgique) ou la CNIL (France).</p>
</div></section>
"""

ERREUR = f"""
<section class="erreur-404"><div class="conteneur">
<h1>Rien à l’image.</h1>
<p class="lede" style="margin-inline:auto">Cette page n’existe pas ou a changé d’adresse.</p>
<div class="actions" style="justify-content:center"><a class="btn btn-plein" href="index.html">Retour à l’accueil</a>
<a class="btn btn-ligne" href="telecharger.html">Télécharger Flux</a></div>
</div></section>
"""

PAGES = [
    ("index.html", "Accueil", "Flux analyse vos caméras de surveillance en direct, repère personnes et véhicules et vous alerte sur votre téléphone. Tout reste sur votre ordinateur.", ACCUEIL),
    ("fonctionnalites.html", "Fonctionnalités", "Détection des personnes, visages, véhicules et plaques, zones, alertes, vidéos des passages, murs vidéo.", FONCTIONNALITES),
    ("fluxlite.html", "FluxLite", "L’application Android de Flux : caméras en direct, alertes avec photo, contrôle à distance, connexion chiffrée.", FLUXLITE),
    ("remote.html", "Flux Remote", "Flux Remote : la télécommande de Flux pour Windows et Linux. Caméras, alertes et commandes à distance.", REMOTE),
    ("telecharger.html", "Télécharger", "Téléchargez Flux pour Windows et Linux, Flux Remote et l’application FluxLite pour Android.", TELECHARGER),
    ("guide.html", "Guide", "Installer Flux, ajouter une caméra, configurer les alertes et relier FluxLite.", GUIDE),
    ("nouveautes.html", "Nouveautés", "Historique des versions de Flux et de FluxLite.", NOUVEAUTES),
    ("a-propos.html", "À propos", "Flux, surveillance vidéo intelligente qui tourne sur votre propre ordinateur.", A_PROPOS),
    ("confidentialite.html", "Confidentialité", "Données personnelles, RGPD et confidentialité de Flux, FluxLite et de ce site.", CONFIDENTIALITE),
    ("mentions-legales.html", "Mentions légales", "Éditeur, hébergement, licence AGPL-3.0 et usage de l’intelligence artificielle.", MENTIONS),
    ("404.html", "Page introuvable", "Cette page n’existe pas.", ERREUR),
]

def typo(t):
    """Espaces insécables de la typographie française (pas de « orphelin en fin de ligne)."""
    for a, b in (("« ", "«\u00a0"), (" »", "\u00a0»"), (" :", "\u00a0:"), (" ?", "\u202f?"), (" !", "\u202f!"), (" ;", "\u202f;")):
        t = t.replace(a, b)
    return t


for fichier, titre, desc, corps in PAGES:
    html = page(fichier, titre, desc, typo(corps))
    if fichier == "404.html":  # servie depuis n'importe quel chemin : adresses absolues
        html = html.replace('href="assets/', f'href="{BASE}assets/').replace('src="assets/', f'src="{BASE}assets/')
        for f, _ in NAV + [("telecharger.html", ""), ("confidentialite.html", ""), ("mentions-legales.html", ""), ("guide.html#faq", ""),
                           ("remote.html", "")]:
            html = html.replace(f'href="{f}"', f'href="{BASE}{f}"')
    with open(os.path.join(SORTIE, fichier), "w", encoding="utf-8") as f:
        f.write(html)
with open(os.path.join(SORTIE, "assets", "logo.svg"), "w", encoding="utf-8") as f:
    f.write(LOGO.replace('<svg viewBox="0 0 24 24" aria-hidden="true">', '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'))
print("pages :", ", ".join(p[0] for p in PAGES))
