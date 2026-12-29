"""Web app that the monitor watches, with a friendly status page for people."""
import time

from flask import Flask, jsonify, request

app = Flask(__name__)
STARTED = time.time()

PAGE = """<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Service Status</title>
<style>
body{font-family:sans-serif;background:#0f172a;color:#e2e8f0;margin:0;padding:40px 16px;text-align:center}
main{max-width:520px;margin:auto}.card{background:#1e293b;border-radius:14px;padding:24px;margin:14px 0}
#dot{width:80px;height:80px;border-radius:50%;background:#22c55e;margin:auto;box-shadow:0 0 35px #22c55e}
.down #dot{background:#ef4444;box-shadow:0 0 35px #ef4444}a{color:#38bdf8}small{color:#94a3b8}
</style>
<main><h1>Service Status</h1>
<div class="card"><div id="dot"></div><h2 id="title">Checking...</h2><p id="text"></p></div>
<div class="card">Running for<h2 id="uptime">-</h2>Response time<h2 id="speed">-</h2><small id="checked"></small></div>
<a href="http://127.0.0.1:8000">Open the detailed monitoring dashboard</a></main>
<script>
const $ = id => document.getElementById(id);
async function check() {
  const start = performance.now();
  try {
    const r = await fetch('/health', {headers: {Accept: 'application/json'}, signal: AbortSignal.timeout(4000)});
    if (!r.ok) throw new Error();
    const s = (await r.json()).uptime_seconds;
    document.body.className = '';
    $('title').textContent = 'All systems working';
    $('text').textContent = 'The app is online. No action is needed.';
    $('uptime').textContent = `${Math.floor(s / 3600)}h ${Math.floor(s % 3600 / 60)}m ${s % 60}s`;
    $('speed').textContent = Math.round(performance.now() - start) + ' ms';
  } catch (e) {
    document.body.className = 'down';
    $('title').textContent = 'Service is down';
    $('text').textContent = 'The app is not responding. Administrator: run sudo docker ps -a';
    $('uptime').textContent = $('speed').textContent = '-';
  }
  $('checked').textContent = 'Last checked ' + new Date().toLocaleTimeString();
  setTimeout(check, 3000);
}
check();
</script>"""


@app.get("/")
@app.get("/health")
def health():
    # Browsers get the page; the monitor script gets JSON
    if request.path == "/" or "text/html" in request.headers.get("Accept", ""):
        return PAGE
    return jsonify(status="ok", uptime_seconds=int(time.time() - STARTED))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
