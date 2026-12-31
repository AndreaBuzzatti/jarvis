// MARK III nel browser: gli stessi dati della grafica a tutto schermo (GET /finestre), stessi comandi (POST /casa, /chat, /comando).
"use strict";
const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const num = n => Number(n || 0).toLocaleString("it-IT"), gradi = v => v == null ? "–" : Number(v).toFixed(1).replace(".", ",") + "°";
const manda = (via, d) => fetch(via, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(d)});
let F = {}, CFG = {}, stato = "riposo", locale = "", aperta = null, RGB = "46,168,255", attese = {}, tAttese = 0;

// ------------------------------------------------------------------ nome e colore scelti nel .env
fetch("/config").then(r => r.json()).then(c => {
  CFG = c; $("sigla").textContent = c.sigla || "J.A.R.V.I.S."; document.title = (c.sigla || "J.A.R.V.I.S.") + " MARK III"; $("q").placeholder = "Scrivi a " + (c.assistente || "Jarvis") + "…";
  const h = (c.colore || "").replace("#", ""); if (/^[0-9a-f]{6}$/i.test(h)) { RGB = [0, 2, 4].map(i => parseInt(h.substr(i, 2), 16)).join(","); document.documentElement.style.setProperty("--rgb", RGB); }
}).catch(() => {});

// ------------------------------------------------------------------ i riquadri: a riposo e aperti. Compaiono solo se c'è il dato
const riga = (a, b, c = "") => `<div class="coppia"><span class="una">${esc(a)}</span><b class="${c}">${esc(b)}</b></div>`;
const barre = v => { const m = Math.max(1, ...v); return `<div class="colonne">${v.map(x => `<i style="height:${Math.max(8, 100 * x / m)}%"></i>`).join("")}</div>`; };
const impegni = a => [...(a.oggi || []).map(e => ["oggi", e]), ...(a.domani || []).map(e => ["domani", e])];
const R = {
  youtube: {lato: "sx", t: "YOUTUBE", c: f => f.youtube, r: f => `<div class="big">${num(f.youtube.iscritti)}</div><div class="sotto">iscritti${f.youtube.crescita > 0 ? ` · <b class="ambra">+${num(f.youtube.crescita)} oggi</b>` : ""}</div>${barre([...f.youtube.recenti].reverse().map(v => v.visualizzazioni))}`,
    a: f => `<div class="big">${num(f.youtube.iscritti)} iscritti</div><br>` + f.youtube.recenti.map(v => `<p>${esc(v.titolo)}<br><span class="sotto">${num(v.visualizzazioni)} visualizzazioni · ${num(v.mi_piace)} mi piace</span></p>`).join("")},
  conversazione: {lato: "sx", largo: 1, t: "CONVERSAZIONE", c: f => (f.conversazione || []).length, r: f => { const c = f.conversazione.at(-1); return `<div class="sotto una">${c.tu ? "› " + esc(c.tu) : "&nbsp;"}</div><div class="due">${esc(c.jarvis)}</div>`; },
    a: f => [...f.conversazione].reverse().map(c => `<p>${c.tu ? `<span class="sotto">› ${esc(c.ora)} ${esc(c.tu)}</span><br>` : ""}${esc(c.jarvis)}</p>`).join("")},
  posta: {lato: "sx", t: "MAIL", c: f => (f.posta || []).length, r: f => `<div class="big">${f.posta.length}</div><div class="sotto">important${f.posta.length === 1 ? "e" : "i"}</div>`, a: f => f.posta.map(x => `<p>${esc(x)}</p>`).join("")},
  promemoria: {lato: "sx", t: "PROMEMORIA", c: f => (f.promemoria || []).length || f.appunti, r: f => (f.promemoria.length ? f.promemoria.slice(0, 2).map(x => `<div class="due">${esc(x.cosa)}</div><div class="sotto">${esc(x.quando)}</div>`) : f.appunti.slice(0, 2).map(x => `<div class="una">· ${esc(x.testo)}</div>`)).join(""),
    a: f => f.promemoria.map(x => `<p><b>${esc(x.quando)}</b> ${esc(x.cosa)}</p>`).join("") + (f.appunti ? `<p class="sotto">APPUNTI</p>` + f.appunti.map(x => `<p><span class="sotto">${esc(x.data)}</span> ${esc(x.testo)}</p>`).join("") : "")},
  modalita: {lato: "sx", t: "MODALITÀ", c: f => f.modalita, r: f => `<div style="font:700 15px var(--orb);color:${esc(f.modalita.colore)};margin-top:8px" class="una">● ${esc(f.modalita.nome)}</div>`,
    a: f => `<div class="modi">${f.modalita.tutti.map(m => `<button class="t" data-modo="${esc(m.id)}" style="border-color:${esc(m.colore)};background:${esc(m.colore)}${m.id === f.modalita.modo ? "66" : "1f"}">${esc(m.nome)}<small>${esc(m.frase)}</small></button>`).join("")}</div>`},
  casa: {lato: "dx", t: "CASA", c: f => f.casa, r: f => { const s = Object.entries(f.casa.stanze).filter(x => x[1].attuale != null); if (f.casa.errore || !s.length) return `<div class="sotto">${f.casa.errore ? "Home Assistant non risponde" : "Nessun termometro nelle aree"}</div>`;
      return `<div class="big ${s[0][1].scalda ? "caldo" : ""}">${gradi(s[0][1].attuale)}</div><div class="sotto una">${esc(s[0][0])}</div>` + s.slice(1, 4).map(([n, x]) => riga(n, gradi(x.attuale), x.scalda ? "caldo" : "")).join(""); },
    a: f => Object.entries(f.casa.stanze).map(([n, s]) => { const ob = attese[n] ?? s.obiettivo, com = f.casa.comandi;
      return `<div class="stanza ${s.scalda ? "scalda" : ""}"><div><div style="font-size:18px">${esc(n)}</div><div class="sotto">${[s.scalda ? "▲ scalda" : "", s.umidita != null ? "umidità " + s.umidita + "%" : "", s.co2 ? "CO₂ " + s.co2 + " ppm" : ""].filter(Boolean).join(" · ")}</div></div><div class="gradi">${s.attuale == null ? "" : gradi(s.attuale)}</div>` +
        `<div class="tasti">${ob == null ? "" : `<span class="sotto">obiettivo</span><b>${gradi(ob)}</b>${com ? `<button class="t" data-t="-0.5" data-s="${esc(n)}" aria-label="Meno mezzo grado">−</button><button class="t" data-t="0.5" data-s="${esc(n)}" aria-label="Più mezzo grado">+</button>` : ""}`}` +
        `${!s.luci ? "" : com ? `<button class="t ${s.accese ? "on" : ""}" data-frase="${s.accese ? "spegni" : "accendi"} la luce in ${esc(n)}">LUCE ${s.accese ? "ON" : "OFF"}</button>` : `<span class="sotto">luce ${s.accese ? "accesa" : "spenta"}</span>`}</div></div>`; }).join("") + (f.casa.comandi ? "" : `<p class="sotto">Da qui si guarda e basta.</p>`)},
  meteo: {lato: "dx", t: "METEO", c: f => f.meteo, r: f => `<div class="big">${f.meteo.gradi}°</div><div class="sotto due">${esc(f.meteo.cielo)}, ${f.meteo.min}–${f.meteo.max}°, pioggia ${f.meteo.pioggia ?? 0}%</div>`,
    a: f => `<div class="big">${f.meteo.gradi}° ${esc(f.meteo.cielo)}</div><p class="sotto">umidità ${f.meteo.umidita}% · vento ${f.meteo.vento} km/h</p>${riga("Oggi", `${f.meteo.min}° / ${f.meteo.max}°, pioggia ${f.meteo.pioggia ?? 0}%`)}${riga("Domani", `${f.meteo.domani.min}° / ${f.meteo.domani.max}°, pioggia ${f.meteo.domani.pioggia ?? 0}%`)}`},
  energia: {lato: "dx", t: "CONSUMI", c: f => f.energia, r: f => `<div class="big">${num(f.energia.watt)} W</div><div class="sotto">oggi ${f.energia.kwh.toFixed(1).replace(".", ",")} kWh${f.energia.euro != null ? " · " + f.energia.euro.toFixed(2).replace(".", ",") + " €" : ""}</div>${f.energia.ore.some(x => x.wh) ? barre(f.energia.ore.map(x => x.wh)) : ""}`,
    a: f => { const m = Math.max(1, ...f.energia.prese.map(p => p.watt)); return `<div class="big">${num(f.energia.watt)} W</div><p class="sotto">oggi ${f.energia.kwh.toFixed(2).replace(".", ",")} kWh${f.energia.euro != null ? ", circa " + f.energia.euro.toFixed(2).replace(".", ",") + " €" : ""}</p>` + f.energia.prese.map(p => riga(p.nome, num(p.watt) + " W") + `<div class="asta"><i style="width:${100 * p.watt / m}%"></i></div>`).join(""); }},
  agenda: {lato: "dx", t: "AGENDA", c: f => f.agenda, r: f => { const l = impegni(f.agenda); return l.length ? l.slice(0, 3).map(([q, e]) => `<div class="una"><b>${esc(e.ora || q)}</b> ${esc(e.titolo)}</div>`).join("") : `<div class="sotto">Niente in agenda</div>`; },
    a: f => ["oggi", "domani"].map(q => `<p class="sotto">${q.toUpperCase()}</p>` + ((f.agenda[q] || []).map(e => `<p><b>${esc(e.ora || "tutto il giorno")}</b> ${esc(e.titolo)}${e.luogo ? `<br><span class="sotto">${esc(e.luogo)}</span>` : ""}</p>`).join("") || "<p>niente</p>")).join("")},
  avvisi: {lato: "dx", t: "AVVISI", c: f => (f.avvisi || []).length, r: f => `<div class="ambra due">${esc(f.avvisi[0].testo)}</div>${f.avvisi.length > 1 ? `<div class="sotto">e altri ${f.avvisi.length - 1}</div>` : ""}`, a: f => f.avvisi.map(x => `<p class="ambra">▲ ${esc(x.testo)}</p>`).join("")},
};
function disegna() {
  for (const lato of ["sx", "dx"]) {
    const nuovo = Object.entries(R).filter(([, x]) => x.lato === lato && x.c(F)).map(([id, x]) => `<button class="riq${x.largo ? " largo" : ""}" data-id="${id}"><span class="tag">${x.t}</span>${x.r(F)}</button>`).join("");
    if ($(lato)._h !== nuovo) { $(lato).innerHTML = nuovo; $(lato)._h = nuovo; }
  }
  if (aperta) R[aperta].c(F) ? riempi() : chiudi();
  const p = [(CFG.sigla || "J.A.R.V.I.S.") + " MARK III"], st = Object.entries((F.casa || {}).stanze || {}).filter(x => x[1].attuale != null);
  if (F.youtube) p.push(`ISCRITTI YOUTUBE ${num(F.youtube.iscritti)}`); if (F.meteo) p.push(`METEO ${F.meteo.gradi}° ${F.meteo.cielo.toUpperCase()}`);
  if (st.length) p.push("CASA " + st.map(([n, s]) => `${n.toUpperCase()} ${gradi(s.attuale)}`).join(" · ")); if (F.energia) p.push(`CONSUMI ${num(F.energia.watt)} W`);
  impegni(F.agenda || {}).slice(0, 3).forEach(([q, e]) => p.push(`${q.toUpperCase()} ${e.ora || ""} ${e.titolo.toUpperCase()}`)); (F.avvisi || []).slice(0, 3).forEach(a => p.push(a.testo.toUpperCase()));
  const mezzo = p.join("     ///     ") + "     ///     ", n = Math.max(1, Math.ceil(200 / mezzo.length)), testo = mezzo.repeat(n * 2), s = $("nastro").firstChild;
  if (s.textContent !== testo) { s.textContent = testo; s.style.whiteSpace = "pre"; s.style.animationDuration = Math.round(mezzo.length * n / 6) + "s"; }
}
function riempi() { const v = $("vetro"), su = v.scrollTop; v.innerHTML = `<button id="chiudi" aria-label="Chiudi">✕</button><span class="tag">${R[aperta].t}</span>${R[aperta].a(F)}`; v.scrollTop = su; }
function apri(id, x, y) { if (!R[id] || !R[id].c(F)) return; aperta = id; const v = $("vetro"); $("velo").classList.add("su"); riempi(); v.scrollTop = 0;
  const r = v.getBoundingClientRect(); v.style.setProperty("--x", (x - r.left) + "px"); v.style.setProperty("--y", (y - r.top) + "px"); v.style.animation = "none"; v.offsetWidth; v.style.animation = ""; $("chiudi").focus({preventScroll: true}); }
function chiudi() { const id = aperta; aperta = null; $("velo").classList.remove("su"); document.querySelector(`[data-id="${id}"]`)?.focus({preventScroll: true}); }
document.addEventListener("click", e => {
  const q = e.target.closest(".riq"), t = e.target.closest("button");
  if (q) return apri(q.dataset.id, e.clientX || innerWidth / 2, e.clientY || innerHeight / 2);
  if (e.target.id === "velo" || t?.id === "chiudi") return chiudi();
  if (t?.dataset.frase) { sblocca(); return chiedi(t.dataset.frase); }
  if (t?.dataset.modo) { manda("/comando", {azione: "modalita", valore: t.dataset.modo}).then(aggiorna); return; }
  if (t?.dataset.t) { const n = t.dataset.s, c = F.casa; attese[n] = Math.max(c.minima, Math.min(c.massima, (attese[n] ?? c.stanze[n].obiettivo) + Number(t.dataset.t))); clearTimeout(tAttese); tAttese = setTimeout(mandaGradi, 1500); riempi(); }
});
addEventListener("keydown", e => { if (e.key === "Escape" && aperta) chiudi(); });
async function mandaGradi() { const p = attese; dici("Un attimo…");
  try { const d = await (await manda("/casa", {stanze: p})).json(); if (d.casa) F.casa = d.casa; dici(d.testo); } catch (_) { dici("Il server non risponde."); } attese = {}; disegna(); }
async function aggiorna() { try { const r = await fetch("/finestre"); if (!r.ok) throw 0; F = await r.json(); disegna(); } catch (_) { if (!F.servizi) dici("Jarvis non risponde: controlla che sia acceso sul computer."); } }
aggiorna(); setInterval(() => document.hidden || aggiorna(), 10000); document.addEventListener("visibilitychange", () => document.hidden || aggiorna());
setInterval(async () => { if (document.hidden) return; try { stato = (await (await fetch("/interazione")).json()).stato || "riposo"; } catch (_) {} }, 1500);
const ora = () => { const d = new Date(); $("ora").textContent = String(d.getHours()).padStart(2, "0") + ":" + String(d.getMinutes()).padStart(2, "0"); }; ora(); setInterval(ora, 5000);

// ------------------------------------------------------------------ parlare
let ac = null, sorgente = null, voce = true; try { voce = localStorage.getItem("jarvis_voce") !== "no"; } catch (_) {}
const dici = t => { $("risposta").className = ""; $("risposta").textContent = t; };
function sblocca() { try { ac = ac || new (window.AudioContext || window.webkitAudioContext)(); if (ac.state === "suspended") ac.resume(); } catch (_) {} }
function zitto() { try { sorgente && sorgente.stop(); } catch (_) {} sorgente = null; if (locale === "parla") locale = ""; }
const segnaVoce = () => { $("voce").textContent = voce ? "🔊" : "🔇"; }; segnaVoce();
$("voce").onclick = () => { voce = !voce; try { localStorage.setItem("jarvis_voce", voce ? "si" : "no"); } catch (_) {} segnaVoce(); if (!voce) zitto(); };
async function parla(pezzi) {
  zitto(); if (!voce || !ac) return; const mio = parla.n = (parla.n || 0) + 1;
  const audio = pezzi.map(t => manda("/tts", {text: t}).then(r => r.ok ? r.arrayBuffer() : null).catch(() => null));      // il primo pezzo è corto: parte subito
  for (const a of audio) { const b = await a; if (!b || mio !== parla.n || !voce) return; let buf; try { buf = await ac.decodeAudioData(b); } catch (_) { return; } if (mio !== parla.n) return;
    await new Promise(fine => { sorgente = ac.createBufferSource(); sorgente.buffer = buf; sorgente.connect(ac.destination); sorgente.onended = fine; locale = "parla"; sorgente.start(); }); }
  if (mio === parla.n) locale = "";
}
async function chiedi(q) { dici("…"); locale = "elabora"; try { const d = await (await manda("/chat", {message: q})).json(); locale = ""; dici(d.reply || "Nessuna risposta."); parla(d.pezzi || [d.reply]); } catch (_) { locale = ""; dici("Jarvis non risponde: controlla che sia acceso sul computer."); } aggiorna(); }
$("barra").onsubmit = e => { e.preventDefault(); sblocca(); const q = $("q").value.trim(); if (q) { $("q").value = ""; $("q").blur(); chiedi(q); } };
const SR = window.SpeechRecognition || window.webkitSpeechRecognition, MIC = !!SR && isSecureContext; let rec = null; $("mic").hidden = !MIC;
function ascolta() {
  sblocca(); if (locale === "parla") { parla.n++; return zitto(); }
  if (!MIC) { $("q").focus(); return dici("Scrivi, o usa il microfono della tastiera."); } if (rec) return rec.stop();
  rec = new SR(); rec.lang = "it-IT"; rec.interimResults = true; rec.onstart = () => { locale = "ascolto"; dici("Ti ascolto…"); };
  rec.onresult = e => { const t = [...e.results].map(r => r[0].transcript).join(""); dici(t); if (e.results[e.results.length - 1].isFinal) { rec.stop(); chiedi(t); } };
  rec.onerror = () => dici("Non ti ho sentito, riprova."); rec.onend = () => { rec = null; if (locale === "ascolto") locale = ""; }; rec.start();
}
$("mic").onclick = $("globo").onclick = ascolta; $("globo").onkeydown = e => { if (e.key === "Enter") ascolta(); };

// ------------------------------------------------------------------ grafica: pavimento, orbite, globo, casa
const calmo = matchMedia("(prefers-reduced-motion:reduce)").matches, tela = c => { const d = Math.min(2, devicePixelRatio || 1), w = c.clientWidth, h = c.clientHeight; if (c.width !== Math.round(w * d) || c.height !== Math.round(h * d)) { c.width = Math.round(w * d); c.height = Math.round(h * d); c._nuova = true; } const g = c.getContext("2d"); g.setTransform(d, 0, 0, d, 0, 0); return [g, w, h]; };
const PUNTI = Array.from({length: 300}, (_, i) => { const y = 1 - 2 * (i + .5) / 300, r = Math.sqrt(1 - y * y), a = i * 2.39996; return [Math.cos(a) * r, y, Math.sin(a) * r]; });
function pavimento() { const [g, w, h] = tela($("sfondo")), o = h * .58; if (!$("sfondo")._nuova && pavimento.rgb === RGB) return; $("sfondo")._nuova = false; pavimento.rgb = RGB;
  const s = g.createRadialGradient(w / 2, h * .4, 0, w / 2, h * .4, Math.max(w, h) * .75); s.addColorStop(0, "#0a2238"); s.addColorStop(.55, "#04101c"); s.addColorStop(1, "#01040a"); g.fillStyle = s; g.fillRect(0, 0, w, h);
  g.lineWidth = 1; for (let i = 1; i < 26; i++) { const y = o + (h - o) * (i / 25) ** 2.2; g.strokeStyle = `rgba(${RGB},${.03 + .12 * i / 25})`; g.beginPath(); g.moveTo(0, y); g.lineTo(w, y); g.stroke(); }
  for (let i = -22; i <= 22; i++) { const l = g.createLinearGradient(0, o, 0, h); l.addColorStop(0, `rgba(${RGB},0)`); l.addColorStop(1, `rgba(${RGB},.16)`); g.strokeStyle = l; g.beginPath(); g.moveTo(w / 2 + i * 12, o); g.lineTo(w / 2 + i * Math.max(90, w / 9), h); g.stroke(); } }
function globo(t) { const [g, w] = tela($("globo")), s = locale || stato, su = s !== "riposo", c = w / 2, R0 = w * .29 * (s === "parla" ? 1 + .06 * Math.abs(Math.sin(t * 7)) : s === "ascolto" ? 1 + .03 * Math.sin(t * 5) : 1), v = su ? 1.6 : .5; g.clearRect(0, 0, w, w);
  const a = g.createRadialGradient(c, c, 0, c, c, w / 2); a.addColorStop(0, `rgba(${RGB},${su ? .6 : .38})`); a.addColorStop(1, `rgba(${RGB},0)`); g.fillStyle = a; g.fillRect(0, 0, w, w);
  const co = Math.cos(t * v), si = Math.sin(t * v); for (const [x, y, z] of PUNTI) { const X = x * co - z * si, Z = x * si + z * co, k = (Z + 1.3) / 2.3; g.fillStyle = `rgba(200,232,255,${.15 + .75 * Math.max(0, k)})`; g.fillRect(c + X * R0, c + y * R0, 1 + k, 1 + k); }
  g.lineCap = "round"; const arco = (r, da, quanto, col, l) => { g.strokeStyle = col; g.lineWidth = l; g.beginPath(); g.arc(c, c, r, da, da + quanto); g.stroke(); };
  for (let i = 0; i < 3; i++) arco(R0 * 1.24, t * .5 + i * 2.09, 1.2, "rgba(160,215,255,.65)", 1.4); arco(R0 * 1.31, -t * .8, .75, "#ff3b30", 2);
  g.save(); g.translate(c, c); g.rotate(-.18); g.strokeStyle = "rgba(255,154,94,.85)"; g.lineWidth = 1.3; g.beginPath(); g.ellipse(0, 0, R0 * 1.12, R0 * .34, 0, 0, 7); g.stroke(); g.restore();
  g.strokeStyle = `rgba(${RGB},.6)`; g.lineWidth = 1; for (let i = 0; i < 60; i++) if (i % 20 < 16) { const q = i / 60 * 6.283 - t * .15, l = i % 5 ? 3 : 7; g.beginPath(); g.moveTo(c + Math.cos(q) * R0 * 1.46, c + Math.sin(q) * R0 * 1.46); g.lineTo(c + Math.cos(q) * (R0 * 1.46 + l), c + Math.sin(q) * (R0 * 1.46 + l)); g.stroke(); }
  const T = R0 * .3; g.shadowColor = `rgb(${RGB})`; g.shadowBlur = 16; g.strokeStyle = "#eaf6ff"; g.lineWidth = 3; g.lineJoin = "round"; g.beginPath(); g.moveTo(c - T, c - T * .6); g.lineTo(c + T, c - T * .6); g.lineTo(c, c + T); g.closePath(); g.stroke(); g.shadowBlur = 0; }

// la pianta: quella scritta in pianta.txt o le stanze messe in fila, come interfaccia/pianta.py
const piatta = s => s.toLowerCase().normalize("NFKD").replace(/[^a-z0-9]+/g, " ").trim(); let giro = -.6, tocco = 0, zone = [], presa = null, esplosa = false, apre = 0;   // apre: 0 = casa intera, 1 = divisa nelle stanze (doppio tocco)
function pianta() { const nomi = Object.entries((F.casa || {}).stanze || {}).filter(([, s]) => s.attuale != null || s.obiettivo != null || s.luci).map(x => x[0]); let st = (F.pianta || []).map(s => ({...s, nome: nomi.find(n => piatta(n) === piatta(s.nome)) || s.nome}));
  if (!st.length) { const l = nomi.length ? nomi.slice(0, 12) : ["Soggiorno", "Cucina", "Camera", "Bagno", "Studio"], per = l.length === 1 ? 1 : l.length <= 6 ? 2 : l.length <= 9 ? 3 : 4, n = Math.ceil(l.length / per), alto = n > 2 ? 300 : 420;
    for (let i = 0; i < n; i++) { const r = l.slice(i * per, i * per + per), pesi = r.map((_, j) => (i + j) % 2 ? 1 : 1.25), u = 900 / pesi.reduce((a, b) => a + b); let x = 0; r.forEach((nome, j) => { st.push({nome, x0: x, x1: x + pesi[j] * u, y0: i * alto, y1: (i + 1) * alto}); x += pesi[j] * u; }); } }
  const x0 = Math.min(...st.map(s => s.x0)), y0 = Math.min(...st.map(s => s.y0)), X = Math.max(...st.map(s => s.x1)) - x0, Y = Math.max(...st.map(s => s.y1)) - y0, k = 868 / Math.max(X, Y);
  return {L: X * k + 52, P: Y * k + 52, st: st.map(s => ({nome: s.nome, x0: 33 + (s.x0 - x0) * k, x1: 19 + (s.x1 - x0) * k, y0: 33 + (s.y0 - y0) * k, y1: 19 + (s.y1 - y0) * k}))}; }
function casa(t, dt) { const [g, w, h] = tela($("casa")); g.clearRect(0, 0, w, h); if (t - tocco > 3 && !presa && !calmo && !esplosa) giro += dt * .12;
  apre = calmo ? +esplosa : Math.max(0, Math.min(1, apre + (esplosa ? dt : -dt) / .75)); const E = apre * apre * (3 - 2 * apre); if (esplosa && !presa && t - tocco > .1) giro += (Math.round(giro / 6.2832) * 6.2832 - giro) * Math.min(1, dt * 5);
  const {L, P, st} = pianta(), yc = P / 2, stretto = w < 520, S = Math.min(w / (stretto ? 1240 : 1660), h / (stretto ? 1060 : 1130)) * (1 - .17 * E), inc = (stretto ? .85 : .5) + E * (stretto ? .1 : .3), cg = Math.cos(giro), sg = Math.sin(giro), ci = Math.cos(inc), si = Math.sin(inc), tetto = y => 230 + 230 * (1 - Math.abs(y - yc) / yc);
  const p = (x, y, z) => { x -= L / 2; y = yc - y; z -= 230; const X = x * cg - y * sg, Y = x * sg + y * cg, k = 2600 / (2600 + Y * ci - z * si) * S; return [w / 2 + X * k, h * (.5 - .035 * E) - (z * ci + Y * si) * k]; };
  const linea = (a, b) => { const A = p(...a), B = p(...b); g.moveTo(...A); g.lineTo(...B); }, tratto = (col, l, f) => { g.strokeStyle = col; g.lineWidth = l; g.beginPath(); f(); g.stroke(); }, cerchio = (cx, cy, r, z) => { for (let i = 0; i <= 48; i++) { const q = i / 48 * 6.2832, A = p(cx + Math.cos(q) * r, cy + Math.sin(q) * r, z); i ? g.lineTo(...A) : g.moveTo(...A); } };
  tratto(`rgba(${RGB},.35)`, 1, () => cerchio(L / 2, yc, 760, -40)); for (let i = 0; i < 72; i++) { const q = i / 72 * 6.2832 + t * .03, r = i % 9 ? 730 : 700; tratto(i % 9 ? `rgba(${RGB},.4)` : "#ff3b30", i % 9 ? 1 : 2, () => linea([L / 2 + Math.cos(q) * 760, yc + Math.sin(q) * 760, -40], [L / 2 + Math.cos(q) * r, yc + Math.sin(q) * r, -40])); }
  g.globalAlpha = 1 - E; if (E < 1) { tratto(`rgba(${RGB},.22)`, 1, () => { for (let x = 90; x < L - 20; x += 90) { linea([x, 0, 230], [x, yc, 460]); linea([x, yc, 460], [x, P, 230]); } });
  g.shadowColor = `rgb(${RGB})`; g.shadowBlur = 7; tratto(`rgba(${RGB},.85)`, 1.4, () => { for (const x of [0, L]) { linea([x, 0, 0], [x, 0, 230]); linea([x, P, 0], [x, P, 230]); linea([x, 0, 230], [x, yc, 460]); linea([x, yc, 460], [x, P, 230]); linea([x, 0, 0], [x, P, 0]); }
    for (const y of [0, P]) { linea([0, y, 0], [L, y, 0]); linea([0, y, 230], [L, y, 230]); } linea([0, yc, 460], [L, yc, 460]); }); g.shadowBlur = 0; } g.globalAlpha = 1; zone = [];
  const dati = (F.casa || {}).stanze || {}, piccole = st.length > 6 || stretto;
  for (const s of st) { const mx = ((s.x0 + s.x1) / 2 - L / 2) * .3 * E, my = ((s.y0 + s.y1) / 2 - yc) * .42 * E; s.x0 += mx; s.x1 += mx; s.y0 += my; s.y1 += my; const d = dati[s.nome] || {}, a = [[s.x0, s.y0], [s.x1, s.y0], [s.x1, s.y1], [s.x0, s.y1]], cx = (s.x0 + s.x1) / 2, cy = (s.y0 + s.y1) / 2, piano = () => { g.beginPath(); a.forEach((q, i) => i ? g.lineTo(...p(...q, 0)) : g.moveTo(...p(...q, 0))); g.closePath(); };
    if (d.accese) { piano(); g.fillStyle = "rgba(255,200,90,.16)"; g.fill(); }
    if (d.scalda) { g.save(); piano(); g.fillStyle = "rgba(255,59,48,.12)"; g.fill(); g.clip(); const m = Math.hypot(s.x1 - s.x0, s.y1 - s.y0) / 2; for (let i = 0; i < 3; i++) { const q = ((t / 5 + i * .13) % 1); tratto(`rgba(255,59,48,${.8 * (1 - q)})`, 2.5, () => cerchio(cx, cy, m * (1 - (1 - q) ** 2.2), 0)); } g.restore(); }
    tratto(d.scalda ? "rgba(255,120,120,.5)" : `rgba(${RGB},.36)`, 1, () => a.forEach((q, i) => { const n = a[(i + 1) % 4]; linea([...q, 0], [...n, 0]); if (E < 1) linea([...q, 0], [...q, tetto(q[1] - my) * (1 - E)]); }));
    if (E > 0) { g.globalAlpha = E; const lx = (s.x1 - s.x0) * .16, ly = (s.y1 - s.y0) * .16; tratto("#eaf6ff", 2, () => a.forEach(([x, y], i) => { const sx = i === 0 || i === 3 ? 1 : -1, sy = i < 2 ? 1 : -1; linea([x, y, 0], [x + sx * lx, y, 0]); linea([x, y, 0], [x, y + sy * ly, 0]); }));
      if (d.attuale != null) { const mi = (F.casa || {}).minima ?? 15, ma = (F.casa || {}).massima ?? 25, q = Math.max(.03, Math.min(1, (d.attuale - mi) / (ma - mi))), y = s.y1 - ly * .9, xa = s.x0 + lx, xb = s.x1 - lx;   // il livello: dai gradi minimi ai massimi
        tratto(`rgba(${RGB},.3)`, 3, () => linea([xa, y, 0], [xb, y, 0])); tratto(d.scalda ? "#ff3b30" : `rgb(${RGB})`, 3, () => linea([xa, y, 0], [xa + (xb - xa) * q, y, 0])); } g.globalAlpha = 1; }
    s.c = p(cx, cy, 120 - 100 * E); s.d = d; }
  g.textAlign = "center"; g.textBaseline = "middle"; for (const s of st) { const [x, y] = s.c, f = piccole ? 9 : 12, nome = s.nome.toUpperCase().slice(0, 16); g.font = `700 ${f}px Orbitron,monospace`; const l = g.measureText(nome).width + 12; g.fillStyle = "rgba(255,59,48,.88)"; g.fillRect(x - l / 2, y - f * 2.2, l, f * 1.7); g.fillStyle = "#fff"; g.fillText(nome, x, y - f * 1.32);
    if (s.d.attuale != null) { g.font = `800 ${piccole ? 15 : 23}px Orbitron,monospace`; g.shadowColor = `rgb(${RGB})`; g.shadowBlur = 10; g.fillText(gradi(s.d.attuale), x, y + (piccole ? 7 : 11)); g.shadowBlur = 0; } zone.push([x, y]); }
  if (E > .6) { g.globalAlpha = (E - .6) / .4; g.font = "600 10px monospace"; for (const s of st) { const x = [s.d.obiettivo != null && !piccole ? "→ " + gradi(s.d.obiettivo) : "", s.d.accese ? (s.d.accese > 1 ? s.d.accese + " luci accese" : "luce accesa") : ""].filter(Boolean).join("  "); g.fillStyle = s.d.scalda ? "#ff9a5e" : "#8fd0ff"; if (x) g.fillText(x, s.c[0], s.c[1] + (piccole ? 34 : 32)); } g.globalAlpha = 1; }
  if (F.casa && !aiuto.fatto) { g.font = "11px monospace"; g.fillStyle = "#7fa6c8"; g.fillText("doppio tocco: apri le stanze", w / 2, h - 8); }
  if (!F.casa) { g.font = "12px monospace"; g.fillStyle = "#7fa6c8"; g.fillText("CASA DA COLLEGARE", w / 2, h - 12); } }
const aiuto = {fatto: false, ultimo: 0, timer: 0}; try { aiuto.fatto = localStorage.getItem("stanze") === "1"; } catch (_) {}
const C = $("casa"); C.onpointerdown = e => { presa = {x: e.clientX, x0: e.clientX, y0: e.clientY}; tocco = performance.now() / 1000; C.setPointerCapture(e.pointerId); };
C.onpointermove = e => { if (presa) { giro += (e.clientX - presa.x) * .008; presa.x = e.clientX; tocco = performance.now() / 1000; } };
// un tocco = la finestra CASA (dopo un attimo, per vedere se ne arriva un altro); due tocchi = la casa si apre nelle stanze o si ricompone
C.onpointerup = e => { const fermo = presa && Math.hypot(e.clientX - presa.x0, e.clientY - presa.y0) < 12, x = e.clientX, y = e.clientY; presa = null; if (!fermo || !F.casa) return; clearTimeout(aiuto.timer);
  if (performance.now() - aiuto.ultimo < 330) { aiuto.ultimo = 0; esplosa = !esplosa; aiuto.fatto = true; try { localStorage.setItem("stanze", "1"); } catch (_) {} return; }
  aiuto.ultimo = performance.now(); aiuto.timer = setTimeout(() => apri("casa", x, y), 340); };
C.onpointercancel = () => { presa = null; };
let prima = 0; function quadro(ms) { const t = ms / 1000; if (!document.hidden && t - prima > .03) { const dt = Math.min(.1, t - prima); prima = t; pavimento(); globo(calmo ? 1 : t); if (!aperta || innerWidth > 980) casa(t, dt); } requestAnimationFrame(quadro); } requestAnimationFrame(quadro);
