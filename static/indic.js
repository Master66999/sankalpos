/* Shared Indian-Language Studio Drawer — Sarvam Mayura v1 + Transliterate + Identify + Bulbul v3 */
(() => {
  const LANGS = [
    ["hi-IN", "हिन्दी (Hindi)"],
    ["mr-IN", "मराठी (Marathi)"],
    ["ta-IN", "தமிழ் (Tamil)"],
    ["te-IN", "తెలుగు (Telugu)"],
    ["bn-IN", "বাংলা (Bengali)"],
    ["kn-IN", "ಕನ್ನಡ (Kannada)"],
    ["gu-IN", "ગુજરાતી (Gujarati)"],
    ["ml-IN", "മലയാളം (Malayalam)"],
    ["pa-IN", "ਪੰਜਾਬੀ (Punjabi)"],
    ["od-IN", "ଓଡ଼ିଆ (Odia)"],
    ["en-IN", "English (India)"],
  ];

  const GREET = {
    "hi-IN": "नमस्ते — आपकी भाषा में तैयार",
    "mr-IN": "नमस्कार — तुमच्या भाषेत तयार",
    "ta-IN": "வணக்கம் — உங்கள் மொழியில் தயார்",
    "te-IN": "నమస్కారం — మీ భాషలో సిద్ధం",
    "bn-IN": "নমস্কার — আপনার ভাষায় প্রস্তুত",
    "kn-IN": "ನಮಸ್ಕಾರ — ನಿಮ್ಮ ಭಾಷೆಯಲ್ಲಿ ಸಿದ್ಧ",
    "gu-IN": "નમસ્તે — તમારી ભાષામાં તૈયાર",
    "ml-IN": "നമസ്കാരം — നിങ്ങളുടെ ഭാഷയിൽ തയ്യാർ",
    "pa-IN": "ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ — ਤੁਹਾਡੀ ਭਾਸ਼ਾ ਵਿੱਚ ਤਿਆਰ",
    "od-IN": "ନମସ୍କାର — ଆପଣଙ୍କ ଭାଷାରେ ପ୍ରସ୍ତୁତ",
    "en-IN": "Ready in Indian languages",
  };

  const saved = localStorage.getItem("sarvam_indic_lang") || "hi-IN";
  let currentLang = LANGS.some(([c]) => c === saved) ? saved : "hi-IN";

  const css = `
    #indic-fab {
      position: fixed; left: 16px; bottom: 16px; z-index: 95;
      display: inline-flex; align-items: center; gap: 8px;
      padding: 9px 14px; border-radius: 999px; cursor: pointer;
      background: #111827; color: #fff; border: 1px solid rgba(255,255,255,.22);
      box-shadow: 0 10px 28px -8px rgba(0,0,0,.42);
      font: 700 13px/1 system-ui, -apple-system, sans-serif;
    }
    #indic-fab:hover { transform: translateY(-1px); }
    #indic-fab .indic-dot { width: 8px; height: 8px; border-radius: 50%; background: #fb923c; }
    #indic-drawer {
      position: fixed; left: 16px; bottom: 62px; z-index: 96;
      width: min(370px, calc(100vw - 32px)); max-height: 76vh; overflow-y: auto;
      background: #ffffff; color: #111827; border: 1px solid #d1d5db;
      border-radius: 14px; padding: 14px; box-shadow: 0 22px 50px -14px rgba(0,0,0,.35);
      font: 500 13px/1.45 system-ui, -apple-system, sans-serif;
    }
    [data-theme="dark"] #indic-drawer { background: #141a24; color: #f1f5f9; border-color: #2d3748; }
    #indic-drawer.hidden { display: none; }
    #indic-drawer header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
    #indic-drawer h4 { margin: 0; font-size: 14px; font-weight: 800; }
    #indic-greet { font-size: 11.5px; opacity: .82; margin: 0 0 10px; }
    #indic-drawer select, #indic-drawer textarea {
      width: 100%; border: 1px solid #cbd5e1; border-radius: 8px; padding: 8px 10px;
      background: #f8fafc; color: #0f172a; font: inherit; margin-bottom: 8px;
    }
    [data-theme="dark"] #indic-drawer select, [data-theme="dark"] #indic-drawer textarea {
      background: #0f172a; color: #f8fafc; border-color: #334155;
    }
    .indic-btns { display: grid; grid-template-columns: repeat(2, 1fr); gap: 6px; margin-bottom: 8px; }
    .indic-btns button {
      border: 1px solid #cbd5e1; border-radius: 8px; padding: 7px 8px; cursor: pointer;
      background: #f1f5f9; color: #0f172a; font-weight: 700; font-size: 11.5px;
    }
    .indic-btns button.primary { background: #ea580c; color: #fff; border-color: #ea580c; }
    [data-theme="dark"] .indic-btns button:not(.primary) { background: #1e293b; color: #f1f5f9; border-color: #334155; }
    #indic-out {
      border-radius: 8px; padding: 9px 10px; background: #fff7ed; color: #1c1917;
      border-left: 3px solid #ea580c; white-space: pre-wrap; min-height: 36px; font-size: 12.5px;
    }
    [data-theme="dark"] #indic-out { background: rgba(234,88,12,.14); color: #ffedd5; }
    #indic-audio { width: 100%; height: 32px; margin-top: 8px; }
    #indic-close { border: 0; background: transparent; cursor: pointer; font-size: 18px; color: inherit; }
  `;

  function mount() {
    if (document.getElementById("indic-fab")) return;
    const style = document.createElement("style");
    style.textContent = css;
    document.head.appendChild(style);

    const fab = document.createElement("button");
    fab.id = "indic-fab";
    fab.type = "button";
    fab.innerHTML = `<span class="indic-dot"></span><span>अ · भाषा (${LANGS.find(([c]) => c === currentLang)[1].split(" ")[0]})</span>`;

    const drawer = document.createElement("aside");
    drawer.id = "indic-drawer";
    drawer.className = "hidden";
    drawer.setAttribute("aria-label", "Sarvam Indian Language Studio");
    drawer.innerHTML = `
      <header>
        <h4>Sarvam Indian Language Studio</h4>
        <button id="indic-close" type="button" aria-label="Close">×</button>
      </header>
      <p id="indic-greet">${GREET[currentLang]}</p>
      <select id="indic-lang" aria-label="Select Indian language">
        ${LANGS.map(([c, lbl]) => `<option value="${c}" ${c === currentLang ? "selected" : ""}>${lbl}</option>`).join("")}
      </select>
      <textarea id="indic-input" rows="3" placeholder="Paste text, type Hinglish (e.g. mera bijli bill), or click Grab Page Headline…"></textarea>
      <div class="indic-btns">
        <button id="indic-grab" type="button">Grab Page Headline</button>
        <button id="indic-tr" class="primary" type="button">Translate (Mayura)</button>
        <button id="indic-tl" type="button">Transliterate</button>
        <button id="indic-det" type="button">Detect Language</button>
        <button id="indic-spk" style="grid-column: span 2" type="button">🔊 Speak Aloud (Bulbul v3)</button>
      </div>
      <div id="indic-out">Choose an action to run live Sarvam Indic AI.</div>
      <audio id="indic-audio" controls style="display:none"></audio>
    `;

    document.body.appendChild(fab);
    document.body.appendChild(drawer);

    const out = drawer.querySelector("#indic-out");
    const inp = drawer.querySelector("#indic-input");
    const sel = drawer.querySelector("#indic-lang");
    const greet = drawer.querySelector("#indic-greet");
    const audio = drawer.querySelector("#indic-audio");

    const post = async (path, body) => {
      const r = await fetch(path, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const j = await r.json();
      if (!r.ok) throw new Error(j.detail || j.error || `HTTP ${r.status}`);
      return j;
    };

    const getText = () => {
      const t = inp.value.trim();
      if (t) return t;
      const h = document.querySelector("h1");
      const p = document.querySelector(".lead, .hero-sub");
      const auto = [h?.textContent?.trim(), p?.textContent?.trim()].filter(Boolean).join(". ");
      inp.value = auto;
      return auto;
    };

    fab.addEventListener("click", () => drawer.classList.toggle("hidden"));
    drawer.querySelector("#indic-close").addEventListener("click", () => drawer.classList.add("hidden"));
    sel.addEventListener("change", () => {
      currentLang = sel.value;
      localStorage.setItem("sarvam_indic_lang", currentLang);
      greet.textContent = GREET[currentLang] || "";
      fab.querySelector("span:last-child").textContent = `अ · भाषा (${LANGS.find(([c]) => c === currentLang)[1].split(" ")[0]})`;
    });

    drawer.querySelector("#indic-grab").addEventListener("click", () => {
      inp.value = "";
      out.textContent = "Grabbed: " + getText().slice(0, 120) + "…";
    });

    drawer.querySelector("#indic-tr").addEventListener("click", async () => {
      const text = getText();
      if (!text) return;
      out.textContent = "Translating with Mayura v1…";
      try {
        const res = await post("/api/indic/translate", { text, target_language_code: currentLang });
        out.textContent = res.translated_text || "(empty)";
      } catch (e) { out.textContent = "Error: " + e.message; }
    });

    drawer.querySelector("#indic-tl").addEventListener("click", async () => {
      const text = getText();
      if (!text) return;
      out.textContent = "Transliterating script…";
      try {
        const res = await post("/api/indic/transliterate", { text, target_language_code: currentLang });
        out.textContent = res.transliterated_text || "(empty)";
      } catch (e) { out.textContent = "Error: " + e.message; }
    });

    drawer.querySelector("#indic-det").addEventListener("click", async () => {
      const text = getText();
      if (!text) return;
      out.textContent = "Detecting language…";
      try {
        const res = await post("/api/indic/detect", { text });
        out.textContent = `Detected: ${res.native} (${res.name} · ${res.language_code})`;
      } catch (e) { out.textContent = "Error: " + e.message; }
    });

    drawer.querySelector("#indic-spk").addEventListener("click", async () => {
      const text = (out.textContent && !out.textContent.startsWith("Choose") && !out.textContent.startsWith("Error") && !out.textContent.startsWith("Grabbed") && !out.textContent.startsWith("Detected"))
        ? out.textContent
        : getText();
      if (!text) return;
      try {
        const res = await post("/api/indic/speak", { text: text.slice(0, 1200), language_code: currentLang });
        audio.src = `data:audio/wav;base64,${res.audio_base64}`;
        audio.style.display = "block";
        audio.play().catch(() => {});
      } catch (e) { out.textContent = "Speech error: " + e.message; }
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", mount);
  else mount();
})();
