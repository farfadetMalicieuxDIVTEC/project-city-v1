// Observateur du village : affiche la carte en direct, les fiches et les conversations.
"use strict";

const T = Rendu.T;
const CROISSANCE_CHAMP = 3 * 144; // ticks, comme dans village/donnees.py
const BESOINS = { faim: "Faim", fatigue: "Fatigue", froid: "Froid", solitude: "Solitude" };
const ICONES_OBJETS = { "blé": "🌾", bois: "🪵", poisson: "🐟", minerai: "🪨", baies: "🫐",
  farine: "🥣", pain: "🍞", "poisson fumé": "🍢", outil: "🔨" };
const ICONES_SAISONS = { printemps: "🌸", "été": "☀️", automne: "🍂", hiver: "❄️" };

// La scène est dessinée dans « monde » (la carte entière), puis la caméra en
// recopie une partie agrandie dans la toile visible.
const toile = document.getElementById("carte");
const ecran = toile.getContext("2d");
const monde = document.createElement("canvas");
const ctx = monde.getContext("2d");
const calque = document.getElementById("calque");
const camera = { x: 24 * 16, y: 23 * 16, zoom: 3, suivre: true };

let carte = null;
let etat = null;
let choisi = null; // id du villageois dont la fiche est ouverte
let survole = null;
let onglet = "villageois";
const affichage = new Map(); // id -> {x, y, regard, enMarche}
const portraits = new Map(); // id -> URL d'image

// --- Utilitaires -----------------------------------------------------------------
function echapper(texte) {
  const div = document.createElement("div");
  div.textContent = texte ?? "";
  return div.innerHTML;
}

function portraitDe(v, echelle = 3) {
  const cle = `${v.id}-${echelle}`;
  if (!portraits.has(cle)) portraits.set(cle, Rendu.portrait(v.apparence, echelle).toDataURL());
  return portraits.get(cle);
}

function humeur(v) {
  const [pire, valeur] = Object.entries(v.besoins).sort((a, b) => b[1] - a[1])[0];
  const cause = { faim: "a faim", fatigue: "est épuisé·e", froid: "a froid", solitude: "se sent seul·e" }[pire];
  if (valeur < 30) return "😊 De bonne humeur";
  if (valeur < 55) return `🙂 Ça va (${cause} un peu)`;
  if (valeur < 80) return `😟 Préoccupé·e : ${cause}`;
  return `😫 Au bout du rouleau : ${cause}`;
}

function obscurite(heure) {
  if (heure < 5 || heure >= 22) return 0.62;
  if (heure < 7) return 0.62 * (7 - heure) / 2;
  if (heure >= 19) return 0.62 * (heure - 19) / 3;
  return 0;
}

// --- Dessin de la scène --------------------------------------------------------------
function dessiner(dt, temps) {
  if (!carte || !etat) return;
  const saison = etat.saison;
  const nuit = obscurite(etat.heure);
  ctx.drawImage(Rendu.fondTerrain(carte, saison), 0, 0);
  ctx.drawImage(Rendu.vaguesEau(carte, saison, Math.floor(temps / 400) % 4), 0, 0);

  for (const [x, y, e, pousse] of etat.ressources.champs) {
    Rendu.dessinerChamp(ctx, x, y, e, pousse, CROISSANCE_CHAMP, temps);
  }

  // Tout ce qui a de la hauteur est trié du haut vers le bas de la carte.
  const elements = [];
  for (const [x, y, stock] of etat.ressources.arbres) {
    elements.push({ y: y * T + 15, dessin: () =>
      ctx.drawImage(Rendu.spriteArbre(saison, stock, Math.floor(Rendu.hasard(x, y, 3) * 3)), x * T - 4, y * T - 13) });
  }
  for (const [x, y, stock] of etat.ressources.buissons) {
    elements.push({ y: y * T + 12, dessin: () => ctx.drawImage(Rendu.spriteBuisson(saison, stock), x * T, y * T + 2) });
  }

  const actifs = new Set(etat.villageois
    .filter((v) => v.action === "fabriquer" && !v.dort)
    .map((v) => `${v.x},${v.y}`));
  const feux = new Set(etat.feux.map(([x, y]) => `${x},${y}`));
  const lumieres = [];
  const proprietaires = new Map(etat.villageois.map((v) => [v.nom, v]));

  for (const b of carte.batiments) {
    const cle = `${b.x},${b.y}`;
    const ox = b.x * T + 8, oy = b.y * T + 16;
    let sprite;
    if (b.type === "maison") {
      const habitant = proprietaires.get(b.proprietaire);
      const chezLui = habitant && habitant.x === b.x && habitant.y === b.y;
      const eclairee = feux.has(cle) || (chezLui && !habitant.dort && nuit > 0);
      sprite = Rendu.spriteMaison(habitant ? habitant.couleur : "#8b3a2f", saison, eclairee);
      if (eclairee) lumieres.push([ox, oy - 8, 34]);
      if (feux.has(cle)) Rendu.emettreFumee(ox + 6, oy - 26);
    } else if (b.type === "four") {
      sprite = Rendu.spriteFour(saison, actifs.has(cle));
      if (actifs.has(cle)) { lumieres.push([ox, oy - 4, 30]); Rendu.emettreFumee(ox + 6, oy - 22); }
    } else if (b.type === "forge") {
      sprite = Rendu.spriteForge(saison, actifs.has(cle));
      if (actifs.has(cle)) { lumieres.push([ox, oy - 4, 30]); Rendu.emettreFumee(ox + 8, oy - 29); }
    } else if (b.type === "moulin") {
      elements.push({ y: oy, dessin: () => {
        ctx.drawImage(Rendu.spriteMoulin(saison), ox - 16, oy - 42);
        Rendu.dessinerAilesMoulin(ctx, ox, oy - 31, temps);
      } });
      continue;
    } else if (b.type === "puits") {
      sprite = Rendu.spritePuits(saison);
    }
    if (sprite) elements.push({ y: oy, dessin: () => ctx.drawImage(sprite, ox - 16, oy - 30) });
  }

  const lissage = Math.min(1, dt * 10);
  for (const v of etat.villageois) {
    let a = affichage.get(v.id);
    if (!a || Math.abs(a.x - v.x) + Math.abs(a.y - v.y) > 4) a = { x: v.x, y: v.y, regard: 0 };
    const dx = v.x - a.x, dy = v.y - a.y;
    a.enMarche = Math.abs(dx) + Math.abs(dy) > 0.05;
    if (Math.abs(dx) > 0.05) a.regard = Math.sign(dx);
    else if (!a.enMarche) a.regard = 0;
    a.x += dx * lissage;
    a.y += dy * lissage;
    affichage.set(v.id, a);
    if (v.dort && v.x === v.maison[0] && v.y === v.maison[1]) continue; // il dort à l'intérieur
    const sx = a.x * T + 8, sy = a.y * T + 16;
    elements.push({ y: sy + 0.5, dessin: () => {
      ctx.fillStyle = "rgba(0,0,0,.28)";
      ctx.beginPath();
      ctx.ellipse(sx, sy - 1, 5, 2, 0, 0, Math.PI * 2);
      ctx.fill();
      if (v.id === choisi || v.id === survole) {
        ctx.strokeStyle = v.id === choisi ? "#ffd60a" : "rgba(255,255,255,.8)";
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.ellipse(sx, sy - 1, 7, 3, 0, 0, Math.PI * 2);
        ctx.stroke();
      }
      const pas = a.enMarche ? 1 + (Math.floor(temps / 140) % 2) : 0;
      ctx.drawImage(Rendu.spritePersonnage(v.apparence, pas, a.regard), Math.round(sx - 6), Math.round(sy - 18));
    } });
    if (nuit > 0 && !v.dort) lumieres.push([sx, sy - 8, 12]);
  }

  elements.sort((a, b) => a.y - b.y);
  for (const e of elements) e.dessin();

  Rendu.meteo(saison, nuit > 0.2, monde.width, monde.height);
  Rendu.dessinerParticules(ctx, dt, temps, monde.width, monde.height);
  if (saison === "automne") { ctx.fillStyle = "rgba(255,140,40,.06)"; ctx.fillRect(0, 0, monde.width, monde.height); }
  Rendu.dessinerNuit(ctx, nuit, lumieres);
  filmer(dt);
  dessinerCalque();
}

// --- Caméra ---------------------------------------------------------------------
function ajusterToile() {
  const r = window.devicePixelRatio || 1;
  const l = Math.round(toile.clientWidth * r), h = Math.round(toile.clientHeight * r);
  if (toile.width !== l || toile.height !== h) { toile.width = l; toile.height = h; }
}

function zoomMin() {
  return Math.max(toile.width / monde.width, toile.height / monde.height);
}

function borner() {
  camera.zoom = Math.min(8, Math.max(zoomMin(), camera.zoom));
  const demiL = toile.width / 2 / camera.zoom, demiH = toile.height / 2 / camera.zoom;
  camera.x = Math.min(monde.width - demiL, Math.max(demiL, camera.x));
  camera.y = Math.min(monde.height - demiH, Math.max(demiH, camera.y));
}

function filmer(dt) {
  ajusterToile();
  const cible = camera.suivre && affichage.get(choisi);
  if (cible) {
    const lissage = Math.min(1, dt * 4);
    camera.x += (cible.x * T + 8 - camera.x) * lissage;
    camera.y += (cible.y * T + 8 - camera.y) * lissage;
  }
  borner();
  const l = toile.width / camera.zoom, h = toile.height / camera.zoom;
  ecran.imageSmoothingEnabled = false;
  ecran.drawImage(monde, camera.x - l / 2, camera.y - h / 2, l, h, 0, 0, toile.width, toile.height);
}

// Position dans la carte (pixels du monde) -> position à l'écran (pixels CSS).
function versEcran(x, y) {
  const r = toile.width / toile.clientWidth;
  return [((x - camera.x) * camera.zoom + toile.width / 2) / r, ((y - camera.y) * camera.zoom + toile.height / 2) / r];
}

function versMonde(e) {
  const rect = toile.getBoundingClientRect();
  const r = toile.width / rect.width;
  return [((e.clientX - rect.left) * r - toile.width / 2) / camera.zoom + camera.x,
    ((e.clientY - rect.top) * r - toile.height / 2) / camera.zoom + camera.y];
}

toile.addEventListener("wheel", (e) => {
  e.preventDefault();
  const [mx, my] = versMonde(e);
  const avant = camera.zoom;
  camera.zoom *= e.deltaY < 0 ? 1.15 : 1 / 1.15;
  borner();
  const f = avant / camera.zoom; // zoomer vers le curseur
  camera.x = mx + (camera.x - mx) * f;
  camera.y = my + (camera.y - my) * f;
}, { passive: false });

let glisser = null;
toile.addEventListener("pointerdown", (e) => { glisser = { x: e.clientX, y: e.clientY, bouge: false }; });
window.addEventListener("pointerup", () => { setTimeout(() => { glisser = null; }, 0); });
window.addEventListener("pointermove", (e) => {
  if (!glisser) return;
  const dx = e.clientX - glisser.x, dy = e.clientY - glisser.y;
  if (!glisser.bouge && Math.hypot(dx, dy) < 4) return;
  glisser.bouge = true;
  camera.suivre = false;
  const r = toile.width / toile.clientWidth;
  camera.x -= dx * r / camera.zoom;
  camera.y -= dy * r / camera.zoom;
  glisser.x = e.clientX;
  glisser.y = e.clientY;
});

// --- Bulles et étiquettes au-dessus de la carte -------------------------------------
// Chaque bulle est un élément gardé d'une image à l'autre : on ne fait que le déplacer,
// sinon son animation d'apparition recommencerait sans cesse.
const elementsCalque = new Map(); // id du villageois -> {el, cle}
function dessinerCalque() {
  const bulles = new Map((etat.bulles || []).map((b) => [b.qui, b]));
  const vus = new Set();
  for (const v of etat.villageois) {
    const a = affichage.get(v.id);
    if (!a || (v.dort && v.x === v.maison[0] && v.y === v.maison[1])) continue;
    const [x, y] = versEcran(a.x * T + 8, a.y * T - 3);
    if (x < -50 || y < -50 || x > toile.clientWidth + 50 || y > toile.clientHeight + 80) continue;
    const bulle = bulles.get(v.id);
    let classe, html;
    if (bulle) {
      classe = `bulle ${bulle.type}`;
      html = bulle.type === "attente" ? "…" : (bulle.type === "parole" ? `<b>${echapper(v.nom)}</b> ` : "") + echapper(bulle.texte);
    } else if (v.id === choisi || v.id === survole) {
      classe = "etiquette";
      html = echapper(v.nom);
    } else continue;
    vus.add(v.id);
    let e = elementsCalque.get(v.id);
    if (!e) { e = { el: document.createElement("div"), cle: "" }; calque.appendChild(e.el); elementsCalque.set(v.id, e); }
    const cle = classe + html;
    if (e.cle !== cle) {
      e.cle = cle;
      e.el.className = classe;
      e.el.innerHTML = html;
      e.el.style.animation = "none"; // relance l'apparition seulement quand le texte change
      void e.el.offsetWidth;
      e.el.style.animation = "";
    }
    const marge = classe.startsWith("bulle") ? Math.min(115, toile.clientWidth / 2) : 30;
    e.el.style.left = `${Math.min(toile.clientWidth - marge, Math.max(marge, x))}px`;
    e.el.style.top = `${y}px`;
  }
  for (const [id, e] of elementsCalque) {
    if (!vus.has(id)) { e.el.remove(); elementsCalque.delete(id); }
  }
}

// --- Panneau ----------------------------------------------------------------------
function barre(besoin, valeur) {
  return `<span class="barre ${besoin}" title="${BESOINS[besoin]} : ${valeur}/100"><i style="width:${valeur}%"></i></span>`;
}

function rendreListe() {
  document.getElementById("liste").innerHTML = etat.villageois.map((v) => `
    <li class="carte-v" data-id="${v.id}">
      <img src="${portraitDe(v)}" alt="">
      <span class="nom">${echapper(v.nom)} <small>${echapper(v.libelle)}, ${v.age} ans</small></span>
      <span class="activite">${v.dort ? "💤 dort" : echapper(v.tache)}${
        v.affaibli.length ? ` · <span class="alerte">affaibli·e</span>` : ""}</span>
      <span class="barres">${Object.keys(BESOINS).map((b) => barre(b, v.besoins[b])).join("")}</span>
    </li>`).join("");
}

function rendreFiche(v) {
  const objets = Object.entries(v.inventaire);
  const souvenirs = v.souvenirs || [];
  const conversations = (etat.conversations || []).filter((c) => c.participants.includes(v.nom)).slice(-3).reverse();
  document.getElementById("fiche").innerHTML = `
    <button class="retour" data-retour>← Tous les villageois</button>
    <div class="entete-fiche">
      <img src="${portraitDe(v, 6)}" alt="Portrait de ${echapper(v.nom)}">
      <div>
        <h2>${echapper(v.nom)}</h2>
        <div class="metier">${echapper(v.libelle)}, ${v.age} ans</div>
        <div class="traits">${v.traits.map((t) => `<span>${echapper(t)}</span>`).join("")}</div>
      </div>
    </div>
    <p class="bio">${echapper(v.bio)}</p>
    <div class="humeur">${humeur(v)}</div>
    <div class="activite">${v.dort ? "💤 Dort" : "▸ " + echapper(v.tache)}</div>

    <div class="fiche-section">
      <h3>Ce qu'il·elle pense</h3>
      ${v.pensee ? `<div class="pensee">« ${echapper(v.pensee)} »</div>` : `<p class="vide">${
        etat.ia && etat.ia.actif ? "Pas encore de pensée aujourd'hui." : "Le cerveau IA n'est pas branché."}</p>`}
      ${v.plan ? `<p><b>Plan du jour :</b> ${echapper(v.plan)}</p>` : ""}
    </div>

    <div class="fiche-section">
      <h3>Besoins</h3>
      ${Object.entries(BESOINS).map(([b, nom]) =>
        `<div class="besoin"><span>${nom}</span>${barre(b, v.besoins[b])}<span>${v.besoins[b]}</span></div>`).join("")}
    </div>

    <div class="fiche-section">
      <h3>Sac</h3>
      <div class="sac">${objets.length ? objets.map(([o, n]) =>
        `<span class="objet">${ICONES_OBJETS[o] || "•"} ${n} ${echapper(o)}</span>`).join("") : `<span class="vide">Vide</span>`}
        ${v.outil ? `<span class="objet">🔨 outil en main (${v.outil} usages)</span>` : ""}</div>
    </div>

    <div class="fiche-section">
      <h3>Relations</h3>
      ${rendreRelations(v)}
    </div>

    <div class="fiche-section">
      <h3>Souvenirs récents</h3>
      ${souvenirs.length ? `<ul class="souvenirs">${souvenirs.slice(-6).reverse().map((s) =>
        `<li>${echapper(s.texte)}</li>`).join("")}</ul>` : `<p class="vide">Rien de marquant pour l'instant.</p>`}
    </div>

    <div class="fiche-section">
      <h3>Conversations</h3>
      ${conversations.length ? conversations.map(rendreDialogue).join("") : `<p class="vide">Aucune pour l'instant.</p>`}
    </div>`;
}

function rendreRelations(v) {
  const liens = Object.entries(v.relations || {}).sort((a, b) => b[1].confiance - a[1].confiance);
  if (!liens.length) return `<p class="vide">Ne connaît encore personne de près.</p>`;
  return `<ul class="relations">${liens.map(([nom, r]) => {
    const niveau = r.confiance >= 8 ? "💛 confiance" : r.confiance >= 3 ? "🙂 s'entendent bien" : "👋 se connaissent";
    return `<li><b>${echapper(nom)}</b> <span>${niveau}</span>
      <small>${r.conversations} conversation${r.conversations > 1 ? "s" : ""} · ${r.echanges} échange${r.echanges > 1 ? "s" : ""}</small></li>`;
  }).join("")}</ul>`;
}

function rendreMarche() {
  const echanges = etat.echanges || [];
  if (!echanges.length) return "";
  const compte = {};
  for (const e of echanges) {
    for (const [o, n] of [e.donne, e.recoit].filter(Boolean)) compte[o] = (compte[o] || 0) + n;
  }
  const populaires = Object.entries(compte).sort((a, b) => b[1] - a[1]).slice(0, 4)
    .map(([o, n]) => `${ICONES_OBJETS[o] || "•"} ${echapper(o)} (${n})`).join(" · ");
  const derniers = echanges.slice(-5).reverse().map((e) => `<li><time>J${e.jour} ${e.horloge}</time>
    <b>${echapper(e.donneur)}</b> → <b>${echapper(e.autre)}</b> :
    ${e.donne[1]} ${ICONES_OBJETS[e.donne[0]] || ""} ${echapper(e.donne[0])}
    ${e.recoit ? `contre ${e.recoit[1]} ${ICONES_OBJETS[e.recoit[0]] || ""} ${echapper(e.recoit[0])}` : "<i>(cadeau)</i>"}</li>`).join("");
  return `<div class="marche"><h3>🤝 Marché : ${echanges.length} échange${echanges.length > 1 ? "s" : ""}</h3>
    <p>Le plus échangé : ${populaires}</p><ul>${derniers}</ul></div>`;
}

function rendreDialogue(c) {
  const parNom = new Map(etat.villageois.map((v) => [v.nom, v]));
  return `<div class="dialogue">
    <header>${c.participants.map(echapper).join(" & ")} · jour ${c.jour}, ${c.horloge}</header>
    ${c.repliques.map((r) => {
      const v = parNom.get(r.qui);
      return `<div class="replique">${v ? `<img src="${portraitDe(v)}" alt="">` : "<span></span>"}
        <p><b>${echapper(r.qui)}</b>${echapper(r.texte)}</p></div>`;
    }).join("")}
    ${c.echange ? `<p class="issue ${c.echange.startsWith("pas") ? "rate" : ""}">${
      c.echange.startsWith("pas") ? "✋" : "🤝"} ${echapper(c.echange)}</p>` : ""}
  </div>`;
}

function rendrePanneau() {
  document.getElementById("jour").textContent = `Jour ${etat.jour}`;
  document.getElementById("saison").textContent = etat.saison;
  document.getElementById("icone-saison").textContent = ICONES_SAISONS[etat.saison] || "";
  document.getElementById("heure").textContent = etat.horloge;
  document.querySelectorAll("#vitesses button").forEach((b) =>
    b.classList.toggle("actif", Number(b.dataset.vitesse) === etat.vitesse));

  const ia = document.getElementById("ia");
  if (etat.ia && etat.ia.actif) {
    ia.textContent = `🧠 IA : ${etat.ia.modele}${etat.ia.en_attente ? ` · ${etat.ia.en_attente} en réflexion` : ""}`;
    ia.classList.remove("hors-ligne");
  } else {
    ia.textContent = etat.ia && etat.ia.raison ? `🧠 IA éteinte : ${etat.ia.raison}` : "🧠 IA éteinte";
    ia.classList.add("hors-ligne");
  }

  const fiche = document.getElementById("fiche");
  const v = etat.villageois.find((x) => x.id === choisi);
  fiche.hidden = !v;
  document.getElementById("liste").hidden = !!v;
  if (v) rendreFiche(v); else rendreListe();

  const conversations = etat.conversations || [];
  document.getElementById("nb-conv").textContent = conversations.length || "";
  document.getElementById("conversations").innerHTML = rendreMarche() + (conversations.length
    ? conversations.slice().reverse().map((c) => `<li>${rendreDialogue(c)}</li>`).join("")
    : `<p class="vide">Personne n'a encore parlé. ${etat.ia && etat.ia.actif
      ? "Les conversations apparaîtront ici quand deux villageois se croiseront."
      : "Il faut le cerveau IA (Ollama) pour que les villageois se parlent."}</p>`);

  document.getElementById("journal").innerHTML = etat.evenements.slice(-60).reverse().map((e) =>
    `<li class="${e.type}"><time>J${e.jour} ${e.horloge}</time>${echapper(e.texte)}</li>`).join("");
}

// --- Interactions ---------------------------------------------------------------
function choisir(id) {
  choisi = choisi === id ? null : id;
  camera.suivre = true;
  if (choisi !== null) changerOnglet("villageois");
  if (etat) rendrePanneau();
}

function changerOnglet(nom) {
  onglet = nom;
  document.querySelectorAll("#onglets button").forEach((b) => b.classList.toggle("actif", b.dataset.onglet === nom));
  for (const n of ["villageois", "conversations", "journal"]) {
    document.getElementById(`panneau-${n}`).hidden = n !== nom;
  }
}

document.getElementById("onglets").addEventListener("click", (e) => {
  const b = e.target.closest("[data-onglet]");
  if (b) changerOnglet(b.dataset.onglet);
});

// pointerdown plutôt que click : le panneau est redessiné plusieurs fois par seconde.
document.getElementById("panneau-villageois").addEventListener("pointerdown", (e) => {
  if (e.target.closest("[data-retour]")) return choisir(choisi);
  const li = e.target.closest("[data-id]");
  if (li) choisir(Number(li.dataset.id));
});

function villageoisSous(e) {
  if (!etat) return null;
  const [x, y] = versMonde(e);
  let meilleur = null, distance = 10;
  for (const v of etat.villageois) {
    const a = affichage.get(v.id);
    if (!a) continue;
    const d = Math.hypot(a.x * T + 8 - x, a.y * T + 8 - y);
    if (d < distance) { meilleur = v; distance = d; }
  }
  return meilleur;
}

toile.addEventListener("click", (e) => {
  if (glisser && glisser.bouge) return; // c'était un glissé, pas un clic
  const v = villageoisSous(e);
  if (v) choisir(v.id);
});
toile.addEventListener("mousemove", (e) => {
  const v = villageoisSous(e);
  survole = v ? v.id : null;
});
toile.addEventListener("mouseleave", () => { survole = null; });

document.getElementById("vitesses").addEventListener("click", async (e) => {
  const bouton = e.target.closest("button");
  if (!bouton) return;
  await fetch("/vitesse", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ vitesse: Number(bouton.dataset.vitesse) }),
  });
});

// --- Démarrage ------------------------------------------------------------------
async function demarrer() {
  carte = await (await fetch("/carte")).json();
  monde.width = carte.largeur * T;
  monde.height = carte.hauteur * T;
  ctx.imageSmoothingEnabled = false;
  ajusterToile();

  const connexion = document.getElementById("connexion");
  const flux = new EventSource("/flux");
  let dernierPanneau = 0;
  flux.onopen = () => { connexion.textContent = "● en direct"; connexion.classList.remove("hors-ligne"); };
  flux.onerror = () => { connexion.textContent = "connexion perdue…"; connexion.classList.add("hors-ligne"); };
  flux.onmessage = (m) => {
    etat = JSON.parse(m.data);
    const maintenant = performance.now();
    if (maintenant - dernierPanneau > 250) { // le panneau n'a pas besoin de 10 images par seconde
      dernierPanneau = maintenant;
      rendrePanneau();
    }
  };

  let avant = performance.now();
  const boucle = (maintenant) => {
    dessiner(Math.min(0.1, (maintenant - avant) / 1000), maintenant);
    avant = maintenant;
    requestAnimationFrame(boucle);
  };
  requestAnimationFrame(boucle);
}

demarrer();
