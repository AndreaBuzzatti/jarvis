// Il nucleo di Jarvis con la rete dei neuroni veri (da /cervello), ripreso dalla grafica di index.html.
// Grande: anelli, cuore luminoso e i neuroni su una sfera che ruota in 3D; lungo i collegamenti corrono segnali
// che accendono i neuroni e a volte passano avanti (tanti quando pensa). Toccando un neurone si legge il ricordo.
// Piccolo (sotto i 260 px): solo il nucleo, senza rete. I neuroni usati dall'ultima risposta si accendono.
// Uso: const n = Nucleo(tela); n.stato = "riposo" | "ascolto" | "pensa" | "parla"; n.tema = 0 (blu) … 1 (rosso e oro);
//      n.accendi(["etichetta|tipo", ...])
"use strict";
window.Nucleo = function (tela) {
  const g = tela.getContext("2d");
  let W = 0, H = 0, R = 1;
  function adatta() {
    R = Math.min(devicePixelRatio || 1, 1.5);   // oltre 1,5 non si vede la differenza e costa il doppio
    W = tela.clientWidth || 1; H = tela.clientHeight || 1;
    tela.width = Math.round(W * R); tela.height = Math.round(H * R);
    g.setTransform(R, 0, 0, R, 0, 0);
  }
  new ResizeObserver(adatta).observe(tela); adatta();

  const COL = {nota: "#2ea8ff", stile: "#7fd8ff", copione: "#ffb347", radar: "#35f2a0", proposta: "#ff7ab8", youtube: "#ff5c5c"};
  const TIPO = {nota: "APPUNTO", stile: "STILE", copione: "COPIONE", radar: "RADAR", proposta: "PROPOSTA", youtube: "CANALE"};
  const pubblico = {stato: "riposo", tema: 0};
  let livello = 0, fase = 0, prima = performance.now();
  let G = {nodi: [], legami: []}, accesi = new Set(), accesiFino = 0, scelto = null, vicini = [];
  let giro = 0, impulsi = [], lampi = new Map(), prossimo = 0;
  const grande = () => Math.min(W, H) >= 260;
  const geo = () => { const r = Math.min(W, H); return {cx: W / 2, cy: H / 2, R: r * .2, anello: r * .42}; };

  // ---------------------------------------------------------------- la rete dei neuroni ---
  async function caricaGrafo() {
    try {
      const d = await (await fetch("/cervello", {cache: "no-store"})).json();
      const noti = new Map(G.nodi.map(n => [n.e + n.t, n]));
      G = {legami: d.legami || [], nodi: (d.nodi || []).map(n => {
        const o = noti.get(n.e + n.t);
        if (o) { o.testo = n.testo; return o; }
        return {e: n.e, t: n.t, testo: n.testo, seme: Math.random() * 6.28, sx: -1e4, sy: -1e4, z: 0};
      })};
      const ordine = G.nodi.map((n, i) => i).sort((a, b) => (G.nodi[a].t + G.nodi[a].e).localeCompare(G.nodi[b].t + G.nodi[b].e));
      ordine.forEach((i, k) => {                    // spirale di Fibonacci sulla sfera: quelli dello stesso tipo stanno vicini
        const n = G.nodi[i], y = 1 - 2 * (k + .5) / ordine.length;
        n.phi = Math.acos(y); n.theta = k * 2.39996;
      });
      vicini = G.nodi.map(() => []);
      G.legami.forEach((l, j) => { if (vicini[l.a] && vicini[l.b]) { vicini[l.a].push(j); vicini[l.b].push(j); } });
      if (scelto && !G.nodi.includes(scelto)) chiudiNota();
    } catch (_) {}
  }
  caricaGrafo(); setInterval(caricaGrafo, 60000);

  function proietta(dt, t, sn) {                    // la sfera ruota, si inclina piano, ogni neurone respira
    const {cx, cy} = geo(), S = Math.min(W, H) * .41;
    giro += dt * (sn === "pensa" ? .5 : sn === "parla" ? .25 : .12);
    const incl = .38 + .12 * Math.sin(t * .13), ci = Math.cos(incl), si = Math.sin(incl), cg = Math.cos(giro), sg = Math.sin(giro);
    for (const n of G.nodi) {
      const r = S * (1 + .06 * Math.sin(t * .9 + n.seme) + (sn === "pensa" ? .04 * Math.sin(t * 7 + n.seme) : 0));
      let x = Math.sin(n.phi) * Math.cos(n.theta), y = Math.cos(n.phi), z = Math.sin(n.phi) * Math.sin(n.theta);
      [x, z] = [x * cg - z * sg, x * sg + z * cg];
      [y, z] = [y * ci - z * si, y * si + z * ci];
      const k = 1100 / (1100 + z * r);
      n.sx = cx + x * r * k; n.sy = cy + y * r * k * .92; n.z = z; n.k = k;   // z < 0 = davanti
    }
  }
  function nuovoImpulso(da, ora, ritardo = 0) {      // un segnale che corre lungo un collegamento
    const lista = da == null ? null : vicini[da];
    let j;
    if (lista && lista.length) j = lista[Math.floor(Math.random() * lista.length)];
    else if (G.legami.length) j = Math.floor(Math.random() * G.legami.length);
    else return;
    const l = G.legami[j], verso = da == null ? (Math.random() < .5) : l.a === da;
    impulsi.push({da: verso ? l.a : l.b, a: verso ? l.b : l.a, t0: ora + ritardo, dur: 600 + Math.random() * 700});
  }
  const posNodo = n => [n.sx, n.sy];

  // ---------------------------------------------------------------- disegno ---
  const anello = (cx, cy, r, w, a0, a1, col, al) => { g.beginPath(); g.arc(cx, cy, r, a0, a1); g.lineWidth = w; g.strokeStyle = col; g.globalAlpha = al; g.stroke(); };
  function tacche(cx, cy, r, n, l, rot, col, al) {
    g.save(); g.translate(cx, cy); g.rotate(rot); g.strokeStyle = col; g.globalAlpha = al; g.lineWidth = 1; g.beginPath();
    for (let i = 0; i < n; i++) { const a = i / n * 6.2832, ll = i % 5 ? l : l * 2; g.moveTo(Math.cos(a) * r, Math.sin(a) * r); g.lineTo(Math.cos(a) * (r + ll), Math.sin(a) * (r + ll)); }
    g.stroke(); g.restore();
  }
  // il nucleo come un globo etereo: cuore di plasma che ribolle piano, tre anelli orbitali inclinati in 3D (giroscopio)
  // con perle di luce, anelli olografici sottili, particelle in orbita. Niente parti solide: solo luce.
  // Blu e azzurro a riposo, arancione quando è attivo; in MARK III un anello orbitale diventa rosso-rame.
  const mix = (a, b, q) => a.map((v, i) => Math.round(v + (b[i] - v) * q));
  const ORBITE = [{incl: 1.15, giro: .5, vel: .55, r: 1.0}, {incl: 1.3, giro: 2.4, vel: -.4, r: .9}, {incl: .95, giro: 4.3, vel: .32, r: .8}];
  function orbita3d(o, t, cx, cy, Rr) {           // i punti di un anello inclinato che ruota: [x, y, profondità]
    const giro = o.giro + t * o.vel * .25, ci = Math.cos(o.incl), si = Math.sin(o.incl), cg = Math.cos(giro), sg = Math.sin(giro);
    return th => {
      let x = Math.cos(th) * Rr, y = Math.sin(th) * Rr, z = 0;
      [y, z] = [y * ci, y * si];                    // inclinato
      [x, y] = [x * cg - y * sg, x * sg + y * cg];  // ruota nel piano dello schermo
      return [cx + x, cy + y * .96, z / Rr];        // z > 0 = dietro
    };
  }
  function disegnaOrbite(t, cx, cy, Rn, colori, dietro, sc, veloce) {
    ORBITE.forEach((o, k) => {
      const punto = orbita3d(o, t * veloce, cx, cy, Rn * o.r), col = colori[k];
      for (let i = 0; i < 72; i++) {
        const a = punto(i / 72 * 6.2832), b = punto((i + 1) / 72 * 6.2832), z = (a[2] + b[2]) / 2;
        if ((z > 0) !== dietro) continue;
        g.globalAlpha = dietro ? .1 + .15 * (1 - z) : .35 + .5 * -z; g.strokeStyle = `rgb(${col})`; g.lineWidth = (dietro ? .8 : 1.4) * sc;
        g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.stroke();
      }
      for (let j = 0; j < 2; j++) {                 // perle di luce che corrono sull'anello
        const [x, y, z] = punto(t * (1.1 + k * .3) * veloce + j * Math.PI + k);
        if ((z > 0) !== dietro) continue;
        const r = (dietro ? 1.6 : 2.6) * sc, gl = g.createRadialGradient(x, y, 0, x, y, r * 5);
        gl.addColorStop(0, `rgba(${col},${dietro ? .3 : .8})`); gl.addColorStop(1, `rgba(${col},0)`);
        g.globalAlpha = 1; g.fillStyle = gl; g.beginPath(); g.arc(x, y, r * 5, 0, 6.3); g.fill();
        g.fillStyle = `rgba(255,255,255,${dietro ? .45 : .95})`; g.beginPath(); g.arc(x, y, r, 0, 6.3); g.fill();
      }
    });
  }
  function disegna(ora) {
    const dt = Math.min(.05, (ora - prima) / 1000); prima = ora;
    const t = ora / 1000, sn = pubblico.stato || "riposo", vivo = sn !== "riposo";
    const t3 = Math.max(0, Math.min(1, pubblico.tema || 0));
    const s1 = vivo ? [255, 138, 31] : [46, 168, 255], s2 = vivo ? [255, 196, 110] : [0, 214, 214];
    const RGB1 = s1.join(","), RGB2 = s2.join(","), C1 = `rgb(${RGB1})`, C2 = `rgb(${RGB2})`;
    const terzo = (vivo ? [255, 225, 160] : mix([170, 225, 255], [255, 110, 60], t3)).join(",");
    fase += dt * ({riposo: .35, ascolto: .9, pensa: 2.4, parla: 1.2}[sn] || .35);
    g.clearRect(0, 0, W, H);
    const big = grande(), {cx, cy} = geo(), Rn = geo().R * (big ? 1.25 : 2), sc = Math.max(.6, Math.min(1.6, Rn / 90));
    const veloce = sn === "pensa" ? 3 : sn === "parla" ? 1.6 : 1;

    let meta = .06 + .05 * Math.sin(t * .9);
    if (sn === "ascolto") meta = .35 + .1 * Math.sin(t * 5);
    if (sn === "pensa") meta = .3 + .15 * Math.sin(t * 9);
    if (sn === "parla") meta = .55 + .4 * Math.sin(t * 13);
    livello += (meta - livello) * .18;

    const conRete = big && G.nodi.length > 3;
    if (conRete) { proietta(dt, t, sn); rete(ora, sn, C1, C2, RGB1, true); }
    const orbita = big ? [] : particelle(t, Rn * .9, cx, cy);
    orbita.filter(p => !p.davanti).forEach(p => puntino(p, RGB2));

    const alone = g.createRadialGradient(cx, cy, 0, cx, cy, Rn * 1.7);                    // la luce intorno
    alone.addColorStop(0, `rgba(${RGB1},${.2 + .25 * livello})`); alone.addColorStop(.5, `rgba(${RGB2},.07)`); alone.addColorStop(1, `rgba(${RGB2},0)`);
    g.globalAlpha = 1; g.fillStyle = alone; g.beginPath(); g.arc(cx, cy, Rn * 1.7, 0, 6.3); g.fill();
    if (big) {
      tacche(cx, cy, Rn * 1.18, 72, 3, t * .03, C1, .3);
      for (let i = 0; i < 4; i++) anello(cx, cy, Rn * 1.28, 1.5, -t * .05 + i * 1.57, -t * .05 + i * 1.57 + .35, C1, .35);
    }
    if (sn === "parla" || sn === "ascolto") for (let j = 0; j < 3; j++) {                 // onde di luce
      const q = (t * .7 + j / 3) % 1, r = sn === "parla" ? Rn * (.5 + q * .9) : Rn * (1.3 - q * .8);
      anello(cx, cy, r, 1.6 * sc, 0, 6.3, C1, (1 - q) * (sn === "parla" ? .12 + .45 * livello : .28));
    }
    const colori = [RGB1, RGB2, terzo];
    disegnaOrbite(t, cx, cy, Rn, colori, true, sc, veloce);                               // la metà dietro degli anelli

    anello(cx, cy, Rn * .62, .8 * sc, 0, 6.3, C2, .35);                                   // anelli olografici sottili
    for (let i = 0; i < 4; i++) anello(cx, cy, Rn * .56, 2 * sc, fase * .5 + i * 1.57, fase * .5 + i * 1.57 + .8, C2, .55);
    for (let i = 0; i < 3; i++) anello(cx, cy, Rn * .47, 1.4 * sc, -fase * .9 + i * 2.09, -fase * .9 + i * 2.09 + 1.2, C1, .75);
    if (Rn > 70) tacche(cx, cy, Rn * .66, 60, 3 * sc, fase * .2, C1, .35);

    const cr = Rn * .42 * (1 + .04 * Math.sin(t * 3) + .2 * livello);                      // il cuore di plasma che ribolle
    g.globalCompositeOperation = "lighter";
    for (let i = 0; i < 4; i++) {
      const an = t * (.7 + i * .35) + i * 1.7, ox = Math.cos(an) * cr * .12, oy = Math.sin(an * 1.3) * cr * .12;
      const pl = g.createRadialGradient(cx + ox, cy + oy, 0, cx + ox, cy + oy, cr * (.75 + .1 * i));
      pl.addColorStop(0, `rgba(${i % 2 ? RGB2 : RGB1},${.34 + .12 * livello})`); pl.addColorStop(1, `rgba(${RGB1},0)`);
      g.globalAlpha = 1; g.fillStyle = pl; g.beginPath(); g.arc(cx + ox, cy + oy, cr, 0, 6.3); g.fill();
    }
    const cuore = g.createRadialGradient(cx, cy, 0, cx, cy, cr * .45);
    cuore.addColorStop(0, "rgba(255,255,255,.95)"); cuore.addColorStop(.5, `rgba(${RGB1},.55)`); cuore.addColorStop(1, `rgba(${RGB1},0)`);
    g.fillStyle = cuore; g.beginPath(); g.arc(cx, cy, cr * .45, 0, 6.3); g.fill();
    g.globalCompositeOperation = "source-over";

    disegnaOrbite(t, cx, cy, Rn, colori, false, sc, veloce);                              // la metà davanti
    orbita.filter(p => p.davanti).forEach(p => puntino(p, RGB2));
    if (conRete) { rete(ora, sn, C1, C2, RGB1, false); luci(cx, cy, RGB1); }
    g.globalAlpha = 1;
    requestAnimationFrame(disegna);
  }
  function particelle(t, Rn, cx, cy) {             // da piccolo: puntini su un'orbita inclinata, davanti e dietro al reattore
    const incl = -.35, ci = Math.cos(incl), si = Math.sin(incl), lista = [];
    g.save(); g.translate(cx, cy); g.rotate(incl); g.globalAlpha = .18; g.strokeStyle = "rgba(160,215,255,.8)"; g.lineWidth = .8;
    g.beginPath(); g.ellipse(0, 0, Rn * 1.5, Rn * .4, 0, 0, 6.3); g.stroke(); g.restore();
    for (let i = 0; i < 9; i++) {
      const th = t * .55 + i * 6.2832 / 9, x = Math.cos(th) * Rn * 1.5, y = Math.sin(th) * Rn * .4;
      lista.push({x: cx + x * ci - y * si, y: cy + x * si + y * ci, davanti: Math.sin(th) > 0, p: (Math.sin(th) + 1) / 2});
    }
    return lista;
  }
  function puntino(p, RGB2) {
    const r = 1.2 + 1.8 * p.p, a = .25 + .7 * p.p;
    const gl = g.createRadialGradient(p.x, p.y, 0, p.x, p.y, r * 4);
    gl.addColorStop(0, `rgba(${RGB2},${a * .6})`); gl.addColorStop(1, `rgba(${RGB2},0)`);
    g.globalAlpha = 1; g.fillStyle = gl; g.beginPath(); g.arc(p.x, p.y, r * 4, 0, 6.3); g.fill();
    g.fillStyle = `rgba(230,248,255,${a})`; g.beginPath(); g.arc(p.x, p.y, r, 0, 6.3); g.fill();
  }
  function rete(ora, sn, C1, C2, RGB1, dietro) {   // dietro = prima del nucleo (collegamenti e neuroni lontani), poi quelli davanti
    const luce = ora < accesiFino && accesi.size, pulsa = .6 + .4 * Math.sin(ora / 180);
    const prof = n => (1 - n.z) / 2;                 // 1 = davanti, 0 = dietro
    if (dietro) {
      const ritmo = {riposo: 1.2, ascolto: 2.5, pensa: 9, parla: 4}[sn] || 1.2;    // segnali al secondo
      while (ora > prossimo) { nuovoImpulso(null, ora); prossimo = ora + (400 + Math.random() * 1600) / ritmo; }
      for (const l of G.legami) {
        const a = G.nodi[l.a], b = G.nodi[l.b]; if (!a || !b) continue;
        const acc = luce && accesi.has(l.a) && accesi.has(l.b), p = (prof(a) + prof(b)) / 2;
        g.strokeStyle = acc ? C1 : C2; g.lineWidth = acc ? 1.4 : .5 + .5 * p; g.globalAlpha = acc ? .7 * pulsa : .05 + .2 * p;
        g.beginPath(); g.moveTo(a.sx, a.sy); g.lineTo(b.sx, b.sy); g.stroke();
      }
      impulsi = impulsi.filter(im => {                // i segnali in viaggio, con una piccola scia
        const q = (ora - im.t0) / im.dur; if (q < 0) return true;
        const a = G.nodi[im.da], b = G.nodi[im.a]; if (!a || !b) return false;
        if (q >= 1) {
          lampi.set(im.a, ora);
          if (Math.random() < (sn === "pensa" ? .6 : .35)) nuovoImpulso(im.a, ora, 60);   // a volte lo passa avanti
          return false;
        }
        for (let s2 = 0; s2 < 4; s2++) {
          const qq = Math.max(0, q - s2 * .05), x = a.sx + (b.sx - a.sx) * qq, y = a.sy + (b.sy - a.sy) * qq;
          g.globalAlpha = (1 - s2 / 4) * (.45 + .55 * (prof(a) + prof(b)) / 2); g.fillStyle = s2 ? C1 : "#fff";
          g.beginPath(); g.arc(x, y, s2 ? 1.6 : 2.2, 0, 6.3); g.fill();
        }
        return true;
      });
    }
    G.nodi.forEach((n, i) => {
      if ((n.z > 0) !== dietro) return;
      const p = prof(n), acceso = luce && accesi.has(i), lampo = lampi.has(i) ? Math.max(0, 1 - (ora - lampi.get(i)) / 700) : 0;
      if (lampo <= 0) lampi.delete(i);
      if (acceso || lampo > 0) {
        const rr = acceso ? 18 : 6 + 10 * lampo, gl = g.createRadialGradient(n.sx, n.sy, 0, n.sx, n.sy, rr);
        gl.addColorStop(0, "rgba(255,255,255,.9)"); gl.addColorStop(.3, `rgba(${RGB1},.6)`); gl.addColorStop(1, `rgba(${RGB1},0)`);
        g.globalAlpha = acceso ? pulsa : lampo; g.fillStyle = gl; g.beginPath(); g.arc(n.sx, n.sy, rr, 0, 6.3); g.fill();
      }
      g.globalAlpha = acceso ? 1 : luce ? .3 : .3 + .7 * p; g.fillStyle = lampo > .3 ? "#fff" : (COL[n.t] || C1);
      g.beginPath(); g.arc(n.sx, n.sy, (acceso ? 5 : 1.6 + 2.2 * p + 2 * lampo) * n.k, 0, 6.3); g.fill();
      if (n === scelto) { g.globalAlpha = .9; g.strokeStyle = C1; g.lineWidth = 1.2; g.beginPath(); g.arc(n.sx, n.sy, 9 + 2 * Math.sin(ora / 200), 0, 6.3); g.stroke(); }
    });
  }
  function luci(cx, cy, RGB1) {                     // i neuroni usati dalla risposta: bagliore, nome e raggio verso il nucleo
    const ora = performance.now(); if (!(ora < accesiFino && accesi.size)) return;
    const sfuma = Math.min(1, (accesiFino - ora) / 2000), pulsa = .65 + .35 * Math.sin(ora / 160);
    g.save(); g.font = "600 11px Menlo, ui-monospace, monospace"; g.textBaseline = "middle";
    accesi.forEach(i => {
      const n = G.nodi[i]; if (!n) return;
      const [x, y] = posNodo(n), col = COL[n.t] || "#2ea8ff";
      const lg = g.createLinearGradient(x, y, cx, cy); lg.addColorStop(0, col); lg.addColorStop(1, `rgba(${RGB1},0)`);
      g.globalAlpha = .55 * sfuma * pulsa; g.strokeStyle = lg; g.lineWidth = 2; g.beginPath(); g.moveTo(x, y); g.lineTo(cx, cy); g.stroke();
      const p = (ora / 900 + i * .37) % 1; g.globalAlpha = sfuma; g.fillStyle = "#fff"; g.beginPath(); g.arc(x + (cx - x) * p, y + (cy - y) * p, 2.2, 0, 6.3); g.fill();
      const testo = (TIPO[n.t] || "NOTA") + " · " + (n.e.length > 28 ? n.e.slice(0, 27) + "…" : n.e), w = g.measureText(testo).width;
      const tx = x > W / 2 ? x - w - 26 : x + 20;
      g.globalAlpha = .85 * sfuma; g.fillStyle = "rgba(2,10,18,.85)"; g.fillRect(tx - 7, y - 11, w + 14, 22);
      g.strokeStyle = col; g.lineWidth = 1; g.strokeRect(tx - 7, y - 11, w + 14, 22); g.globalAlpha = sfuma; g.fillStyle = col; g.fillText(testo, tx, y + 1);
    });
    g.restore();
  }
  requestAnimationFrame(disegna);

  // ---------------------------------------------------------------- neuroni da toccare ---
  const nota = document.createElement("div");
  nota.className = "nucleo-nota";
  nota.innerHTML = '<b></b><p></p><button aria-label="Chiudi">✕</button>';
  document.body.append(nota);
  nota.querySelector("button").onclick = chiudiNota;
  function chiudiNota() { scelto = null; nota.classList.remove("su"); }
  function vicino(px, py) {
    if (!grande() || G.nodi.length <= 3) return null;
    let meglio = null, dm = 18;
    for (const n of G.nodi) { const d = Math.hypot(n.sx - px, n.sy - py) + (n.z > 0 ? 6 : 0); if (d < dm) { dm = d; meglio = n; } }
    return meglio;
  }
  pubblico.tocca = (clientX, clientY) => {          // true se ha toccato un neurone
    const r = tela.getBoundingClientRect(), n = vicino(clientX - r.left, clientY - r.top);
    if (!n) { chiudiNota(); return false; }
    scelto = n;
    nota.querySelector("b").textContent = (TIPO[n.t] || "NOTA") + " · " + n.e;
    nota.querySelector("p").textContent = n.testo || "Contenuto non disponibile.";
    nota.classList.add("su");
    const w = nota.offsetWidth, h = nota.offsetHeight;
    nota.style.left = Math.max(16, Math.min(innerWidth - w - 16, clientX + 16)) + "px";
    nota.style.top = Math.max(16, Math.min(innerHeight - h - 16, clientY - h / 2)) + "px";
    return true;
  };
  pubblico.chiudiNota = chiudiNota;
  pubblico.accendi = lista => {                     // ["etichetta|tipo", ...] come le manda /chat
    const usati = new Set(lista || []); accesi = new Set();
    G.nodi.forEach((n, i) => { if (usati.has(n.e + "|" + n.t)) accesi.add(i); });
    if (accesi.size) accesiFino = performance.now() + 15000;
  };
  pubblico.conta = () => G.nodi.length;
  return pubblico;
};
