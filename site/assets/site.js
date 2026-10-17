/* Flux — scripts du site (aucun cookie, aucun traceur). */
"use strict";

/* Réglages du site : à adapter si les dépôts GitHub changent de nom. */
const CONFIG = {
  depotFlux: "Daoakashi/Flux",                    // programme PC (releases = versions téléchargeables)
  depotFluxLite: "Daoakashi/FluxLite",            // application Android (releases v1.2.0… = APK)
  depotRemote: "Daoakashi/FluxRemote",            // télécommande pour PC (releases v1.1.0… = archives)
};
const API = "https://api.github.com/repos/";

/* --- menu sur téléphone ---------------------------------------------------------------------- */
const burger = document.querySelector(".burger");
const nav = document.getElementById("nav");
if (burger && nav) {
  burger.addEventListener("click", () => {
    const ouvert = nav.classList.toggle("ouvert");
    burger.setAttribute("aria-expanded", String(ouvert));
  });
}
document.querySelectorAll("[data-annee]").forEach((e) => { e.textContent = new Date().getFullYear(); });

/* --- outils -------------------------------------------------------------------------------------- */
const dateFr = (iso) => {
  try { return new Date(iso).toLocaleDateString("fr-BE", { day: "numeric", month: "long", year: "numeric" }); }
  catch { return ""; }
};
const taille = (o) => (o >= 1e6 ? `${(o / 1e6).toFixed(1).replace(".", ",")} Mo` : `${Math.round(o / 1e3)} Ko`);
const remplir = (id, texte) => { const e = document.getElementById(id); if (e) e.textContent = texte; };
async function json(url) {
  const r = await fetch(url, { headers: { Accept: "application/vnd.github+json" }, cache: "no-cache" });
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  return r.json();
}
/* « Beta Version 0.9.0 alpha », « v0.9.0-alpha » -> « 0.9.0 alpha » */
function libelleVersion(texte) {
  const m = String(texte || "").match(/(\d+\.\d+(?:\.\d+)?)/);
  if (!m) return texte || "";
  const canal = /alpha/i.test(texte) ? " alpha" : /beta/i.test(texte) ? " beta" : /rc/i.test(texte) ? " rc" : "";
  return m[1] + canal;
}

/* --- page Télécharger ------------------------------------------------------------------------- */
/* Système du visiteur : sa tuile est mise en avant et son bouton passe en premier plan. */
const UA = navigator.userAgent || "";
const SYSTEME = /Android/i.test(UA) ? "android" : /Windows/i.test(UA) ? "windows"
  : /Linux|X11|CrOS/i.test(UA) ? "linux" : "";
document.querySelectorAll(`.systeme[data-systeme="${SYSTEME}"]`).forEach((t) => t.classList.add("actuel"));

/* Tous les boutons d'un même téléchargement (tuile du système et carte du produit) reçoivent le même lien. */
function lier(cle, url) {
  document.querySelectorAll(`[data-dl="${cle}"]`).forEach((a) => { a.href = url; a.removeAttribute("aria-disabled"); });
}
/* Sur Linux, le bouton Linux d'une carte passe en premier plan. */
function premierPlanLinux(win, lin) {
  if (SYSTEME === "linux" && win && lin) { win.className = "btn btn-ligne"; lin.className = "btn btn-plein"; }
}

async function chargerFlux() {
  if (!document.querySelector('[data-dl="flux-windows"]')) return;
  const page = `https://github.com/${CONFIG.depotFlux}/releases`;
  try {
    const versions = await json(`${API}${CONFIG.depotFlux}/releases?per_page=10`);
    const r = versions.find((v) => !v.draft);
    if (!r) throw new Error("aucune version");
    // Depuis 0.9.6 : une archive par système (Flux-x.y.z-windows.zip, Flux-x.y.z-linux.zip). Avant : une seule.
    const zips = (r.assets || []).filter((a) => a.name.toLowerCase().endsWith(".zip"));
    const de = (sys) => zips.find((a) => a.name.toLowerCase().includes(`-${sys}`));
    const commune = zips.find((a) => !/-(windows|linux)/i.test(a.name));
    const win = de("windows") || commune;
    const lin = de("linux") || commune;
    lier("flux-windows", win ? win.browser_download_url : r.zipball_url);
    lier("flux-linux", lin ? lin.browser_download_url : r.zipball_url);
    const ref = (SYSTEME === "linux" ? lin : win) || win || lin;
    remplir("flux-version", `Version ${libelleVersion(r.tag_name || r.name)} · ${dateFr(r.published_at)}`
      + (ref ? ` · ${taille(ref.size)}` : ""));
    const notes = document.getElementById("flux-notes");
    if (notes && r.body) { notes.textContent = r.body.replace(/```/g, "").trim(); notes.hidden = false; }
  } catch (e) {
    lier("flux-windows", page);
    lier("flux-linux", page);
    remplir("flux-version", "Toutes les versions sur GitHub");
  }
  premierPlanLinux(document.getElementById("flux-windows"), document.getElementById("flux-linux"));
}

async function chargerFluxLite() {
  const lien = document.getElementById("apk-lien");
  if (!lien) return;
  try {
    const v = await json("fluxlite/version.json");
    if (!v.versionCode || !v.apk) throw new Error("pas encore publiée");
    lier("apk", v.apk);
    remplir("apk-version", `Version ${v.versionName}`);
    if (v.notes) { const n = document.getElementById("apk-notes"); n.textContent = v.notes; n.hidden = false; }
    if (v.sha256) { remplir("apk-empreinte", `Empreinte SHA-256 : ${v.sha256}`); }
  } catch (e) {
    remplir("apk-version", "Bientôt disponible");
    lien.textContent = "Pas encore publiée";
  }
}

async function chargerRemote() {
  const win = document.getElementById("remote-windows");
  if (!win) return;
  const lin = document.getElementById("remote-linux");
  try {
    const v = await json("remote/version.json");
    if (!v.version || !(v.windows || {}).url) throw new Error("pas encore publiée");
    lier("remote-windows", v.windows.url);
    lier("remote-linux", v.linux.url);
    remplir("remote-version", `Version ${v.version}` + (v.windows.taille ? ` · ${taille(v.windows.taille)}` : ""));
    if (v.notes) { const n = document.getElementById("remote-notes"); n.textContent = v.notes; n.hidden = false; }
    const src = document.getElementById("remote-sources");
    if (src && (v.sources || {}).url) { src.href = v.sources.url; src.parentElement.hidden = false; }
    premierPlanLinux(win, lin);
  } catch (e) {
    remplir("remote-version", "Bientôt disponible");
  }
}

/* --- page Nouveautés -------------------------------------------------------------------------- */
function versionsDepuisChangelog(texte) {
  // Blocs « Beta Version 0.9.0 alpha » suivis de sections « + Ajouts », « * Bug résolus »…
  const blocs = texte.split(/\n(?=\S[^\n]*\d+\.\d+)/).map((b) => b.trim()).filter(Boolean);
  return blocs.map((b) => {
    const lignes = b.split("\n");
    const titre = lignes.shift().trim();
    const sections = [];
    let courante = null, puce = null;
    for (const brute of lignes) {
      if (!brute.trim()) continue;
      const s = brute.match(/^[+*\-]\s+(.+)$/);
      if (s && !/^\s/.test(brute)) { courante = { titre: s[1], points: [] }; sections.push(courante); puce = null; continue; }
      const p = brute.match(/^\s+-\s+(.+)$/);
      if (p) { if (!courante) { courante = { titre: "", points: [] }; sections.push(courante); } puce = p[1]; courante.points.push(puce); continue; }
      if (courante && courante.points.length) courante.points[courante.points.length - 1] += " " + brute.trim();
    }
    return { titre: libelleVersion(titre), sections };
  });
}

function afficherVersions(conteneur, versions) {
  conteneur.textContent = "";
  for (const v of versions) {
    const a = document.createElement("article");
    const g = document.createElement("div");
    const h = document.createElement("h3");
    h.textContent = v.titre;
    g.appendChild(h);
    if (v.date) { const d = document.createElement("div"); d.className = "date"; d.textContent = v.date; g.appendChild(d); }
    const corps = document.createElement("div");
    for (const s of v.sections) {
      if (s.titre) { const t = document.createElement("h4"); t.textContent = s.titre; corps.appendChild(t); }
      const ul = document.createElement("ul");
      for (const p of s.points) { const li = document.createElement("li"); li.textContent = p; ul.appendChild(li); }
      corps.appendChild(ul);
    }
    a.append(g, corps);
    conteneur.appendChild(a);
  }
}

async function chargerNouveautes() {
  const pc = document.getElementById("versions-flux");
  if (pc) {
    try {
      const r = await fetch(`https://raw.githubusercontent.com/${CONFIG.depotFlux}/HEAD/CHANGELOG.txt`, { cache: "no-cache" });
      if (!r.ok) throw new Error();
      afficherVersions(pc, versionsDepuisChangelog(await r.text()));
    } catch {
      pc.innerHTML = `<p class="discret">Notes de version indisponibles pour l'instant. Consultez-les sur
        <a href="https://github.com/${CONFIG.depotFlux}/blob/HEAD/CHANGELOG.txt">GitHub</a>.</p>`;
    }
  }
  if (!document.getElementById("versions-fluxlite")) return;
  for (const [id, depot, nom] of [["versions-fluxlite", CONFIG.depotFluxLite, "FluxLite"],
                                  ["versions-remote", CONFIG.depotRemote, "Flux Remote"]]) {
    let rel = [];
    try { rel = (await json(`${API}${depot}/releases?per_page=30`)).filter((r) => !r.draft); }
    catch { continue; /* garde le contenu écrit dans la page */ }
    if (!rel.length) continue;
    afficherVersions(document.getElementById(id), rel.map((r) => ({
      titre: `${nom} ${r.tag_name.replace(/^[a-z-]*v/i, "")}`, date: dateFr(r.published_at),
      sections: [{ titre: "", points: (r.body || "Nouvelle version.").split("\n").map((l) => l.replace(/^[-*]\s*/, "").trim()).filter(Boolean) }],
    })));
  }
}

/* onglets (Nouveautés) */
document.querySelectorAll(".onglets").forEach((barre) => {
  const boutons = barre.querySelectorAll("button");
  boutons.forEach((b) => b.addEventListener("click", () => {
    boutons.forEach((x) => {
      const actif = x === b;
      x.setAttribute("aria-selected", String(actif));
      document.getElementById(x.getAttribute("aria-controls")).hidden = !actif;
    });
  }));
});

chargerFlux();
chargerFluxLite();
chargerRemote();
chargerNouveautes();
