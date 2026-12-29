"""Adds a local AI incident assistant (Ollama) to dashboard_v3."""
import json
import os
import urllib.request

from flask import request
import dashboard_v3 as v3

pro = v3.pro
MODEL = os.getenv("AI_MODEL", "llama3.2:1b")


@pro.app.post("/ask")
def ask():
    question = (request.get_json(silent=True) or {}).get("question", "")[:300]
    facts = {k: v3.latest.get(k) for k in ("cpu", "memory", "disk", "up", "status", "advice", "anomalies", "events")}
    prompt = ("You are a Linux operations assistant. The app runs in a Docker container named demoapp. "
              "Use only these monitoring facts and do not invent problems. In under 100 words, say what "
              "is wrong (or that all is well) and what to check next.\n"
              f"Facts: {json.dumps(facts)}\nQuestion: {question or 'What is the current situation?'}")
    body = json.dumps({"model": MODEL, "prompt": prompt, "stream": False}).encode()
    try:
        req = urllib.request.Request("http://127.0.0.1:11434/api/generate", data=body,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as response:
            answer = json.load(response)["response"]
    except (OSError, ValueError, KeyError):
        answer = "AI is unavailable. Check that Ollama is running. Rule-based advice is still shown above."
    return pro.jsonify(answer=answer)


pro.PAGE = pro.PAGE.replace('<div class="row" id="cards"></div>', """<div class="row" id="cards"></div>
<h3>AI Incident Assistant</h3>
<input id="q" placeholder="Ask: why is my app down?" style="padding:10px;width:60%;border-radius:8px;border:0">
<button id="go" style="padding:10px 18px;border-radius:8px;border:0;background:#38bdf8">Analyze with AI</button>
<pre id="answer">AI answers can be wrong. Verify before acting.</pre>""").replace("refresh();\n</script>", """$('go').onclick = async () => {
  $('answer').textContent = 'Thinking...';
  try {
    const r = await fetch('/ask', {method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({question: $('q').value})});
    $('answer').textContent = (await r.json()).answer;
  } catch (e) { $('answer').textContent = 'Could not reach the dashboard.'; }
};
refresh();
</script>""")

if __name__ == "__main__":
    pro.app.run(host="127.0.0.1", port=8000)
