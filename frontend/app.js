/* Saathi front end: voice in (Web Speech API), typed/dictated fallback, voice out. No build step. */
const $ = (id) => document.getElementById(id);
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
const SPEECH_LANG = { en: "en-IN", hi: "hi-IN", ml: "ml-IN" };
const SAMPLES = {
  en: ["Ramesh 500 rupees rice credit", "Ramesh gave 300", "Who owes me?", "Remind Ramesh", "Anil 200 credit", "Undo", "Today summary"],
  hi: ["रमेश 500 रुपये उधार", "रमेश ने 300 दिए", "किस पर बाकी है", "आज का हिसाब", "पूर्ववत"],
  ml: ["രമേഷ് 500 രൂപ കടം", "രമേഷ് 300 തന്നു", "ആരൊക്കെ തരാനുണ്ട്", "ഇന്ന്", "ഒഴിവാക്കൂ"],
};
const UI = {
  en: { tap: "Tap and speak", listening: "Listening… tap to stop", thinking: "Thinking…", speaking: "Speaking… tap to interrupt",
        nohear: "I did not hear anything. Tap and try again.", copied: "Copied", empty: "No customers yet." },
  hi: { tap: "दबाइए और बोलिए", listening: "सुन रहा हूँ… रोकने के लिए दबाइए", thinking: "सोच रहा हूँ…", speaking: "बोल रहा हूँ… रोकने के लिए दबाइए",
        nohear: "कुछ सुनाई नहीं दिया। फिर से दबाइए।", copied: "कॉपी हुआ", empty: "अभी कोई ग्राहक नहीं।" },
  ml: { tap: "തൊട്ട് പറയൂ", listening: "കേൾക്കുന്നു… നിർത്താൻ തൊടൂ", thinking: "ആലോചിക്കുന്നു…", speaking: "പറയുന്നു… നിർത്താൻ തൊടൂ",
        nohear: "ഒന്നും കേട്ടില്ല. വീണ്ടും തൊടൂ.", copied: "കോപ്പി ചെയ്തു", empty: "ഇതുവരെ ആരുമില്ല." },
};
const LANG_NAMES = { en: "English", hi: "हिन्दी", ml: "മലയാളം" };
const state = {
  lang: localStorage.getItem("lang") || "en",
  sid: localStorage.getItem("sid") || ("s" + Math.random().toString(36).slice(2, 10)),
  speak: localStorage.getItem("speak") !== "off",
  rec: null, recorder: null, serverAsr: false, forceServer: localStorage.getItem("forceServer") === "1", listening: false, lastReply: "", heardText: "",
};
localStorage.setItem("sid", state.sid);
const ui = () => UI[state.lang];
const inr = (n) => Number(n).toLocaleString("en-IN");

async function api(path, opts) {
  const r = await fetch(path, opts);
  if (!r.ok) throw new Error(path + " " + r.status);
  return r.json();
}
function banner(msg) { const b = $("banner"); b.textContent = msg || ""; b.hidden = !msg; }
function setMic(s, label) { $("mic").dataset.state = s; $("mic-status").textContent = label || ui().tap; }

/* ---------- voice out ---------- */
function speak(text) {
  if (!state.speak || !("speechSynthesis" in window)) return Promise.resolve();
  return new Promise((resolve) => {
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = SPEECH_LANG[state.lang]; u.rate = 0.9;
    u.onend = u.onerror = () => { if ($("mic").dataset.state === "speaking") setMic("idle"); resolve(); };
    setMic("speaking", ui().speaking);
    speechSynthesis.speak(u);
  });
}
function voiceHint() {
  if (!("speechSynthesis" in window)) { $("voice-hint").textContent = "This browser cannot speak replies. Replies still show on screen."; return; }
  const has = speechSynthesis.getVoices().some((v) => v.lang.toLowerCase().startsWith(state.lang));
  $("voice-hint").textContent = has ? "" : "No " + LANG_NAMES[state.lang] + " voice on this device. Replies show on screen; install a voice in system settings for audio.";
}

/* ---------- voice in ---------- */
// Two engines: the browser's own recognition (free, Chrome/Edge on desktop and Android), and
// server speech (record here, transcribe on the server; works in any browser, needs ASR_API_KEY).
const IOS = /iP(hone|ad|od)/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
const SR_ERRORS = {
  "network": "The browser could not reach its speech service. Check the internet, VPN or firewall.",
  "service-not-allowed": "This browser does not allow its speech service here.",
  "language-not-supported": "This browser has no speech recognition for this language.",
  "not-allowed": "Microphone is blocked. Allow it in the browser's site settings.",
  "audio-capture": "No microphone was found.",
};
function useServer() { return state.serverAsr && (state.forceServer || !SR || IOS); }

function setupRecognition() {
  if (!window.isSecureContext) banner("The microphone only works on https or localhost. Open the app from a secure link.");
  else if (!SR && !state.serverAsr) banner("This browser has no built-in speech recognition. Use Chrome on a laptop or Android, set ASR_API_KEY for server speech, or type below.");
  if (!SR) return;
  state.rec = new SR();
  state.rec.interimResults = true; state.rec.continuous = false; state.rec.maxAlternatives = 1;
  state.rec.onresult = (e) => {
    let txt = "", final = false;
    for (const r of e.results) { txt += r[0].transcript; if (r.isFinal) final = true; }
    state.heardText = txt; showHeard(txt);
    if (final) { state.rec.stop(); sendTurn(txt); }
  };
  state.rec.onerror = (e) => {
    state.listening = false; setMic("idle");
    if (e.error === "no-speech") { $("reply").textContent = ui().nohear; return; }
    if (e.error === "aborted") return;
    if (state.serverAsr && ["network", "service-not-allowed", "language-not-supported"].includes(e.error)) {
      state.forceServer = true; localStorage.setItem("forceServer", "1");
      banner("Browser speech failed (" + e.error + "). Switched to server speech: tap the mic again."); return;
    }
    banner((SR_ERRORS[e.error] || "Speech error.") + " [" + e.error + "] You can still type below." +
      (state.serverAsr ? "" : " Server speech is off (ASR_API_KEY not set)."));
    focusText();
  };
  state.rec.onend = () => { state.listening = false; if ($("mic").dataset.state === "listening") setMic("idle"); };
}
function toggleMic() {
  if ("speechSynthesis" in window) speechSynthesis.cancel();
  if (useServer()) return serverToggle();
  if (!state.rec) { banner("No speech engine available here. Type below."); focusText(); return; }
  if (state.listening) { state.rec.stop(); return; }
  banner(""); showHeard("");
  state.rec.lang = SPEECH_LANG[state.lang];
  try { state.rec.start(); state.listening = true; setMic("listening", ui().listening); } catch (_) { /* already started */ }
}

async function serverToggle() {
  if (state.recorder && state.recorder.state === "recording") { state.recorder.stop(); return; }
  if (!navigator.mediaDevices || !window.MediaRecorder) { banner("This browser cannot record audio. Type below."); return; }
  banner(""); showHeard("");
  let stream;
  try { stream = await navigator.mediaDevices.getUserMedia({ audio: true }); }
  catch (e) { banner("Microphone unavailable (" + e.name + "). Allow it in site settings, or type below."); return; }
  const mime = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg"].find((m) => MediaRecorder.isTypeSupported(m)) || "";
  const rec = new MediaRecorder(stream, mime ? { mimeType: mime } : {});
  const chunks = [];
  rec.ondataavailable = (e) => { if (e.data && e.data.size) chunks.push(e.data); };
  rec.onstop = async () => {
    stopVad(); stream.getTracks().forEach((t) => t.stop());
    const blob = new Blob(chunks, { type: rec.mimeType || mime || "audio/webm" });
    if (blob.size < 1500) { $("reply").textContent = ui().nohear; setMic("idle"); return; }
    setMic("thinking", ui().thinking);
    try {
      const r = await fetch("/api/transcribe?lang=" + state.lang, { method: "POST", headers: { "content-type": blob.type }, body: blob });
      const d = await r.json();
      if (!r.ok) throw new Error(d.detail || r.status);
      if (!d.text) { $("reply").textContent = ui().nohear; setMic("idle"); return; }
      showHeard(d.text); await sendTurn(d.text);
    } catch (e) { banner("Server speech failed: " + e.message + ". You can type below."); setMic("idle"); }
  };
  state.recorder = rec; rec.start(); setMic("listening", ui().listening);
  startVad(stream, rec);
}
// Stop recording by itself after a pause in speech (or after 12 s). Tapping the mic also stops.
function startVad(stream, rec) {
  stopVad();
  const t0 = Date.now(); let spoke = false, lastLoud = t0;
  try {
    const ctx = new (window.AudioContext || window.webkitAudioContext)(); ctx.resume && ctx.resume();
    const an = ctx.createAnalyser(); an.fftSize = 1024; ctx.createMediaStreamSource(stream).connect(an);
    const buf = new Uint8Array(an.fftSize); state.vadCtx = ctx;
    state.vad = setInterval(() => {
      an.getByteTimeDomainData(buf);
      let sum = 0; for (const v of buf) { const x = (v - 128) / 128; sum += x * x; }
      const now = Date.now();
      if (Math.sqrt(sum / buf.length) > 0.03) { spoke = true; lastLoud = now; }
      if ((spoke && now - lastLoud > 1300) || now - t0 > 12000 || (!spoke && now - t0 > 7000)) { if (rec.state === "recording") rec.stop(); }
    }, 120);
  } catch (_) { state.vad = setTimeout(() => { if (rec.state === "recording") rec.stop(); }, 8000); }
}
function stopVad() {
  clearInterval(state.vad); clearTimeout(state.vad); state.vad = null;
  if (state.vadCtx) { state.vadCtx.close().catch(() => {}); state.vadCtx = null; }
}
function showHeard(t) { $("heard").hidden = !t; $("heard").textContent = t ? "“" + t + "”" : ""; }
function focusText() { $("text").focus({ preventScroll: true }); }

/* ---------- conversation ---------- */
async function sendTurn(text) {
  text = (text || "").trim(); if (!text) return;
  showHeard(text); setMic("thinking", ui().thinking); $("text").value = "";
  try {
    const res = await api("/api/turn", { method: "POST", headers: { "content-type": "application/json" },
      body: JSON.stringify({ text, lang: state.lang, session_id: state.sid }) });
    render(res);
    await speak(res.reply);
  } catch (e) { banner("Could not reach Saathi. Check the connection and try again."); }
  if ($("mic").dataset.state !== "listening") setMic("idle");
}
function render(res) {
  state.lastReply = res.reply; $("reply").textContent = res.reply;
  const c = res.card, card = $("card");
  card.hidden = !c;
  if (c) {
    const label = { credit: { en: "Credit", hi: "उधार", ml: "കടം" }, payment: { en: "Paid", hi: "जमा", ml: "പണം" }, sale: { en: "Cash sale", hi: "नकद", ml: "ക്യാഷ്" } };
    const pill = $("card-type"); pill.textContent = (label[c.type] || {})[state.lang] || c.type; pill.className = "pill " + c.type;
    $("card-amount").innerHTML = "<small>₹</small>" + inr(c.amount || 0);
    $("card-name").textContent = c.customer || ""; $("card-item").textContent = c.item || "";
    $("card-large").hidden = !c.large;
  }
  const box = $("choices"); box.innerHTML = "";
  (res.choices || []).forEach((ch) => {
    const b = document.createElement("button"); b.type = "button"; b.textContent = ch.label;
    if (ch.value === "yes") b.className = "yes"; if (ch.value === "no") b.className = "no";
    b.onclick = () => sendTurn(ch.value); box.appendChild(b);
  });
  const rem = $("reminder"); rem.hidden = !res.reminder;
  if (res.reminder) { $("rem-msg").textContent = res.reminder.message; $("rem-wa").href = res.reminder.wa_link; }
  $("undo").hidden = !res.undo || res.state !== "IDLE";
  if (res.open_tab) loadTab(res.open_tab, false);
  if (res.state === "IDLE" && res.saved_id) { loadTab("ledger", false); }
}

/* ---------- tabs ---------- */
function showTab(name) {
  document.querySelectorAll(".tab").forEach((t) => (t.hidden = t.id !== "tab-" + name));
  document.querySelectorAll("#tabs button").forEach((b) => b.setAttribute("aria-current", b.dataset.tab === name ? "page" : "false"));
  if (name !== "talk") loadTab(name, true);
}
async function loadTab(name, visible) {
  try {
    if (name === "ledger") {
      const d = await api("/api/ledger"); const ul = $("ledger-list"); ul.innerHTML = "";
      if (!d.customers.length) ul.innerHTML = "<li>" + ui().empty + "</li>";
      d.customers.forEach((c) => ul.appendChild(row(c.name, c.note, c.balance)));
    } else if (name === "dues") {
      const d = await api("/api/dues"); const ul = $("dues-list"); ul.innerHTML = "";
      if (!d.dues.length) ul.innerHTML = "<li>" + ui().empty + "</li>";
      d.dues.forEach((c) => ul.appendChild(row(c.name, c.note, c.balance)));
    } else if (name === "today") {
      const d = await api("/api/summary");
      $("today").innerHTML = [["Sales", d.sales], ["New credit", d.credit], ["Collected", d.collected], ["Cash sales", d.cash_sales]]
        .map(([k, v]) => `<div><b>₹${inr(v)}</b><span>${k}</span></div>`).join("");
    }
  } catch (_) { if (visible) banner("Could not load this page."); }
}
function row(name, note, bal) {
  const li = document.createElement("li");
  const left = document.createElement("span"); left.className = "nm"; left.textContent = name;
  if (note) { const n = document.createElement("span"); n.className = "nt"; n.textContent = note; left.appendChild(n); }
  const right = document.createElement("span"); right.className = "bal " + (bal > 0 ? "owed" : "clear");
  right.textContent = bal > 0 ? "₹" + inr(bal) : "₹0"; li.append(left, right); return li;
}

/* ---------- setup ---------- */
function renderLangs() {
  const box = $("langs"); box.innerHTML = "";
  Object.entries(LANG_NAMES).forEach(([code, name]) => {
    const b = document.createElement("button"); b.type = "button"; b.textContent = name; b.setAttribute("aria-pressed", code === state.lang);
    b.onclick = () => { state.lang = code; localStorage.setItem("lang", code); renderLangs(); renderSamples(); setMic("idle"); voiceHint(); greet(); };
    box.appendChild(b);
  });
  document.documentElement.lang = state.lang;
}
function renderSamples() {
  const box = $("sample-list"); box.innerHTML = "";
  SAMPLES[state.lang].forEach((s) => { const b = document.createElement("button"); b.type = "button"; b.textContent = s; b.onclick = () => sendTurn(s); box.appendChild(b); });
}
async function greet() { try { $("reply").textContent = (await api("/api/greeting?lang=" + state.lang)).reply; } catch (_) {} }

async function init() {
  try {
    const st = await api("/api/status");
    $("shop").textContent = st.shop; state.serverAsr = !!st.asr_server;
    $("ai-note").textContent = "Voice ledger · server speech: " + (st.asr_server ? "on" : "key not set");
  } catch (_) { banner("Could not reach the Saathi server."); }
  renderLangs(); renderSamples(); setupRecognition(); greet(); setMic("idle");
  if ("speechSynthesis" in window) { speechSynthesis.onvoiceschanged = voiceHint; voiceHint(); }
  $("speak-toggle").checked = state.speak;
  $("speak-toggle").onchange = (e) => { state.speak = e.target.checked; localStorage.setItem("speak", state.speak ? "on" : "off"); if (!state.speak) speechSynthesis.cancel(); };
  $("mic").onclick = toggleMic;
  const fs = $("force-server"); fs.checked = state.forceServer; fs.disabled = !state.serverAsr;
  $("force-server-note").textContent = state.serverAsr ? "" : "Needs ASR_API_KEY on the server.";
  fs.onchange = (e) => { state.forceServer = e.target.checked; localStorage.setItem("forceServer", e.target.checked ? "1" : "0"); };
  $("typed").onsubmit = (e) => { e.preventDefault(); sendTurn($("text").value); focusText(); };
  $("undo").onclick = () => sendTurn("undo");
  $("rem-copy").onclick = async () => { try { await navigator.clipboard.writeText($("rem-msg").textContent); $("rem-copy").textContent = ui().copied; } catch (_) {} };
  $("play-summary").onclick = () => sendTurn("summary");
  $("reset-demo").onclick = async () => { await api("/api/demo/reset", { method: "POST" }); banner("Demo data restored."); };
  $("delete-data").onclick = async () => { if (confirm("Delete every customer and entry? This cannot be undone.")) { await api("/api/data", { method: "DELETE" }); banner("All data deleted."); } };
  document.querySelectorAll("#tabs button").forEach((b) => (b.onclick = () => showTab(b.dataset.tab)));
  if (!localStorage.getItem("consent")) { $("consent").hidden = false; }
  $("consent-yes").onclick = () => { localStorage.setItem("consent", "yes"); $("consent").hidden = true; };
}
init();
