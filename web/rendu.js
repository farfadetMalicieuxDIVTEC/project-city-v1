// Rendu en pixel art du village : terrain, nature, bâtiments, personnages, lumière.
// Tout est dessiné par le code (aucune image externe) et mis en cache.
"use strict";

const Rendu = (() => {
  const T = 16; // taille d'une case en pixels

  // --- Outils ------------------------------------------------------------------
  function hasard(x, y, graine = 0) {
    let h = (x * 374761393 + y * 668265263 + graine * 2147483647) | 0;
    h = Math.imul(h ^ (h >>> 13), 1274126177);
    return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
  }

  function toile(l, h) {
    const c = document.createElement("canvas");
    c.width = l;
    c.height = h;
    const ctx = c.getContext("2d");
    ctx.imageSmoothingEnabled = false;
    return [c, ctx];
  }

  function px(ctx, x, y, couleur, l = 1, h = 1) {
    ctx.fillStyle = couleur;
    ctx.fillRect(x, y, l, h);
  }

  function nuancer(hex, f) {
    const n = parseInt(hex.slice(1), 16);
    const c = [(n >> 16) & 255, (n >> 8) & 255, n & 255].map((v) =>
      Math.max(0, Math.min(255, Math.round(f >= 0 ? v + (255 - v) * f : v * (1 + f)))));
    return `rgb(${c.join(",")})`;
  }

  const cache = new Map();
  function enCache(cle, fabriquer) {
    if (!cache.has(cle)) cache.set(cle, fabriquer());
    return cache.get(cle);
  }

  // --- Palettes par saison -----------------------------------------------------
  const PALETTES = {
    printemps: { herbe: ["#64ad4c", "#72bd58", "#55983f"], sol: "#4e8a3a", fleurs: ["#fff4f8", "#ffd84d", "#f59ac0", "#b9a0ff"],
      feuilles: ["#2f7d32", "#45a249", "#6cc06f"], fleurArbre: "#f7b6cf" },
    été: { herbe: ["#6aa84f", "#79b95a", "#5a9842"], sol: "#4b8338", fleurs: ["#fff7e0", "#ffcc33", "#ff8a65"],
      feuilles: ["#2d6a30", "#3d8b40", "#5ba85d"] },
    automne: { herbe: ["#a3a552", "#b4b35e", "#8f9145"], sol: "#7d7a3c", fleurs: ["#e0a040"],
      feuilles: ["#a8461f", "#d27a2c", "#eeb04a"] },
    hiver: { herbe: ["#eef3f6", "#e3eaef", "#d3dde4"], sol: "#d0dae1", fleurs: [],
      feuilles: ["#3f5f4c", "#57785f", "#f4f8fb"] },
  };

  // --- Terrain fixe (une image par saison) --------------------------------------
  function fondTerrain(carte, saison) {
    return enCache(`fond-${saison}`, () => {
      const [c, ctx] = toile(carte.largeur * T, carte.hauteur * T);
      const p = PALETTES[saison];
      const code = (x, y) => (carte.terrain[y] || "")[x];
      for (let y = 0; y < carte.hauteur; y++) {
        for (let x = 0; x < carte.largeur; x++) {
          dessinerCase(ctx, code(x, y), x, y, p, saison, code);
        }
      }
      return c;
    });
  }

  function dessinerHerbe(ctx, ox, oy, x, y, p, saison, sol = false) {
    px(ctx, ox, oy, sol ? p.sol : p.herbe[0], T, T);
    for (let i = 0; i < 10; i++) {
      const r = hasard(x, y, i);
      px(ctx, ox + Math.floor(r * 16), oy + Math.floor(hasard(y, x, i + 7) * 16),
        p.herbe[1 + (i % 2)]);
    }
    if (saison === "hiver") {
      if (hasard(x, y, 50) < 0.3) px(ctx, ox + 5, oy + 9, "#7d9a6a", 1, 2);
      return;
    }
    for (let i = 0; i < 2; i++) { // touffes
      const tx = ox + Math.floor(hasard(x, y, 20 + i) * 14) + 1;
      const ty = oy + Math.floor(hasard(x, y, 30 + i) * 12) + 2;
      px(ctx, tx, ty, p.herbe[2], 1, 2);
      px(ctx, tx + 1, ty + 1, p.herbe[2]);
    }
    if (!sol && p.fleurs.length && hasard(x, y, 99) < 0.12) {
      const fx = ox + 3 + Math.floor(hasard(x, y, 98) * 10), fy = oy + 3 + Math.floor(hasard(x, y, 97) * 10);
      const couleur = p.fleurs[Math.floor(hasard(x, y, 96) * p.fleurs.length)];
      px(ctx, fx, fy, couleur);
      px(ctx, fx - 1, fy, couleur);
      px(ctx, fx + 1, fy, couleur);
      px(ctx, fx, fy - 1, couleur);
      px(ctx, fx, fy + 1, couleur);
      px(ctx, fx, fy, "#ffe066");
    }
  }

  function dessinerCase(ctx, code, x, y, p, saison, voisin) {
    const ox = x * T, oy = y * T;
    const hiver = saison === "hiver";
    switch (code) {
      case "h": case "b":
        dessinerHerbe(ctx, ox, oy, x, y, p, saison);
        break;
      case "f":
        dessinerHerbe(ctx, ox, oy, x, y, p, saison, true);
        if (!hiver && hasard(x, y, 5) < 0.5) px(ctx, ox + 4, oy + 12, p.feuilles[2], 2, 1);
        break;
      case "s": case "l": {
        const pave = code === "l";
        const base = hiver ? "#d8d2c6" : pave ? "#b9a58a" : "#c9a66b";
        px(ctx, ox, oy, base, T, T);
        if (pave) {
          for (let py = 0; py < T; py += 4) {
            const decal = (py / 4) % 2 ? 2 : 0;
            for (let pxx = -decal; pxx < T; pxx += 5) {
              px(ctx, ox + Math.max(0, pxx), oy + py, hiver ? "#c4bdb0" : "#a08b70", 1, 4);
              px(ctx, ox + Math.max(0, pxx + 1), oy + py, hiver ? "#e6e1d8" : "#cbb89c", 3, 1);
            }
            px(ctx, ox, oy + py + 3, hiver ? "#c4bdb0" : "#9a8569", T, 1);
          }
        } else {
          for (let i = 0; i < 8; i++) {
            px(ctx, ox + Math.floor(hasard(x, y, i + 40) * 15), oy + Math.floor(hasard(x, y, i + 60) * 15),
              hasard(x, y, i) < 0.5 ? (hiver ? "#c8c1b3" : "#b8925a") : (hiver ? "#eee9e0" : "#dcbd85"));
          }
          // Bords : l'herbe déborde sur le chemin.
          const herbe = (c) => "hfbc".includes(c || "-");
          const bord = hiver ? "#d3dde4" : p.herbe[2];
          if (herbe(voisin(x, y - 1))) for (let i = 0; i < T; i += 2) px(ctx, ox + i, oy, bord, 1, 1 + (i % 4 === 0));
          if (herbe(voisin(x, y + 1))) for (let i = 1; i < T; i += 2) px(ctx, ox + i, oy + T - 1, bord);
          if (herbe(voisin(x - 1, y))) for (let i = 0; i < T; i += 2) px(ctx, ox, oy + i, bord, 1 + (i % 4 === 0), 1);
          if (herbe(voisin(x + 1, y))) for (let i = 1; i < T; i += 2) px(ctx, ox + T - 1, oy + i, bord);
        }
        break;
      }
      case "e": case "p": {
        px(ctx, ox, oy, hiver ? "#5d8fbd" : "#2f6fa3", T, T);
        px(ctx, ox, oy + 6, hiver ? "#6a9bc6" : "#3579ae", T, 4);
        const terre = (c) => c && c !== "e" && c !== "p";
        const ecume = hiver ? "#e8f2fa" : "#9fd0ee";
        if (terre(voisin(x - 1, y))) px(ctx, ox, oy, ecume, 1, T);
        if (terre(voisin(x + 1, y))) px(ctx, ox + T - 1, oy, ecume, 1, T);
        if (code === "p") {
          px(ctx, ox, oy + 2, "#5e3d1f", T, 12);
          px(ctx, ox, oy + 3, "#a4733f", T, 10);
          for (let i = 1; i < T; i += 3) px(ctx, ox + i, oy + 3, "#83582d", 1, 10);
          px(ctx, ox, oy + 2, "#4a2f17", T, 1);
          px(ctx, ox, oy + 13, "#4a2f17", T, 1);
          if (hiver) px(ctx, ox, oy + 3, "#f4f8fb", T, 2);
        }
        break;
      }
      case "r":
        px(ctx, ox, oy, hiver ? "#b9c0c6" : "#8f8b86", T, T);
        for (let i = 0; i < 12; i++) {
          px(ctx, ox + Math.floor(hasard(x, y, i + 3) * 15), oy + Math.floor(hasard(x, y, i + 9) * 15),
            i % 2 ? "#7b7771" : "#a6a29c");
        }
        if (hasard(x, y, 77) < 0.45) { // rocher
          const rx = ox + 3 + Math.floor(hasard(x, y, 78) * 6), ry = oy + 4 + Math.floor(hasard(x, y, 79) * 6);
          px(ctx, rx, ry + 1, "#6e6a65", 7, 4);
          px(ctx, rx + 1, ry, "#9a958f", 5, 3);
          px(ctx, rx + 1, ry, "#b5b0aa", 2, 1);
          if (hiver) px(ctx, rx + 1, ry, "#f4f8fb", 5, 1);
        }
        break;
      case "c":
        px(ctx, ox, oy, "#7a5235", T, T);
        for (let i = 1; i < T; i += 4) px(ctx, ox, oy + i, "#64412a", T, 1);
        for (let i = 3; i < T; i += 4) px(ctx, ox, oy + i, "#8a6243", T, 1);
        if (hiver) for (let i = 0; i < 14; i++) px(ctx, ox + Math.floor(hasard(x, y, i) * 15), oy + Math.floor(hasard(y, x, i) * 15), "#eef3f6", 2, 1);
        break;
      default:
        px(ctx, ox, oy, "#000", T, T);
    }
  }

  // --- Eau animée --------------------------------------------------------------
  function vaguesEau(carte, saison, image) {
    return enCache(`eau-${saison}-${image}`, () => {
      const [c, ctx] = toile(carte.largeur * T, carte.hauteur * T);
      const clair = saison === "hiver" ? "rgba(255,255,255,.55)" : "rgba(190,230,255,.55)";
      carte.terrain.forEach((ligne, y) => [...ligne].forEach((code, x) => {
        if (code !== "e") return;
        for (let i = 0; i < 3; i++) {
          const yy = (Math.floor(hasard(x, y, i) * 12) + image * 2 + i * 5) % 15;
          const xx = Math.floor(hasard(y, x, i) * 10);
          px(ctx, x * T + xx, y * T + yy, clair, 4, 1);
        }
      }));
      return c;
    });
  }

  // --- Arbres, buissons, cultures -----------------------------------------------
  function spriteArbre(saison, stock, variante) {
    return enCache(`arbre-${saison}-${stock}-${variante}`, () => {
      const [c, ctx] = toile(24, 30);
      const f = PALETTES[saison].feuilles;
      ctx.fillStyle = "rgba(0,0,0,.22)";
      ctx.beginPath();
      ctx.ellipse(12, 27, 7, 2.5, 0, 0, Math.PI * 2);
      ctx.fill();
      if (stock === 0) { // souche
        px(ctx, 9, 23, "#6b4423", 6, 4);
        px(ctx, 9, 23, "#a37a4c", 6, 1);
        px(ctx, 11, 23, "#c79a62", 2, 1);
        return c;
      }
      px(ctx, 10, 18, "#6b4423", 4, 9);
      px(ctx, 13, 18, "#4e3019", 1, 9);
      const r = 4 + stock * 1.5, cx = 12, cy = 26 - 8 - r * 0.7;
      for (let dy = -Math.ceil(r); dy <= r; dy++) {
        for (let dx = -Math.ceil(r); dx <= r; dx++) {
          const bosse = Math.sin((dx + variante * 3) * 1.3) * 0.8 + Math.cos(dy * 1.7 + variante) * 0.6;
          if (dx * dx + dy * dy > (r + bosse) * (r + bosse)) continue;
          let couleur = f[1];
          if (dx + dy < -r * 0.5) couleur = f[2];
          else if (dx + dy > r * 0.45) couleur = f[0];
          if (saison === "automne" && hasard(dx, dy, variante) < 0.15) couleur = "#9c2f1f";
          if (saison === "hiver" && dy < -r * 0.15) couleur = "#f4f8fb";
          if (hasard(dx + 50, dy, variante) < 0.07) couleur = f[0];
          px(ctx, cx + dx, Math.round(cy + dy), couleur);
        }
      }
      if (saison === "printemps" && variante === 0) {
        for (let i = 0; i < 6; i++) px(ctx, cx - 4 + Math.floor(hasard(i, 1) * 9), Math.round(cy - 3 + hasard(i, 2) * 7), PALETTES.printemps.fleurArbre);
      }
      return c;
    });
  }

  function spriteBuisson(saison, baies) {
    return enCache(`buisson-${saison}-${baies}`, () => {
      const [c, ctx] = toile(16, 14);
      const f = PALETTES[saison].feuilles;
      ctx.fillStyle = "rgba(0,0,0,.2)";
      ctx.beginPath();
      ctx.ellipse(8, 12, 6, 2, 0, 0, Math.PI * 2);
      ctx.fill();
      for (let dy = -5; dy <= 4; dy++) {
        for (let dx = -6; dx <= 6; dx++) {
          if ((dx * dx) / 36 + (dy * dy) / 25 > 1) continue;
          let couleur = saison === "hiver" ? (dy < -1 ? "#f4f8fb" : "#6b5a4a") : f[1];
          if (saison !== "hiver" && dx + dy < -3) couleur = f[2];
          if (saison !== "hiver" && dx + dy > 3) couleur = f[0];
          px(ctx, 8 + dx, 7 + dy, couleur);
        }
      }
      const places = [[5, 5], [10, 6], [7, 8], [11, 9], [4, 9], [8, 4]];
      for (let i = 0; i < Math.min(baies, 4) * 1.5; i++) {
        const [bx, by] = places[i];
        px(ctx, bx, by, "#c1121f", 2, 2);
        px(ctx, bx, by, "#ff6b6b");
      }
      return c;
    });
  }

  function dessinerChamp(ctx, x, y, etat, pousse, croissance, temps) {
    const ox = x * T, oy = y * T;
    if (etat === 0) return;
    const part = etat === 2 ? 1 : Math.min(1, pousse / croissance);
    for (let rang = 0; rang < 4; rang++) {
      for (let col = 0; col < 5; col++) {
        const bx = ox + 1 + col * 3 + (rang % 2), by = oy + 3 + rang * 4;
        if (etat === 1) {
          const h = 1 + Math.floor(part * 4);
          px(ctx, bx, by - h + 1, part > 0.7 ? "#9cc24a" : "#6fbf4b", 1, h);
          if (h > 2) px(ctx, bx + 1, by - h + 2, "#86b84a");
        } else {
          const balance = Math.round(Math.sin(temps / 600 + x * 0.7 + col) * 0.8);
          px(ctx, bx, by - 5, "#c9a227", 1, 6);
          px(ctx, bx + balance, by - 7, "#f2cf5b", 2, 3);
          px(ctx, bx + balance, by - 7, "#fff0a8");
        }
      }
    }
  }

  // --- Bâtiments ---------------------------------------------------------------
  function spriteMaison(toit, saison, eclairee) {
    return enCache(`maison-${toit}-${saison}-${eclairee}`, () => {
      const [c, ctx] = toile(32, 32);
      ctx.fillStyle = "rgba(0,0,0,.25)";
      ctx.fillRect(4, 29, 25, 3);
      px(ctx, 5, 17, "#e9dbbd", 22, 13); // murs
      px(ctx, 5, 17, "#7a5534", 1, 13);
      px(ctx, 26, 17, "#7a5534", 1, 13);
      px(ctx, 15, 17, "#7a5534", 1, 5);
      px(ctx, 5, 17, "#7a5534", 22, 1);
      px(ctx, 5, 29, "#5e4027", 22, 1);
      px(ctx, 20, 18, "#d8c8a8", 6, 11); // ombre
      px(ctx, 21, 5, "#8a6b5a", 3, 7); // cheminée
      px(ctx, 21, 5, "#6e5244", 3, 1);
      for (let r = 0; r < 12; r++) { // toit en escalier
        const l = 6 + r * 2;
        const x0 = 16 - l / 2;
        px(ctx, x0, 6 + r, r % 3 === 2 ? nuancer(toit, -0.3) : toit, l, 1);
        px(ctx, 16, 6 + r, nuancer(toit, -0.2), l / 2, 1);
        if (saison === "hiver" && r < 4) px(ctx, x0, 6 + r, "#f4f8fb", l, 1);
      }
      px(ctx, 3, 17, nuancer(toit, -0.45), 26, 1);
      px(ctx, 14, 23, "#6b4423", 4, 7); // porte
      px(ctx, 14, 23, "#523319", 4, 1);
      px(ctx, 17, 26, "#e0c060");
      const vitre = eclairee ? "#ffd36b" : "#8fb8d6";
      for (const fx of [8, 20]) {
        px(ctx, fx - 1, 20, "#5e4027", 6, 6);
        px(ctx, fx, 21, vitre, 4, 4);
        px(ctx, fx + 2, 21, "#5e4027", 1, 4);
        px(ctx, fx, 23, "#5e4027", 4, 1);
        if (!eclairee) px(ctx, fx, 21, "#c6e0f2");
      }
      return c;
    });
  }

  function spriteFour(saison, actif) {
    return enCache(`four-${saison}-${actif}`, () => {
      const [c, ctx] = toile(32, 32);
      ctx.fillStyle = "rgba(0,0,0,.25)";
      ctx.fillRect(5, 29, 23, 3);
      for (let dy = -10; dy <= 0; dy++) {
        for (let dx = -11; dx <= 11; dx++) {
          if (dx * dx + dy * dy * 1.3 > 121) continue;
          const pierre = (Math.floor((dx + 20) / 3) + Math.floor((dy + 20) / 2)) % 2;
          px(ctx, 16 + dx, 22 + dy, pierre ? "#b2a596" : "#9c8f80");
        }
      }
      px(ctx, 5, 22, "#8a7d6e", 23, 8);
      for (let i = 0; i < 23; i += 4) px(ctx, 5 + i, 22, "#a89a8a", 3, 3);
      for (let i = 2; i < 23; i += 4) px(ctx, 5 + i, 26, "#a89a8a", 3, 3);
      px(ctx, 12, 21, "#2a1c14", 8, 8);
      px(ctx, 13, 20, "#2a1c14", 6, 1);
      if (actif) {
        px(ctx, 13, 24, "#ff8c1a", 6, 5);
        px(ctx, 14, 25, "#ffd36b", 4, 3);
      }
      px(ctx, 21, 8, "#7d7064", 3, 6);
      if (saison === "hiver") px(ctx, 9, 12, "#f4f8fb", 14, 2);
      return c;
    });
  }

  function spriteForge(saison, actif) {
    return enCache(`forge-${saison}-${actif}`, () => {
      const [c, ctx] = toile(32, 32);
      ctx.fillStyle = "rgba(0,0,0,.25)";
      ctx.fillRect(3, 29, 27, 3);
      px(ctx, 4, 15, "#5a3d27", 24, 15);
      for (let i = 4; i < 28; i += 3) px(ctx, i, 15, "#4a311f", 1, 15);
      for (let r = 0; r < 7; r++) px(ctx, 2, 8 + r, r % 2 ? "#4a4f5a" : "#596070", 28, 1);
      px(ctx, 2, 14, "#363a42", 28, 1);
      if (saison === "hiver") px(ctx, 2, 8, "#f4f8fb", 28, 3);
      px(ctx, 22, 3, "#6e6a65", 4, 6);
      px(ctx, 10, 19, "#1c1410", 12, 11); // ouverture
      if (actif) {
        px(ctx, 12, 25, "#ff6a00", 8, 5);
        px(ctx, 14, 26, "#ffd36b", 4, 3);
      }
      px(ctx, 3, 26, "#4a4a4a", 7, 2); // enclume
      px(ctx, 5, 28, "#3a3a3a", 3, 2);
      px(ctx, 3, 26, "#7a7a7a", 7, 1);
      px(ctx, 24, 24, "#7a5534", 5, 6); // tonneau
      px(ctx, 24, 26, "#4a311f", 5, 1);
      return c;
    });
  }

  function spriteMoulin(saison) {
    return enCache(`moulin-${saison}`, () => {
      const [c, ctx] = toile(32, 44);
      ctx.fillStyle = "rgba(0,0,0,.25)";
      ctx.fillRect(7, 41, 19, 3);
      px(ctx, 9, 18, "#ddcfae", 15, 24);
      px(ctx, 19, 18, "#c9b994", 5, 24);
      for (let y = 20; y < 42; y += 4) px(ctx, 9, y, "#c2b28c", 15, 1);
      for (let r = 0; r < 9; r++) {
        const l = 4 + r * 2;
        px(ctx, 16 - l / 2 + 0.5, 9 + r, r % 3 === 2 ? "#6e2a22" : "#8b3a2f", l, 1);
        if (saison === "hiver" && r < 3) px(ctx, 16 - l / 2 + 0.5, 9 + r, "#f4f8fb", l, 1);
      }
      px(ctx, 14, 35, "#6b4423", 5, 7);
      px(ctx, 14, 25, "#5e4027", 4, 4);
      px(ctx, 15, 26, "#8fb8d6", 2, 2);
      return c;
    });
  }

  function spritePuits(saison) {
    return enCache(`puits-${saison}`, () => {
      const [c, ctx] = toile(32, 32);
      ctx.fillStyle = "rgba(0,0,0,.25)";
      ctx.fillRect(8, 28, 17, 3);
      px(ctx, 9, 8, "#6b4423", 2, 14);
      px(ctx, 22, 8, "#6b4423", 2, 14);
      for (let r = 0; r < 5; r++) px(ctx, 7 + 2 - r, 4 + r, saison === "hiver" ? "#f4f8fb" : "#8b3a2f", 15 + r * 2, 1);
      px(ctx, 11, 10, "#4a311f", 11, 1);
      px(ctx, 15, 11, "#7a7a7a", 1, 5);
      px(ctx, 14, 16, "#8a6243", 3, 3);
      px(ctx, 8, 20, "#8d8d8d", 17, 9);
      for (let i = 8; i < 25; i += 3) px(ctx, i, 20, "#a8a8a8", 2, 2);
      for (let i = 9; i < 25; i += 3) px(ctx, i, 24, "#a8a8a8", 2, 2);
      px(ctx, 10, 20, "#1f3f5f", 13, 2);
      return c;
    });
  }

  function dessinerAilesMoulin(ctx, cx, cy, temps) {
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(temps / 1500);
    for (let i = 0; i < 4; i++) {
      ctx.rotate(Math.PI / 2);
      ctx.fillStyle = "#5e4027";
      ctx.fillRect(-0.5, 0, 1.5, 13);
      ctx.fillStyle = "#efe6d2";
      ctx.fillRect(1, 3, 4, 10);
      ctx.fillStyle = "#cfc3a8";
      ctx.fillRect(1, 3, 4, 1);
      ctx.fillRect(1, 7, 4, 1);
    }
    ctx.restore();
    px(ctx, cx - 1, cy - 1, "#3a2a1a", 3, 3);
  }

  // --- Personnages ---------------------------------------------------------------
  // Un sprite de 12 × 18 pixels. pas : 0 = immobile, 1 et 2 = marche ; regard : -1, 0, 1.
  function spritePersonnage(a, pas, regard) {
    return enCache(`perso-${JSON.stringify(a)}-${pas}-${regard}`, () => {
      const [c, ctx] = toile(12, 18);
      const peau = a.peau, cheveux = a.cheveux, haut = a.haut, bas = a.bas;
      const ombreHaut = nuancer(haut, -0.25);
      // Jambes et chaussures
      const leveG = pas === 1 ? 1 : 0, leveD = pas === 2 ? 1 : 0;
      px(ctx, 4, 14, bas, 2, 3 - leveG);
      px(ctx, 6, 14, nuancer(bas, -0.2), 2, 3 - leveD);
      px(ctx, 4, 17 - leveG, "#3a2a1a", 2, 1);
      px(ctx, 6, 17 - leveD, "#3a2a1a", 2, 1);
      // Corps
      px(ctx, 3, 8, haut, 6, 6);
      px(ctx, 8, 8, ombreHaut, 1, 6);
      px(ctx, 3, 13, nuancer(bas, -0.35), 6, 1);
      // Bras (ils se balancent en marchant)
      const brasG = pas === 1 ? -1 : pas === 2 ? 1 : 0;
      px(ctx, 2, 8, haut, 1, 4 + brasG);
      px(ctx, 9, 8, ombreHaut, 1, 4 - brasG);
      px(ctx, 2, 12 + brasG, peau);
      px(ctx, 9, 12 - brasG, peau);
      // Tabliers
      if (a.accessoire === "tablier_blanc" || a.accessoire === "tablier_cuir") {
        const t = a.accessoire === "tablier_blanc" ? "#f4f1e8" : "#7a4e2a";
        px(ctx, 4, 9, t, 4, 7);
        px(ctx, 4, 8, nuancer(t, -0.2), 1, 1);
        px(ctx, 7, 8, nuancer(t, -0.2), 1, 1);
      }
      if (a.accessoire === "foulard") px(ctx, 3, 8, "#b23a48", 6, 1);
      // Tête
      px(ctx, 3, 2, peau, 6, 6);
      px(ctx, 8, 3, nuancer(peau, -0.12), 1, 5);
      px(ctx, 4 + Math.max(0, regard), 5, "#2b1b0e");
      px(ctx, 6 + Math.max(0, regard) + (regard < 0 ? -1 : 0), 5, "#2b1b0e");
      px(ctx, 5, 7, nuancer(peau, -0.25), 2, 1);
      px(ctx, 3, 6, nuancer(peau, 0.15));
      // Cheveux
      const ch = cheveux, chOmbre = nuancer(cheveux, -0.25);
      switch (a.coiffure) {
        case "court": px(ctx, 3, 1, ch, 6, 2); px(ctx, 3, 3, ch); px(ctx, 8, 3, chOmbre); break;
        case "long": px(ctx, 3, 1, ch, 6, 2); px(ctx, 2, 2, ch, 1, 8); px(ctx, 9, 2, chOmbre, 1, 8); px(ctx, 3, 3, ch); break;
        case "chignon": px(ctx, 3, 1, ch, 6, 2); px(ctx, 5, 0, ch, 2, 1); px(ctx, 4, 0, chOmbre); px(ctx, 3, 3, ch); px(ctx, 8, 3, chOmbre); break;
        case "chauve": px(ctx, 3, 4, ch); px(ctx, 8, 4, chOmbre); px(ctx, 4, 2, nuancer(peau, 0.2), 2, 1); break;
        case "ebouriffe": px(ctx, 3, 1, ch, 6, 2); px(ctx, 3, 0, ch); px(ctx, 5, 0, ch); px(ctx, 8, 0, chOmbre); px(ctx, 2, 2, ch); px(ctx, 9, 2, chOmbre); break;
        case "tresses": px(ctx, 3, 1, ch, 6, 2); px(ctx, 3, 3, ch);
          for (let y = 3; y < 11; y++) { px(ctx, 2, y, y % 2 ? ch : chOmbre); px(ctx, 9, y, y % 2 ? chOmbre : ch); }
          break;
      }
      // Accessoires de tête
      switch (a.accessoire) {
        case "chapeau_paille": px(ctx, 1, 2, "#e3c16f", 10, 1); px(ctx, 3, 0, "#d4ad55", 6, 2); px(ctx, 3, 1, "#b23a48", 6, 1); break;
        case "bonnet": px(ctx, 3, 0, "#2b4f81", 6, 3); px(ctx, 3, 2, "#e8e8e8", 6, 1); px(ctx, 5, 0, "#e8e8e8", 2, 1); break;
        case "casque": px(ctx, 3, 0, "#e0b020", 6, 2); px(ctx, 2, 2, "#c39410", 8, 1); px(ctx, 5, 0, "#fff7c0", 2, 1); break;
        case "barbe": px(ctx, 3, 6, ch, 6, 2); px(ctx, 4, 8, ch, 4, 1); px(ctx, 5, 6, nuancer(peau, -0.25), 2, 1); break;
        case "fleur": px(ctx, 8, 1, "#ff6b9a"); px(ctx, 9, 1, "#ffd1dc"); px(ctx, 8, 0, "#ffd1dc"); break;
      }
      return c;
    });
  }

  function portrait(a, echelle = 6) {
    const sprite = spritePersonnage(a, 0, 0);
    const [c, ctx] = toile(12 * echelle, 18 * echelle);
    ctx.drawImage(sprite, 0, 0, 12 * echelle, 18 * echelle);
    return c;
  }

  // --- Particules : fumée, neige, feuilles, lucioles --------------------------------
  const particules = [];
  function emettreFumee(x, y) {
    if (Math.random() < 0.08) particules.push({ type: "fumee", x, y, vie: 1, vx: (Math.random() - 0.3) * 4, vy: -7 });
  }

  function meteo(saison, nuit, largeur, hauteur) {
    const voulu = { hiver: 160, automne: 30 }[saison] || (saison === "été" && nuit ? 25 : 0);
    const type = { hiver: "neige", automne: "feuille" }[saison] || "luciole";
    let n = particules.filter((p) => p.type === type).length;
    while (n++ < voulu) {
      particules.push({ type, x: Math.random() * largeur, y: Math.random() * hauteur, vie: 1,
        vx: type === "feuille" ? 6 + Math.random() * 6 : (Math.random() - 0.5) * 3,
        vy: type === "neige" ? 10 + Math.random() * 12 : type === "feuille" ? 8 + Math.random() * 6 : 0,
        phase: Math.random() * 6 });
    }
    for (let i = particules.length - 1; i >= 0; i--) {
      const p = particules[i];
      if (p.type !== "fumee" && p.type !== type) particules.splice(i, 1);
      else if (p.type === "luciole" && !nuit) particules.splice(i, 1);
    }
  }

  function dessinerParticules(ctx, dt, temps, largeur, hauteur) {
    for (let i = particules.length - 1; i >= 0; i--) {
      const p = particules[i];
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      if (p.type === "fumee") {
        p.vie -= dt * 0.35;
        if (p.vie <= 0) { particules.splice(i, 1); continue; }
        ctx.fillStyle = `rgba(220,220,220,${p.vie * 0.5})`;
        const t = Math.round((1 - p.vie) * 4) + 2;
        ctx.fillRect(Math.round(p.x), Math.round(p.y), t, t);
        continue;
      }
      if (p.y > hauteur) { p.y = -2; p.x = Math.random() * largeur; }
      if (p.x > largeur) p.x = 0;
      if (p.type === "neige") px(ctx, Math.round(p.x + Math.sin(temps / 700 + p.phase) * 2), Math.round(p.y), "#ffffff");
      else if (p.type === "feuille") px(ctx, Math.round(p.x), Math.round(p.y), p.phase > 3 ? "#d27a2c" : "#a8461f", 2, 1);
      else if (p.type === "luciole") {
        p.x += Math.sin(temps / 900 + p.phase) * 0.2;
        p.y += Math.cos(temps / 1100 + p.phase) * 0.2;
        if (Math.sin(temps / 300 + p.phase * 3) > 0.2) px(ctx, Math.round(p.x), Math.round(p.y), "#f9f871");
      }
    }
  }

  // --- Lumière de la nuit -------------------------------------------------------------
  const [toileNuit, ctxNuit] = toile(1, 1);
  function dessinerNuit(ctx, obscurite, lumieres) {
    if (obscurite <= 0) return;
    const l = ctx.canvas.width, h = ctx.canvas.height;
    if (toileNuit.width !== l) { toileNuit.width = l; toileNuit.height = h; }
    ctxNuit.globalCompositeOperation = "source-over";
    ctxNuit.clearRect(0, 0, l, h);
    ctxNuit.fillStyle = `rgba(14,20,58,${obscurite})`;
    ctxNuit.fillRect(0, 0, l, h);
    ctxNuit.globalCompositeOperation = "destination-out";
    for (const [x, y, rayon] of lumieres) {
      const g = ctxNuit.createRadialGradient(x, y, 0, x, y, rayon);
      g.addColorStop(0, "rgba(0,0,0,1)");
      g.addColorStop(1, "rgba(0,0,0,0)");
      ctxNuit.fillStyle = g;
      ctxNuit.fillRect(x - rayon, y - rayon, rayon * 2, rayon * 2);
    }
    ctx.drawImage(toileNuit, 0, 0);
    ctx.save();
    ctx.globalCompositeOperation = "lighter";
    for (const [x, y, rayon] of lumieres) {
      const g = ctx.createRadialGradient(x, y, 0, x, y, rayon * 0.6);
      g.addColorStop(0, `rgba(255,170,60,${0.22 * obscurite * 2})`);
      g.addColorStop(1, "rgba(255,170,60,0)");
      ctx.fillStyle = g;
      ctx.fillRect(x - rayon, y - rayon, rayon * 2, rayon * 2);
    }
    ctx.restore();
  }

  return {
    T, hasard, fondTerrain, vaguesEau, spriteArbre, spriteBuisson, dessinerChamp,
    spriteMaison, spriteFour, spriteForge, spriteMoulin, spritePuits, dessinerAilesMoulin,
    spritePersonnage, portrait, emettreFumee, meteo, dessinerParticules, dessinerNuit,
  };
})();
