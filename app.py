import json
import os
import re
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# ==========================================
# SETTINGS
# ==========================================
# 1) Render par live karte waqt API key yahan MAT likhna — Render ke Environment Variables mein GEMINI_API_KEY daalna.
# 2) Sirf apne phone (Pydroid) par test karne ke liye neeche "" ke andar apni AQ.Ab8... key paste kar sakte ho.
LOCAL_API_KEY = ""

GEMINI_API_KEY = (os.environ.get("GEMINI_API_KEY") or LOCAL_API_KEY).strip()
UNLOCK_CODE = os.environ.get("UNLOCK_CODE", "FAST49").strip().upper()
MODEL_NAME = "gemini-4-hydrogen"
INTERACTIONS_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"


def extract_text_from_response(data):
    """Safely extract text output from Gemini Interactions API response."""
    if isinstance(data, dict):
        outputs = data.get("outputs")
        if isinstance(outputs, list):
            texts = []
            for item in outputs:
                if isinstance(item, dict):
                    if isinstance(item.get("text"), str):
                        texts.append(item["text"])
                    elif isinstance(item.get("content"), str):
                        texts.append(item["content"])
                    elif isinstance(item.get("content"), list):
                        for part in item["content"]:
                            if isinstance(part, dict) and isinstance(part.get("text"), str):
                                texts.append(part["text"])
            if texts:
                return "\n".join(texts).strip()

        if isinstance(data.get("text"), str):
            return data["text"].strip()

        candidates = data.get("candidates")
        if isinstance(candidates, list) and candidates:
            parts = candidates[0].get("content", {}).get("parts", [])
            texts = [p.get("text", "") for p in parts if isinstance(p, dict)]
            if any(texts):
                return "\n".join(texts).strip()
    return ""


def parse_json_output(raw_text):
    """Remove markdown code fences if present and parse JSON."""
    cleaned = re.sub(r"^```(?:json)?\s*", "", raw_text.strip(), flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if match:
            return json.loads(match.group(0))
        raise


def call_gemini(student_class, board, language, topic):
    if not GEMINI_API_KEY:
        return None, "API key set nahi hai! Render par GEMINI_API_KEY add karo (ya phone test ke liye app.py mein LOCAL_API_KEY paste karo).", 500

    prompt = (
        f"You are an expert Indian school exam tutor for {student_class} ({board}).\n"
        f"Create a crisp, high-scoring last-minute Exam Revision Pack for the chapter/notes below:\n"
        f"{topic}\n\n"
        f"Output Language Style: {language}\n\n"
        "Return ONLY valid JSON (no markdown, no extra text) with this exact structure:\n"
        "{\n"
        '  "title": "Short clean chapter title",\n'
        '  "summary": ["6 to 8 short, high-impact revision bullet points"],\n'
        '  "formulas": [{"term": "Formula / Law / Key Term", "detail": "Exact formula, unit, or 1-line definition"}],\n'
        '  "questions": [{"q": "Important exam question (2 to 5 marks)", "a": "Crisp full-marks answer in 2-4 sentences"}],\n'
        '  "mcqs": [\n'
        "    {\n"
        '      "q": "Exam-style MCQ question",\n'
        '      "options": ["Option A", "Option B", "Option C", "Option D"],\n'
        '      "answer": 0,\n'
        '      "explanation": "1-line reason why this option is correct"\n'
        "    }\n"
        "  ]\n"
        "}\n\n"
        "Rules:\n"
        "- Give 4 short items in summary (1 line each).\n"
        "- Give 3 items in formulas (short, 1 line each).\n"
        "- Give 3 items in questions (answer in 1-2 short sentences).\n"
        "- Give 3 items in mcqs with integer answer index (0, 1, 2, or 3).\n"
        "- Keep everything very short, crisp, and exam-focused."
    ) 

    payload = json.dumps({
        "model": MODEL_NAME,
        "input": prompt
    }).encode("utf-8")

    req = urllib.request.Request(
        INTERACTIONS_URL,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": GEMINI_API_KEY,
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            resp_data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="ignore")[:250]
        return None, f"AI API Error ({e.code}): {err_body}", 502
    except urllib.error.URLError as e:
        return None, f"Internet/Network error: {e.reason}", 502
    except Exception as e:
        return None, f"Request error: {str(e)}", 502

    try:
        raw_text = extract_text_from_response(resp_data)
        if not raw_text:
            debug_info = str(resp_data)[:250]
            return None, f"AI se khali jawab aaya. Debug: {debug_info}", 502
        pack = parse_json_output(raw_text)
        return pack, None, 200
    except Exception as e:
        return None, f"Data format karne mein dikkat aayi: {str(e)}", 500

HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>PadhaiFast ⚡ — 10-Sec Exam Revision & MCQ Tool</title>
  <meta name="google-site-verification" content="2Gi4qmJfFJlxtf_3qs425n4wwzDpzwtizVxIfrQHEQ8" />

  <style>
    :root {
      --primary: #4F46E5;
      --accent: #FACC15;
      --bg: #F4F6FB;
      --card: #FFFFFF;
      --text: #111827;
      --muted: #6B7280;
      --border: #E5E7EB;
      --soft: #EEF2FF;
    }
    [data-theme="dark"] {
      --bg: #0F172A;
      --card: #1E293B;
      --text: #F8FAFC;
      --muted: #94A3B8;
      --border: #334155;
      --soft: #1E1B4B;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; }
    body { background: var(--bg); color: var(--text); min-height: 100vh; padding-bottom: 50px; transition: background 0.2s, color 0.2s; }

    header {
      background: linear-gradient(135deg, var(--primary), #312E81);
      color: #fff;
      padding: 14px 16px;
      position: sticky;
      top: 0;
      z-index: 40;
      box-shadow: 0 4px 14px rgba(0,0,0,0.12);
    }
    .nav-inner { max-width: 760px; margin: 0 auto; display: flex; justify-content: space-between; align-items: center; gap: 8px; }
    .brand { display: flex; align-items: center; gap: 8px; font-weight: 800; font-size: 1.2rem; }
    .brand span.bolt { background: var(--accent); color: #111827; border-radius: 8px; padding: 2px 7px; font-size: 0.95rem; }
    .nav-actions { display: flex; align-items: center; gap: 6px; }
    .icon-btn {
      background: rgba(255,255,255,0.16); color: #fff; border: 1px solid rgba(255,255,255,0.22);
      border-radius: 10px; padding: 7px 10px; font-size: 0.82rem; font-weight: 600; cursor: pointer;
    }

    .container { max-width: 760px; margin: 16px auto; padding: 0 14px; }
    .card {
      background: var(--card); border: 1px solid var(--border); border-radius: 16px;
      padding: 16px; margin-bottom: 14px; box-shadow: 0 2px 10px rgba(0,0,0,0.04);
    }
    .hero-tag {
      display: inline-block; background: var(--accent); color: #111827;
      font-size: 0.74rem; font-weight: 800; padding: 4px 10px; border-radius: 999px; margin-bottom: 8px;
    }
    h1 { font-size: 1.35rem; line-height: 1.3; margin-bottom: 6px; }
    .sub { font-size: 0.88rem; color: var(--muted); margin-bottom: 14px; }

    .grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-bottom: 10px; }
    @media (max-width: 520px) { .grid-3 { grid-template-columns: 1fr 1fr; } }

    label { display: block; font-size: 0.78rem; font-weight: 700; color: var(--muted); margin-bottom: 4px; }
    select, textarea, input[type="text"] {
      width: 100%; padding: 10px 12px; border-radius: 10px; border: 1px solid var(--border);
      background: var(--bg); color: var(--text); font-size: 0.92rem; outline: none;
    }
    select:focus, textarea:focus, input:focus { border-color: var(--primary); }
    textarea { min-height: 88px; resize: vertical; margin-bottom: 10px; }

    .chips { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 14px; }
    .chip {
      background: var(--soft); color: var(--primary); border: 1px solid transparent;
      border-radius: 999px; padding: 5px 11px; font-size: 0.78rem; font-weight: 600; cursor: pointer;
    }
    [data-theme="dark"] .chip { color: #C7D2FE; border-color: #3730A3; }

    .btn-primary {
      width: 100%; background: linear-gradient(135deg, var(--primary), #6366F1); color: #fff;
      border: none; border-radius: 12px; padding: 13px; font-size: 1rem; font-weight: 800;
      cursor: pointer; box-shadow: 0 6px 16px rgba(79,70,229,0.28);
    }
    .btn-primary:disabled { opacity: 0.65; cursor: not-allowed; }

    .status-bar { display: flex; justify-content: space-between; align-items: center; margin-top: 10px; font-size: 0.78rem; color: var(--muted); }
    .badge-pro { background: #DCFCE7; color: #166534; padding: 3px 8px; border-radius: 999px; font-weight: 700; }
    .badge-free { background: #FEF3C7; color: #92400E; padding: 3px 8px; border-radius: 999px; font-weight: 700; cursor: pointer; }

    .error-box {
      display: none; background: #FEE2E2; color: #991B1B; border: 1px solid #FCA5A5;
      padding: 10px 12px; border-radius: 10px; font-size: 0.86rem; margin-top: 10px;
    }

    #resultSection { display: none; }
    .res-header { display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; margin-bottom: 12px; flex-wrap: wrap; }
    .res-title { font-size: 1.2rem; font-weight: 800; }
    .res-tools { display: flex; gap: 6px; flex-wrap: wrap; }
    .tool-btn {
      background: var(--bg); color: var(--text); border: 1px solid var(--border);
      padding: 6px 10px; border-radius: 8px; font-size: 0.8rem; font-weight: 600; cursor: pointer;
    }

    .tabs { display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; margin-bottom: 14px; }
    @media (max-width: 520px) { .tabs { grid-template-columns: repeat(2, 1fr); } }
    .tab-btn {
      background: var(--bg); color: var(--muted); border: 1px solid var(--border);
      border-radius: 10px; padding: 9px 6px; font-size: 0.8rem; font-weight: 700; cursor: pointer;
    }
    .tab-btn.active { background: var(--primary); color: #fff; border-color: var(--primary); }
    .tab-pane { display: none; }
    .tab-pane.active { display: block; }

    .note-list { list-style: none; display: flex; flex-direction: column; gap: 9px; }
    .note-list li {
      background: var(--bg); border-left: 4px solid var(--primary);
      padding: 10px 12px; border-radius: 8px; font-size: 0.92rem; line-height: 1.45;
    }

    .formula-card, .qa-card, .mcq-card {
      background: var(--bg); border: 1px solid var(--border); border-radius: 11px; padding: 12px; margin-bottom: 10px;
    }
    .formula-term { font-weight: 800; color: var(--primary); font-size: 0.93rem; margin-bottom: 3px; }
    [data-theme="dark"] .formula-term { color: #A5B4FC; }

    .qa-q, .mcq-q { font-weight: 700; font-size: 0.93rem; margin-bottom: 8px; }
    .qa-toggle {
      background: var(--soft); color: var(--primary); border: none;
      padding: 5px 10px; border-radius: 7px; font-size: 0.78rem; font-weight: 700; cursor: pointer;
    }
    .qa-a { display: none; margin-top: 8px; font-size: 0.89rem; line-height: 1.45; padding-top: 8px; border-top: 1px dashed var(--border); }

    .mcq-opt {
      display: block; width: 100%; text-align: left; background: var(--card); color: var(--text);
      border: 1px solid var(--border); border-radius: 9px; padding: 9px 11px; margin-bottom: 6px;
      font-size: 0.88rem; cursor: pointer;
    }
    .mcq-opt.correct { background: #DCFCE7; border-color: #10B981; color: #065F46; font-weight: 700; }
    .mcq-opt.wrong { background: #FEE2E2; border-color: #EF4444; color: #991B1B; }
    .mcq-exp { display: none; font-size: 0.82rem; color: var(--muted); margin-top: 6px; }
    .score-banner {
      background: linear-gradient(135deg, var(--primary), #4338CA); color: #fff;
      padding: 12px 14px; border-radius: 12px; margin-bottom: 12px;
      display: flex; justify-content: space-between; align-items: center; font-weight: 700;
    }

    .overlay {
      display: none; position: fixed; inset: 0; background: rgba(0,0,0,0.55);
      z-index: 60; justify-content: center; align-items: center; padding: 16px;
    }
    .overlay.open { display: flex; }
    .modal {
      background: var(--card); width: 100%; max-width: 420px; border-radius: 18px;
      padding: 20px; border: 1px solid var(--border); max-height: 88vh; overflow-y: auto;
    }
    .drawer {
      position: fixed; top: 0; right: -100%; width: 90%; max-width: 380px; height: 100%;
      background: var(--card); z-index: 70; padding: 18px;
      box-shadow: -8px 0 28px rgba(0,0,0,0.25); transition: right 0.25s ease; overflow-y: auto;
    }
    .drawer.open { right: 0; }
    .hist-item {
      background: var(--bg); border: 1px solid var(--border); border-radius: 11px;
      padding: 10px 12px; margin-bottom: 9px; cursor: pointer;
    }
    .hist-top { display: flex; justify-content: space-between; align-items: center; gap: 6px; }
    .hist-meta { font-size: 0.75rem; color: var(--muted); margin-top: 4px; }

    .timer-bar {
      display: none; background: var(--accent); color: #111827; padding: 8px 14px;
      border-radius: 12px; margin-bottom: 12px; justify-content: space-between;
      align-items: center; font-weight: 800; font-size: 0.9rem;
    }

    @media print {
      header, #inputCard, .res-tools, .tabs, .timer-bar { display: none !important; }
      #resultSection, .tab-pane, .qa-a { display: block !important; }
      body { background: #fff; color: #000; }
    }
  </style>
</head>
<body>

<header>
  <div class="nav-inner">
    <div class="brand"><span class="bolt">⚡</span> PadhaiFast</div>
    <div class="nav-actions">
      <button class="icon-btn" onclick="toggleTimerBox()">⏱️ <span id="navTimer">Timer</span></button>
      <button class="icon-btn" onclick="openHistory()">📜 <span id="histCount">0</span></button>
      <button class="icon-btn" onclick="toggleTheme()" id="themeBtn">🌙</button>
    </div>
  </div>
</header>

<div class="container">
  <div class="timer-bar" id="timerBar">
    <span>⏱️ Focus: <span id="timerDisplay">15:00</span></span>
    <div style="display:flex; gap:6px;">
      <button class="tool-btn" onclick="startTimer(15)">15m</button>
      <button class="tool-btn" onclick="startTimer(25)">25m</button>
      <button class="tool-btn" onclick="stopTimer()">Stop</button>
    </div>
  </div>

  <div class="card" id="inputCard">
    <span class="hero-tag">EXAM SEASON EDITION • FAST REVISION</span>
    <h1>Kal Exam Hai? 10 Sec Mein Revise Karo ⚡</h1>
    <p class="sub">Apna chapter ya notes daalo — Revision Sheet, Formulas, Top 5 Questions aur live MCQ Test turant pao.</p>

    <div class="grid-3">
      <div>
        <label>Class</label>
        <select id="studentClass">
          <option>Class 6</option>
          <option>Class 7</option>
          <option selected>Class 8</option>
          <option>Class 9</option>
          <option>Class 10</option>
          <option>Class 11</option>
          <option>Class 12</option>
        </select>
      </div>
      <div>
        <label>Board</label>
        <select id="board">
          <option selected>CBSE</option>
          <option>PSEB (Punjab)</option>
          <option>UP / Bihar Board</option>
          <option>ICSE</option>
          <option>Other State Board</option>
        </select>
      </div>
      <div>
        <label>Language</label>
        <select id="language">
          <option selected>Simple English</option>
          <option>Hinglish (Easy Mix)</option>
          <option>Hindi (Devanagari)</option>
        </select>
      </div>
    </div>

    <label>Chapter Name ya Notes Paste Karo</label>
    <textarea id="topicInput" placeholder="Example: Force and Pressure (Science) — ya apne chapter ke notes yahan paste karo..."></textarea>

    <div class="chips">
      <button class="chip" onclick="fillExample('Force and Pressure — Science')">⚡ Force & Pressure</button>
      <button class="chip" onclick="fillExample('Light and Laws of Reflection — Science')">🔦 Light & Reflection</button>
      <button class="chip" onclick="fillExample('Linear Equations in One Variable — Maths')">📐 Linear Equations</button>
      <button class="chip" onclick="fillExample('Coal and Petroleum — Science')">⛽ Coal & Petroleum</button>
    </div>

    <button class="btn-primary" id="genBtn" onclick="generatePack()">⚡ Generate Exam Pack</button>

    <div class="status-bar">
      <span id="planStatus"></span>
      <span>Tip: Chrome mein best chalta hai</span>
    </div>

    <div class="error-box" id="errorBox"></div>
  </div>

  <div class="card" id="resultSection">
    <div class="res-header">
      <div>
        <div class="res-title" id="resTitle">Chapter Pack</div>
        <div class="hist-meta" id="resMeta"></div>
      </div>
      <div class="res-tools">
        <button class="tool-btn" id="bmBtn" onclick="toggleCurrentBookmark()">☆ Save</button>
        <button class="tool-btn" id="speakBtn" onclick="toggleSpeak()">🔊 Listen</button>
        <button class="tool-btn" onclick="window.print()">📄 PDF</button>
      </div>
    </div>

    <div class="tabs">
      <button class="tab-btn active" onclick="switchTab('notes', this)">📝 Notes</button>
      <button class="tab-btn" onclick="switchTab('formulas', this)">📌 Formulas</button>
      <button class="tab-btn" onclick="switchTab('questions', this)">🔥 Top 5 Q&A</button>
      <button class="tab-btn" onclick="switchTab('mcq', this)">🎯 MCQ Test</button>
    </div>

    <div id="tab-notes" class="tab-pane active"></div>
    <div id="tab-formulas" class="tab-pane"></div>
    <div id="tab-questions" class="tab-pane"></div>
    <div id="tab-mcq" class="tab-pane"></div>
  </div>
</div>

<div class="overlay" id="drawerBg" onclick="closeHistory()"></div>
<div class="drawer" id="historyDrawer">
  <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
    <h3>📜 Saved History</h3>
    <button class="tool-btn" onclick="closeHistory()">✕ Close</button>
  </div>
  <input type="text" id="histSearch" placeholder="Search chapter..." oninput="renderHistory()" style="margin-bottom:8px;" />
  <div style="display:flex; gap:6px; margin-bottom:12px;">
    <button class="tool-btn" onclick="setHistFilter('all')">All</button>
    <button class="tool-btn" onclick="setHistFilter('bm')">⭐ Bookmarked</button>
  </div>
  <div id="historyList"></div>
</div>

<div class="overlay" id="unlockModal">
  <div class="modal">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
      <h3>⚡ Full Exam Pack — ₹49</h3>
      <button class="tool-btn" onclick="closeUnlockModal()">✕</button>
    </div>
    <p class="sub" style="margin-bottom:10px;">
      Tumhara 1st FREE chapter complete ho gaya! Unlimited chapters, MCQs aur revision sheets unlock karne ke liye:
    </p>
    <div class="formula-card" style="font-size:0.86rem; line-height:1.5;">
      <strong>Step 1:</strong> ₹49 UPI se pay karo (Instagram DM par QR milega).<br/>
      <strong>Step 2:</strong> Payment screenshot DM karo aur apna <strong>Unlock Code</strong> lo.<br/>
      <strong>Step 3:</strong> Neeche code daal kar instant unlock karo!
    </div>
    <label>Unlock Code Daalo</label>
    <input type="text" id="unlockCodeInput" placeholder="Enter code..." style="margin-bottom:10px; text-transform:uppercase;" />
    <button class="btn-primary" onclick="submitUnlockCode()">🔓 Unlock Unlimited Pack</button>
    <div class="error-box" id="unlockError"></div>
  </div>
</div>

<script>
  const STORAGE_KEY = "padhaifast_history_v1";
  const UNLOCK_KEY = "padhaifast_unlocked_v1";

  let historyData = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
  let currentId = null;
  let currentPack = null;
  let currentScore = 0;
  let histFilter = "all";
  let timerInterval = null;
  let secondsLeft = 0;
  let isSpeaking = false;

  function esc(str) {
    return String(str || "")
      .replace(/&/g, "&amp;").replace(/</g, "&lt;")
      .replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  function isUnlocked() { return localStorage.getItem(UNLOCK_KEY) === "true"; }

  function updateStatusUI() {
    document.getElementById("histCount").textContent = historyData.length;
    const status = document.getElementById("planStatus");
    if (isUnlocked()) {
      status.innerHTML = `<span class="badge-pro">✓ Full Pack Unlocked</span>`;
    } else if (historyData.length === 0) {
      status.innerHTML = `<span class="badge-free" onclick="openUnlockModal()">🎁 1 Free Chapter Left</span>`;
    } else {
      status.innerHTML = `<span class="badge-free" onclick="openUnlockModal()">🔒 Free Used • Unlock ₹49</span>`;
    }
  }

  function fillExample(text) { document.getElementById("topicInput").value = text; }

  function toggleTheme() {
    const html = document.documentElement;
    const next = html.getAttribute("data-theme") === "dark" ? "light" : "dark";
    html.setAttribute("data-theme", next);
    localStorage.setItem("padhaifast_theme", next);
    document.getElementById("themeBtn").textContent = next === "dark" ? "☀️" : "🌙";
  }

  (function init() {
    if (localStorage.getItem("padhaifast_theme") === "dark") {
      document.documentElement.setAttribute("data-theme", "dark");
      document.getElementById("themeBtn").textContent = "☀️";
    }
    updateStatusUI();
  })();

  async function generatePack() {
    const errorBox = document.getElementById("errorBox");
    errorBox.style.display = "none";

    if (!isUnlocked() && historyData.length >= 1) {
      openUnlockModal();
      return;
    }

    const topic = document.getElementById("topicInput").value.trim();
    if (topic.length < 3) {
      errorBox.textContent = "Please chapter ka naam ya notes likho!";
      errorBox.style.display = "block";
      return;
    }

    const btn = document.getElementById("genBtn");
    btn.disabled = true;
    btn.textContent = "⏳ Generating Exam Pack (5–15 sec)...";

    try {
      const res = await fetch("/api/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          student_class: document.getElementById("studentClass").value,
          board: document.getElementById("board").value,
          language: document.getElementById("language").value,
          topic: topic
        })
      });
      const data = await res.json();
      if (!res.ok || !data.pack) throw new Error(data.error || "Kuch technical error aa gaya.");

      const item = {
        id: Date.now(),
        createdAt: new Date().toLocaleDateString("en-IN", { day: "numeric", month: "short" }),
        meta: `${document.getElementById("studentClass").value} • ${document.getElementById("board").value}`,
        bookmarked: false,
        bestScore: null,
        pack: data.pack
      };

      historyData.unshift(item);
      localStorage.setItem(STORAGE_KEY, JSON.stringify(historyData.slice(0, 30)));
      updateStatusUI();
      renderPack(item);
    } catch (err) {
      errorBox.textContent = err.message;
      errorBox.style.display = "block";
    } finally {
      btn.disabled = false;
      btn.textContent = "⚡ Generate Exam Pack";
    }
  }

  function renderPack(item) {
    stopSpeak();
    currentId = item.id;
    currentPack = item.pack;
    currentScore = 0;

    document.getElementById("resultSection").style.display = "block";
    document.getElementById("resTitle").textContent = item.pack.title || "Revision Pack";
    document.getElementById("resMeta").textContent = `${item.meta} • Saved ${item.createdAt}`;
    document.getElementById("bmBtn").textContent = item.bookmarked ? "⭐ Saved" : "☆ Save";

    document.getElementById("tab-notes").innerHTML = `<ul class="note-list">` +
      (item.pack.summary || []).map(pt => `<li>${esc(pt)}</li>`).join("") + `</ul>`;

    document.getElementById("tab-formulas").innerHTML = (item.pack.formulas || []).map(f => `
      <div class="formula-card">
        <div class="formula-term">${esc(f.term)}</div>
        <div style="font-size:0.89rem; line-height:1.4;">${esc(f.detail)}</div>
      </div>
    `).join("") || "<p>No formulas listed.</p>";

    document.getElementById("tab-questions").innerHTML = (item.pack.questions || []).map((q, idx) => `
      <div class="qa-card">
        <div class="qa-q">Q${idx + 1}. ${esc(q.q)}</div>
        <button class="qa-toggle" onclick="toggleAnswer(${idx}, this)">Show Answer</button>
        <div class="qa-a" id="qa-a-${idx}">${esc(q.a)}</div>
      </div>
    `).join("");

    const mcqs = item.pack.mcqs || [];
    let mcqHtml = `<div class="score-banner"><span>🎯 Practice Test (${mcqs.length} Qs)</span><span id="liveScore">Score: 0 / ${mcqs.length}</span></div>`;
    mcqHtml += mcqs.map((m, qi) => `
      <div class="mcq-card" id="mcq-${qi}" data-answered="false">
        <div class="mcq-q">${qi + 1}. ${esc(m.q)}</div>
        ${(m.options || []).map((opt, oi) => `
          <button class="mcq-opt" onclick="checkMcq(${qi}, ${oi}, ${Number(m.answer)}, this)">${String.fromCharCode(65 + oi)}. ${esc(opt)}</button>
        `).join("")}
        <div class="mcq-exp" id="exp-${qi}">💡 ${esc(m.explanation)}</div>
      </div>
    `).join("");
    document.getElementById("tab-mcq").innerHTML = mcqHtml;

    document.querySelectorAll(".tab-btn").forEach((b, i) => b.classList.toggle("active", i === 0));
    document.querySelectorAll(".tab-pane").forEach((p, i) => p.classList.toggle("active", i === 0));
    document.getElementById("resultSection").scrollIntoView({ behavior: "smooth" });
  }

  function switchTab(name, btn) {
    document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
    document.querySelectorAll(".tab-pane").forEach(p => p.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById("tab-" + name).classList.add("active");
  }

  function toggleAnswer(idx, btn) {
    const el = document.getElementById("qa-a-" + idx);
    const show = el.style.display !== "block";
    el.style.display = show ? "block" : "none";
    btn.textContent = show ? "Hide Answer" : "Show Answer";
  }

  function checkMcq(qi, chosen, correct, btn) {
    const card = document.getElementById("mcq-" + qi);
    if (card.dataset.answered === "true") return;
    card.dataset.answered = "true";

    const buttons = card.querySelectorAll(".mcq-opt");
    if (chosen === correct) {
      btn.classList.add("correct");
      currentScore++;
    } else {
      btn.classList.add("wrong");
      if (buttons[correct]) buttons[correct].classList.add("correct");
    }
    document.getElementById("exp-" + qi).style.display = "block";

    const total = (currentPack.mcqs || []).length;
    document.getElementById("liveScore").textContent = `Score: ${currentScore} / ${total}`;

    const idx = historyData.findIndex(h => h.id === currentId);
    if (idx !== -1 && (historyData[idx].bestScore === null || currentScore > historyData[idx].bestScore)) {
      historyData[idx].bestScore = currentScore;
      localStorage.setItem(STORAGE_KEY, JSON.stringify(historyData));
    }
  }

  function toggleCurrentBookmark() {
    const idx = historyData.findIndex(h => h.id === currentId);
    if (idx === -1) return;
    historyData[idx].bookmarked = !historyData[idx].bookmarked;
    localStorage.setItem(STORAGE_KEY, JSON.stringify(historyData));
    document.getElementById("bmBtn").textContent = historyData[idx].bookmarked ? "⭐ Saved" : "☆ Save";
  }

  function openHistory() {
    renderHistory();
    document.getElementById("drawerBg").classList.add("open");
    document.getElementById("historyDrawer").classList.add("open");
  }

  function closeHistory() {
    document.getElementById("drawerBg").classList.remove("open");
    document.getElementById("historyDrawer").classList.remove("open");
  }

  function setHistFilter(f) { histFilter = f; renderHistory(); }

  function renderHistory() {
    const q = (document.getElementById("histSearch").value || "").toLowerCase();
    const filtered = historyData.filter(item => {
      if (histFilter === "bm" && !item.bookmarked) return false;
      return (item.pack.title || "").toLowerCase().includes(q);
    });
    const list = document.getElementById("historyList");
    if (!filtered.length) {
      list.innerHTML = `<p class="sub">Koi saved chapter nahi mila.</p>`;
      return;
    }
    list.innerHTML = filtered.map(item => `
      <div class="hist-item" onclick="loadFromHistory(${item.id})">
        <div class="hist-top">
          <strong>${item.bookmarked ? "⭐ " : ""}${esc(item.pack.title)}</strong>
          <span style="font-size:0.74rem; color:var(--primary); font-weight:700;">
            ${item.bestScore !== null ? "Best: " + item.bestScore + "/" + (item.pack.mcqs || []).length : "Open →"}
          </span>
        </div>
        <div class="hist-meta">${esc(item.meta)} • ${esc(item.createdAt)}</div>
      </div>
    `).join("");
  }

  function loadFromHistory(id) {
    const found = historyData.find(h => h.id === id);
    if (found) { renderPack(found); closeHistory(); }
  }

  function toggleSpeak() {
    if (!("speechSynthesis" in window)) { alert("Chrome browser mein audio revision best chalta hai."); return; }
    if (isSpeaking) { stopSpeak(); return; }
    if (!currentPack) return;
    const text = (currentPack.title || "") + ". " + (currentPack.summary || []).join(". ");
    const u = new SpeechSynthesisUtterance(text);
    u.rate = 0.95;
    u.onend = () => stopSpeak();
    isSpeaking = true;
    document.getElementById("speakBtn").textContent = "⏹ Stop";
    window.speechSynthesis.speak(u);
  }

  function stopSpeak() {
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    isSpeaking = false;
    const btn = document.getElementById("speakBtn");
    if (btn) btn.textContent = "🔊 Listen";
  }

  function toggleTimerBox() {
    const bar = document.getElementById("timerBar");
    bar.style.display = bar.style.display === "flex" ? "none" : "flex";
  }

  function startTimer(mins) {
    stopTimer();
    secondsLeft = mins * 60;
    updateTimerDisplay();
    timerInterval = setInterval(() => {
      secondsLeft--;
      updateTimerDisplay();
      if (secondsLeft <= 0) { stopTimer(); alert("⏱️ Focus session complete!"); }
    }, 1000);
  }

  function stopTimer() {
    clearInterval(timerInterval);
    timerInterval = null;
    document.getElementById("navTimer").textContent = "Timer";
  }

  function updateTimerDisplay() {
    const m = String(Math.floor(secondsLeft / 60)).padStart(2, "0");
    const s = String(secondsLeft % 60).padStart(2, "0");
    document.getElementById("timerDisplay").textContent = `${m}:${s}`;
    document.getElementById("navTimer").textContent = `${m}:${s}`;
  }

  function openUnlockModal() {
    document.getElementById("unlockError").style.display = "none";
    document.getElementById("unlockModal").classList.add("open");
  }

  function closeUnlockModal() { document.getElementById("unlockModal").classList.remove("open"); }

  async function submitUnlockCode() {
    const code = document.getElementById("unlockCodeInput").value.trim();
    const errBox = document.getElementById("unlockError");
    errBox.style.display = "none";
    try {
      const res = await fetch("/api/unlock", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ code })
      });
      const data = await res.json();
      if (!res.ok || !data.unlocked) throw new Error(data.error || "Invalid code");
      localStorage.setItem(UNLOCK_KEY, "true");
      updateStatusUI();
      closeUnlockModal();
      alert("🎉 Full Exam Pack Unlocked! Ab unlimited chapters revise karo.");
    } catch (e) {
      errBox.textContent = e.message;
      errBox.style.display = "block";
    }
  }
</script>
<!-- PadhaiFast: Daily Streak & WhatsApp Challenge Widget -->
<div id="pf-growth-bar" style="position:fixed;bottom:14px;left:50%;transform:translateX(-50%);display:flex;gap:10px;align-items:center;background:#111827;color:#fff;padding:10px 14px;border-radius:999px;box-shadow:0 6px 20px rgba(0,0,0,0.3);z-index:9999;font-family:system-ui,sans-serif;font-size:14px;">
  <span id="pf-streak" style="font-weight:700;white-space:nowrap;">🔥 Day 1</span>
  <button id="pf-wa-btn" style="background:#25D366;color:#fff;border:none;padding:7px 14px;border-radius:999px;font-weight:700;cursor:pointer;font-size:13px;white-space:nowrap;">
    Challenge Dost 📲
  </button>
</div>

<script>
(function () {
  // 1. Daily Streak (LocalStorage - bina database ke kaam karega)
  const today = new Date().toISOString().slice(0, 10);
  const lastDate = localStorage.getItem("pf_last_visit");
  let streak = parseInt(localStorage.getItem("pf_streak") || "0", 10);

  if (lastDate !== today) {
    const yesterday = new Date(Date.now() - 86400000).toISOString().slice(0, 10);
    streak = (lastDate === yesterday) ? streak + 1 : 1;
    localStorage.setItem("pf_last_visit", today);
    localStorage.setItem("pf_streak", String(streak));
  }

  const streakEl = document.getElementById("pf-streak");
  if (streakEl) {
    streakEl.textContent = "🔥 " + streak + (streak === 1 ? " Day" : " Days");
  }

  // 2. WhatsApp Challenge Button
  const waBtn = document.getElementById("pf-wa-btn");
  if (waBtn) {
    waBtn.addEventListener("click", function () {
      const siteUrl = window.location.origin;
      const msg = "Maine PadhaiFast par " + streak + " day streak bana li hai! 🔥\nKya tum mujhse zyada score kar sakte ho? Abhi try karo:\n" + siteUrl;
      const waUrl = "https://wa.me/?text=" + encodeURIComponent(msg);
      window.open(waUrl, "_blank");
    });
  }
})();
</script>

</body>
</html>
"""


class PadhaiFastHandler(BaseHTTPRequestHandler):
    def send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/" or self.path.startswith("/?"):
            body = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/health":
            self.send_json(200, {"status": "ok"})
        else:
            self.send_json(404, {"error": "Not found"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0") or 0)
        raw_body = self.rfile.read(length) if length > 0 else b"{}"
        try:
            body = json.loads(raw_body.decode("utf-8"))
        except json.JSONDecodeError:
            body = {}

        if self.path == "/api/unlock":
            code = str(body.get("code", "")).strip().upper()
            if code == UNLOCK_CODE:
                self.send_json(200, {"unlocked": True})
            else:
                self.send_json(400, {"unlocked": False, "error": "Galat unlock code. Payment screenshot bhej kar sahi code lein."})
            return

        if self.path == "/api/generate":
            topic = str(body.get("topic", "")).strip()
            if len(topic) < 3:
                self.send_json(400, {"error": "Please chapter ka naam ya thode notes likho (kam se kam 3 letters)."})
                return

            pack, err, status = call_gemini(
                student_class=str(body.get("student_class", "Class 8")).strip(),
                board=str(body.get("board", "CBSE")).strip(),
                language=str(body.get("language", "Simple English")).strip(),
                topic=topic,
            )
            if err:
                self.send_json(status, {"error": err})
            else:
                self.send_json(200, {"pack": pack})
            return

        self.send_json(404, {"error": "Not found"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"⚡ PadhaiFast running at http://127.0.0.1:{port}")
    server = ThreadingHTTPServer(("0.0.0.0", port), PadhaiFastHandler)
    server.serve_forever()
