// Observateur du village : dessine la carte et suit les villageois en direct.
"use strict";

const CASE = 16;
const CROISSANCE_CHAMP = 3 * 144; // ticks, comme dans village/donnees.py
const COULEURS_TERRAIN = {
  h: "#8cbf6a", f: "#6a9f55", e: "#4a90c2", p: "#a47148", c: "#8b6b4a",
  r: "#a3a3a3", b: "#8cbf6a", s: "#dccb9f", l: "#cdb894",
};
const ICONES_BATIMENTS = { maison: "🏠", four: "🍞", forge: "⚒️", moulin: "🌾", puits: "🪣" };
const BESOINS = ["faim", "fatigue", "froid", "solitude"];

const toile = document.getElementById("carte");
const ctx = toile.getContext("2d");
const fondTerrain = document.createElement("canvas");

let carte = null;
let etat = null;
let choisi = null; // id du villageois suivi
const positions = new Map(); // id -> {x, y} affichées (lissées)

// --- Utilitaires -------------------------------------------------------------
function echapper(texte) {
  const div = document.createElement("div");
  div.textContent = texte;
  return div.innerHTML;
}

function melanger(a, b, t) {
  const pa = a.match(/\w\w/g).map((h) => parseInt(h, 16));
  const pb = b.match(/\w\w/g).map((h) => parseInt(h, 16));
  return `rgb(${pa.map((v, i) => Math.round(v + (pb[i] - v) * t)).join(",")})`;
}

// --- Carte fixe --------------------------------------------------------------
function dessinerFond() {
  fondTerrain.width = carte.largeur * CASE;
  fondTerrain.height = carte.hauteur * CASE;
  const c = fondTerrain.getContext("2d");
  carte.terrain.forEach((ligne, y) => {
    [...ligne].forEach((code, x) => {
      c.fillStyle = COULEURS_TERRAIN[code] || "#000";
      c.fillRect(x * CASE, y * CASE, CASE, CASE);
      if (code === "e") { // reflets sur l'eau
        c.fillStyle = "rgba(255,255,255,.18)";
        c.fillRect(x * CASE + 3, y * CASE + ((x + y) % 3) * 4 + 2, 6, 1);
      }
      if (code === "p") { // planches du pont
        c.fillStyle = "rgba(0,0,0,.2)";
        for (let i = 3; i < CASE; i += 4) c.fillRect(x * CASE, y * CASE + i, CASE, 1);
      }
      if (code === "r") { // cailloux
        c.fillStyle = "#8a8a8a";
        c.fillRect(x * CASE + 3, y * CASE + 4, 4, 3);
        c.fillRect(x * CASE + 9, y * CASE + 10, 4, 3);
      }
    });
  });
}

// --- Dessin à chaque image ---------------------------------------------------
function dessiner(dt) {
  if (!carte) return;
  ctx.drawImage(fondTerrain, 0, 0);
  if (etat) {
    dessinerRessources(etat.ressources);
    dessinerBatiments();
    dessinerFeux(etat.feux);
    dessinerVillageois(dt);
    dessinerAmbiance();
  }
}

function dessinerRessources(r) {
  for (const [x, y, etatChamp, pousse] of r.champs) {
    let couleur = "#8b6b4a";
    if (etatChamp === 1) couleur = melanger("8b6b4a", "a7c957", Math.min(1, pousse / CROISSANCE_CHAMP));
    if (etatChamp === 2) couleur = "#e9c46a";
    ctx.fillStyle = couleur;
    ctx.fillRect(x * CASE + 1, y * CASE + 1, CASE - 2, CASE - 2);
    ctx.fillStyle = "rgba(0,0,0,.12)";
    for (let i = 3; i < CASE; i += 4) ctx.fillRect(x * CASE + 1, y * CASE + i, CASE - 2, 1);
  }
  for (const [x, y, stock] of r.arbres) {
    const cx = x * CASE + CASE / 2, cy = y * CASE + CASE / 2;
    if (stock === 0) {
      ctx.fillStyle = "#7a5230";
      ctx.fillRect(cx - 2, cy - 1, 4, 4);
      continue;
    }
    ctx.fillStyle = "#2f5d34";
    ctx.beginPath();
    ctx.arc(cx, cy, 3 + stock * 1.2, 0, Math.PI * 2);
    ctx.fill();
  }
  for (const [x, y, stock] of r.buissons) {
    const cx = x * CASE + CASE / 2, cy = y * CASE + CASE / 2;
    ctx.fillStyle = "#4f8a3c";
    ctx.beginPath();
    ctx.arc(cx, cy, 6, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "#c1121f";
    for (let i = 0; i < stock; i++) {
      ctx.beginPath();
      ctx.arc(cx - 3 + (i % 2) * 6, cy - 2 + Math.floor(i / 2) * 4, 1.6, 0, Math.PI * 2);
      ctx.fill();
    }
  }
}

function dessinerBatiments() {
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  for (const b of carte.batiments) {
    const cx = b.x * CASE + CASE / 2, cy = b.y * CASE + CASE / 2;
    ctx.fillStyle = "rgba(255,250,241,.85)";
    ctx.fillRect(b.x * CASE - 2, b.y * CASE - 2, CASE + 4, CASE + 4);
    ctx.font = "15px 'Segoe UI Emoji', sans-serif";
    ctx.fillText(ICONES_BATIMENTS[b.type] || "?", cx, cy + 1);
    const legende = b.type === "maison" ? b.proprietaire : b.type;
    if (legende) {
      ctx.font = "9px 'Segoe UI', sans-serif";
      ctx.fillStyle = "#3b3024";
      ctx.fillText(legende, cx, cy + 15);
    }
  }
}

function dessinerFeux(feux) {
  const t = performance.now() / 200;
  for (const [x, y] of feux) {
    const cx = x * CASE + CASE / 2, cy = y * CASE - 4;
    ctx.fillStyle = `rgba(255,140,0,${0.35 + 0.15 * Math.sin(t + x)})`;
    ctx.beginPath();
    ctx.arc(cx, cy, 5, 0, Math.PI * 2);
    ctx.fill();
  }
}

function dessinerVillageois(dt) {
  const lissage = Math.min(1, dt * 12);
  for (const v of etat.villageois) {
    let p = positions.get(v.id);
    if (!p || Math.abs(p.x - v.x) + Math.abs(p.y - v.y) > 3) p = { x: v.x, y: v.y };
    p.x += (v.x - p.x) * lissage;
    p.y += (v.y - p.y) * lissage;
    positions.set(v.id, p);

    const cx = p.x * CASE + CASE / 2, cy = p.y * CASE + CASE / 2;
    if (v.id === choisi) {
      ctx.strokeStyle = "#ffd60a";
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.arc(cx, cy, 12, 0, Math.PI * 2);
      ctx.stroke();
    }
    ctx.fillStyle = v.couleur;
    ctx.strokeStyle = "white";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.arc(cx, cy, 8.5, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = "white";
    ctx.font = "bold 10px 'Segoe UI', sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(v.nom[0], cx, cy + 0.5);

    const icone = v.dort ? "💤" : v.affaibli.length ? "❗" : v.action === "manger" ? "🍽️" : "";
    if (icone) {
      ctx.font = "11px 'Segoe UI Emoji', sans-serif";
      ctx.fillText(icone, cx + 10, cy - 10);
    }
  }
}

function obscurite(heure) {
  if (heure < 5 || heure >= 22) return 0.5;
  if (heure < 7) return 0.5 * (7 - heure) / 2;
  if (heure >= 19) return 0.5 * (heure - 19) / 3;
  return 0;
}

function dessinerAmbiance() {
  const voile = { hiver: "rgba(235,245,255,.22)", automne: "rgba(210,130,50,.08)" }[etat.saison];
  if (voile) {
    ctx.fillStyle = voile;
    ctx.fillRect(0, 0, toile.width, toile.height);
  }
  const nuit = obscurite(etat.heure);
  if (nuit > 0) {
    ctx.fillStyle = `rgba(12,20,60,${nuit})`;
    ctx.fillRect(0, 0, toile.width, toile.height);
  }
}

// --- Panneau -----------------------------------------------------------------
function barres(besoins) {
  return BESOINS.map((b) =>
    `<span class="barre ${b}" title="${b} : ${besoins[b]}"><i style="width:${besoins[b]}%"></i></span>`
  ).join("");
}

function mettreAJourPanneau() {
  document.getElementById("jour").textContent = `Jour ${etat.jour}`;
  document.getElementById("saison").textContent = etat.saison;
  document.getElementById("heure").textContent = etat.horloge;
  document.querySelectorAll("#vitesses button").forEach((b) =>
    b.classList.toggle("actif", Number(b.dataset.vitesse) === etat.vitesse));

  document.getElementById("liste").innerHTML = etat.villageois.map((v) => `
    <li class="carte-v ${v.id === choisi ? "choisi" : ""}" data-id="${v.id}">
      <span class="pastille" style="background:${v.couleur}"></span>
      <span class="nom">${echapper(v.nom)} <small>${echapper(v.libelle)}</small></span>
      <span class="tache">${v.dort ? "💤 dort" : echapper(v.tache)}${
        v.affaibli.length ? ` <span class="alerte">· affaibli·e (${v.affaibli.join(", ")})</span>` : ""}</span>
      <span class="barres">${barres(v.besoins)}</span>
    </li>`).join("");

  const detail = document.getElementById("detail");
  const v = etat.villageois.find((x) => x.id === choisi);
  if (!v) {
    detail.hidden = true;
  } else {
    detail.hidden = false;
    const objets = Object.entries(v.inventaire);
    detail.innerHTML = `
      <h3>${echapper(v.nom)} <small>(${echapper(v.libelle)})</small></h3>
      <table>${BESOINS.map((b) => `<tr><td>${b}</td><td>${v.besoins[b]} / 100</td></tr>`).join("")}</table>
      <h3 style="margin-top:8px">Sac</h3>
      <table>${objets.length ? objets.map(([o, n]) => `<tr><td>${echapper(o)}</td><td>${n}</td></tr>`).join("")
        : "<tr><td>vide</td><td></td></tr>"}
      ${v.outil ? `<tr><td>outil en main</td><td>${v.outil} usages</td></tr>` : ""}</table>
      <div class="legende"><span><b style="background:var(--faim)"></b>faim</span>
        <span><b style="background:var(--fatigue)"></b>fatigue</span>
        <span><b style="background:var(--froid)"></b>froid</span>
        <span><b style="background:var(--solitude)"></b>solitude</span></div>`;
  }

  const nomChoisi = v ? v.nom : null;
  document.getElementById("filtre").textContent = nomChoisi ? `— ${nomChoisi}` : "";
  const evenements = etat.evenements
    .filter((e) => !nomChoisi || e.qui === nomChoisi || e.qui === null)
    .slice(-25).reverse();
  document.getElementById("journal").innerHTML = evenements.map((e) =>
    `<li class="${e.type}"><time>J${e.jour} ${e.horloge}</time>${echapper(e.texte)}</li>`).join("");
}

// --- Interactions ------------------------------------------------------------
function choisir(id) {
  choisi = choisi === id ? null : id;
  if (etat) mettreAJourPanneau();
}

// pointerdown plutôt que click : la liste est redessinée 10 fois par seconde.
document.getElementById("liste").addEventListener("pointerdown", (e) => {
  const li = e.target.closest("[data-id]");
  if (li) choisir(Number(li.dataset.id));
});

toile.addEventListener("click", (e) => {
  if (!etat) return;
  const r = toile.getBoundingClientRect();
  const x = (e.clientX - r.left) * (toile.width / r.width) / CASE;
  const y = (e.clientY - r.top) * (toile.height / r.height) / CASE;
  let meilleur = null, distance = 1.2;
  for (const v of etat.villageois) {
    const p = positions.get(v.id) || v;
    const d = Math.hypot(p.x + 0.5 - x, p.y + 0.5 - y);
    if (d < distance) { meilleur = v; distance = d; }
  }
  if (meilleur) choisir(meilleur.id);
});

document.getElementById("vitesses").addEventListener("click", async (e) => {
  const bouton = e.target.closest("button");
  if (!bouton) return;
  await fetch("/vitesse", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ vitesse: Number(bouton.dataset.vitesse) }),
  });
});

// --- Démarrage ---------------------------------------------------------------
async function demarrer() {
  carte = await (await fetch("/carte")).json();
  toile.width = carte.largeur * CASE;
  toile.height = carte.hauteur * CASE;
  dessinerFond();

  const flux = new EventSource("/flux");
  const connexion = document.getElementById("connexion");
  flux.onopen = () => { connexion.textContent = "en direct"; connexion.classList.remove("hors-ligne"); };
  flux.onerror = () => { connexion.textContent = "connexion perdue…"; connexion.classList.add("hors-ligne"); };
  flux.onmessage = (m) => {
    etat = JSON.parse(m.data);
    mettreAJourPanneau();
  };

  let avant = performance.now();
  const boucle = (maintenant) => {
    dessiner((maintenant - avant) / 1000);
    avant = maintenant;
    requestAnimationFrame(boucle);
  };
  requestAnimationFrame(boucle);
}

demarrer();
