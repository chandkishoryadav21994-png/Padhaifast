import json
import os
import re
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = int(os.environ.get("PORT", 10000))
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
MODEL_NAME = os.environ.get("MODEL_NAME", "gemini-2.5-flash").strip()

GENERATE_URL = (
    f"https://generativelanguage.googleapis.com/v1beta/models/"
    f"{MODEL_NAME}:generateContent?key={GEMINI_API_KEY}"
)

HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>PadhaiFast — Last-Minute Exam Revision</title>
  <style>
    :root {
      --bg: #0f172a;
      --card: #1e293b;
      --text: #f8fafc;
      --muted: #94a3b8;
      --accent: #38bdf8;
      --green: #22c55e;
      --red: #ef4444;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: system-ui, -apple-system, sans-serif;
      background: var(--bg);
      color: var(--text);
      padding: 16px;
      line-height: 1.5;
    }
    .container { max-width: 720px; margin: 0 auto; }
    header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 16px;
      gap: 10px;
      flex-wrap: wrap;
    }
    h1 { margin: 0; font-size: 1.5rem; color: var(--accent); }
    .streak-badge {
      background: #0b1220;
      border: 1px solid #334155;
      padding: 6px 12px;
      border-radius: 999px;
      font-size: 0.9rem;
      font-weight: 600;
    }
    .card {
      background: var(--card);
      border: 1px solid #334155;
      border-radius: 14px;
      padding: 16px;
      margin-bottom: 16px;
    }
    label { display: block; font-size: 0.85rem; color: var(--muted); margin: 10px 0 4px; }
    input, select, button {
      width: 100%;
      padding: 11px 12px;
      border-radius: 10px;
      border: 1px solid #334155;
      font-size: 1rem;
    }
    input, select {
      background: #0f172a;
      color: var(--text);
    }
    button {
      margin-top: 14px;
      background: var(--accent);
      color: #082f49;
      font-weight: 700;
      border: none;
      cursor: pointer;
    }
    button:disabled { opacity: 0.6; cursor: not-allowed; }
    .btn-wa {
      background: #25d366;
      color: #052e16;
      margin-top: 10px;
    }
    .error-box {
      background: rgba(239, 68, 68, 0.15);
      border: 1px solid var(--red);
      color: #fecaca;
      padding: 12px;
      border-radius: 10px;
      margin-top: 12px;
      display: none;
    }
    .section-title {
      color: var(--accent);
      font-size: 1.05rem;
      margin: 14px 0 8px;
      border-bottom: 1px solid #334155;
      padding-bottom: 4px;
    }
    ul { padding-left: 20px; margin: 6px 0; }
    li { margin-bottom: 6px; }
    .mcq {
      background: #0f172a;
      border: 1px solid #334155;
      border-radius: 10px;
      padding: 12px;
      margin-bottom: 10px;
    }
    .opt-btn {
      background: #1e293b;
      color: var(--text);
      border: 1px solid #475569;
      text-align: left;
      font-weight: 500;
      margin-top: 6px;
      padding: 9px 11px;
    }
    .opt-btn.correct { background: rgba(34, 197, 94, 0.25); border-color: var(--green); }
    .opt-btn.wrong { background: rgba(239, 68, 68, 0.25); border-color: var(--red); }
    .exp { font-size: 0.88rem; color: var(--muted); margin-top: 6px; display: none; }
    #result { display: none; }
  </style>
</head>
<body>
  <div class="container">
    <header>
      <h1>⚡ PadhaiFast</h1>
      <div class="streak-badge" id="streakBadge">🔥 Streak: 0 days</div>
    </header>

    <div class="card">
      <label for="studentClass">Class</label>
      <select id="studentClass">
        <option value="Class 8">Class 8</option>
        <option value="Class 9">Class 9</option>
        <option value="Class 10">Class 10</option>
        <option value="Class 11">Class 11</option>
        <option value="Class 12">Class 12</option>
      </select>

      <label for="topic">Chapter / Topic</label>
      <input id="topic" type="text" placeholder="e.g. Force and Pressure, Photosynthesis" />

      <label for="language">Language Style</label>
      <select id="language">
        <option value="Simple English">Simple English</option>
        <option value="Simple Hinglish">Simple Hinglish</option>
        <option value="Hindi">Hindi</option>
        <option value="Punjabi">Punjabi</option>
      </select>

      <button id="genBtn" onclick="generatePack()">Generate Exam Pack</button>
      <div class="error-box" id="errorBox"></div>
    </div>

    <div class="card" id="result">
      <h2 id="packTitle" style="margin-top:0;"></h2>

      <div class="section-title">📌 Quick Summary</div>
      <ul id="summaryList"></ul>

      <div class="section-title">📐 Key Formulas &amp; Terms</div>
      <ul id="formulaList"></ul>

      <div class="section-title">✍️ Important Questions</div>
      <div id="questionList"></div>

      <div class="section-title">🎯 Exam MCQs</div>
      <div id="mcqList"></div>

      <button class="btn-wa" onclick="shareWhatsApp()">Challenge a Friend on WhatsApp</button>
    </div>
  </div>

  <script>
    let currentTopicTitle = "";

    function updateStreakDisplay() {
      const data = JSON.parse(localStorage.getItem("padhaifast_streak") || '{"count":0,"last":""}');
      document.getElementById("streakBadge").textContent = "🔥 Streak: " + data.count + " day" + (data.count === 1 ? "" : "s");
    }

    function bumpStreak() {
      const today = new Date().toISOString().slice(0, 10);
      const data = JSON.parse(localStorage.getItem("padhaifast_streak") || '{"count":0,"last":""}');
      if (data.last !== today) {
        data.count = (data.count || 0) + 1;
        data.last = today;
        localStorage.setItem("padhaifast_streak", JSON.stringify(data));
      }
      updateStreakDisplay();
    }

    async function generatePack() {
      const studentClass = document.getElementById("studentClass").value;
      const topic = document.getElementById("topic").value.trim();
      const language = document.getElementById("language").value;
      const btn = document.getElementById("genBtn");
      const errBox = document.getElementById("errorBox");
      const result = document.getElementById("result");

      errBox.style.display = "none";
      if (!topic) {
        errBox.textContent = "Pehle chapter ya topic ka naam likho bhai!";
        errBox.style.display = "block";
        return;
      }

      btn.disabled = true;
      btn.textContent = "Generating Exam Pack...";

      try {
        const res = await fetch("/api/generate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ studentClass, topic, language })
        });
        const data = await res.json();
        if (!res.ok) {
          throw new Error(data.error || "Kuch gadbad ho gayi. Dobara try karo.");
        }
        renderPack(data);
        bumpStreak();
        result.style.display = "block";
      } catch (err) {
        errBox.textContent = err.message;
        errBox.style.display = "block";
      } finally {
        btn.disabled = false;
        btn.textContent = "Generate Exam Pack";
      }
    }

    function renderPack(pack) {
      currentTopicTitle = pack.title || "Exam Pack";
      document.getElementById("packTitle").textContent = currentTopicTitle;

      const sList = document.getElementById("summaryList");
      sList.innerHTML = "";
      (pack.summary || []).forEach(item => {
        const li = document.createElement("li");
        li.textContent = item;
        sList.appendChild(li);
      });

      const fList = document.getElementById("formulaList");
      fList.innerHTML = "";
      (pack.formulas || []).forEach(item => {
        const li = document.createElement("li");
        li.innerHTML = "<strong>" + item.term + ":</strong> " + item.detail;
        fList.appendChild(li);
      });

      const qList = document.getElementById("questionList");
      qList.innerHTML = "";
      (pack.questions || []).forEach((item, idx) => {
        const div = document.createElement("div");
        div.style.marginBottom = "10px";
        div.innerHTML = "<strong>Q" + (idx + 1) + ". " + item.q + "</strong><br/><span style='color:#cbd5e1;'>" + item.a + "</span>";
        qList.appendChild(div);
      });

      const mList = document.getElementById("mcqList");
      mList.innerHTML = "";
      (pack.mcqs || []).forEach((mcq, idx) => {
        const box = document.createElement("div");
        box.className = "mcq";
        const q = document.createElement("div");
        q.innerHTML = "<strong>" + (idx + 1) + ". " + mcq.q + "</strong>";
        box.appendChild(q);

        const exp = document.createElement("div");
        exp.className = "exp";
        exp.textContent = "Explanation: " + (mcq.explanation || "");

        (mcq.options || []).forEach((opt, optIdx) => {
          const b = document.createElement("button");
          b.className = "opt-btn";
          b.textContent = opt;
          b.onclick = () => {
            if (optIdx === mcq.answer) {
              b.classList.add("correct");
            } else {
              b.classList.add("wrong");
            }
            exp.style.display = "block";
          };
          box.appendChild(b);
        });
        box.appendChild(exp);
        mList.appendChild(box);
      });
    }

    function shareWhatsApp() {
      const msg = "Maine abhi PadhaiFast par '" + currentTopicTitle + "' revise kiya! Tu bhi try kar: " + window.location.href;
      window.open("https://wa.me/?text=" + encodeURIComponent(msg), "_blank");
    }

    updateStreakDisplay();
  </script>
</body>
</html>
"""


def parse_json_output(raw_text):
    text = raw_text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return json.loads(text)


def call_gemini(student_class, topic, language):
    if not GEMINI_API_KEY:
        return None, "Render par GEMINI_API_KEY set nahi hai.", 500

    prompt = (
        f"You are an expert Indian school exam tutor for {student_class}.\n"
        f"Create a crisp, high-scoring last-minute Exam Revision Pack for the topic: {topic}\n"
        f"Output Language Style: {language}\n\n"
        "Return ONLY valid JSON (no markdown, no extra text) with this exact structure:\n"
        "{\n"
        '  "title": "Short clean chapter title",\n'
        '  "summary": ["point 1", "point 2", "point 3", "point 4"],\n'
        '  "formulas": [{"term": "Formula or Key Term", "detail": "1 short line explanation"}],\n'
        '  "questions": [{"q": "Important exam question", "a": "1-2 short sentences answer"}],\n'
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
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.4,
        },
    }).encode("utf-8")

    req = urllib.request.Request(
        GENERATE_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            resp_data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="ignore")[:250]
        return None, f"API Error ({e.code}): {err_body}", 502
    except Exception as e:
        return None, f"Request error: {str(e)}", 502

    try:
        candidates = resp_data.get("candidates", [])
        if not candidates:
            return None, "AI se khali jawab aaya. Ek baar aur try karo.", 502
        parts = candidates[0].get("content", {}).get("parts", [])
        raw_text = parts[0].get("text", "") if parts else ""
        if not raw_text:
            return None, "AI se khali jawab aaya. Ek baar aur try karo.", 502
        pack = parse_json_output(raw_text)
        return pack, None, 200
    except Exception as e:
        return None, f"Data format karne mein dikkat aayi: {str(e)}", 500


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, data, status=200):
        body = json.dumps(data).encode("utf-8")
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
        else:
            self._send_json({"error": "Not found"}, 404)

    def do_POST(self):
        if self.path == "/api/generate":
            length = int(self.headers.get("Content-Length", 0))
            raw_body = self.rfile.read(length).decode("utf-8")
            try:
                body = json.loads(raw_body)
            except Exception:
                self._send_json({"error": "Invalid JSON body"}, 400)
                return

            student_class = body.get("studentClass", "Class 8").strip()
            topic = body.get("topic", "").strip()
            language = body.get("language", "Simple English").strip()

            if not topic:
                self._send_json({"error": "Topic zaroori hai"}, 400)
                return

            pack, err, status = call_gemini(student_class, topic, language)
            if err:
                self._send_json({"error": err}, status)
            else:
                self._send_json(pack, 200)
        else:
            self._send_json({"error": "Not found"}, 404)


if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", PORT), Handler)
    print(f"PadhaiFast running on port {PORT}")
    server.serve_forever()
