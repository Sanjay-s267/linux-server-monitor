import socket
import subprocess
import time
from collections import deque

from flask import Flask, jsonify
import monitor

app = Flask(__name__)
history = deque(maxlen=60)


def run(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def check(test):
    try:
        test()
        return True
    except OSError:
        return False


@app.get("/data")
def data():
    cpu, memory, disk = monitor.cpu_percent(), monitor.memory_percent(), monitor.disk_percent()
    start = time.time()
    up = monitor.app_is_up()
    ms = round((time.time() - start) * 1000)
    history.append((round(cpu), round(memory)))

    log = monitor.BASE / "monitor.log"
    lines = log.read_text().splitlines() if log.exists() else []
    checks = [l for l in lines if " app=" in l][-1440:]
    uptime = round(100 * sum(l.endswith("app=up") for l in checks) / len(checks), 1) if checks else None

    return jsonify(
        cpu=round(cpu), memory=round(memory), disk=round(disk), up=up, ms=ms, uptime=uptime,
        history=list(history),
        status={
            "demoapp service": up,
            "cron service": run("systemctl", "is-active", "cron") == "active",
            "Internet": check(lambda: socket.create_connection(("1.1.1.1", 53), 2).close()),
            "DNS": check(lambda: socket.gethostbyname("google.com")),
        },
        processes=run("ps", "-eo", "pid,comm,%cpu,%mem", "--sort=-%mem").splitlines()[:6],
        events=[l for l in lines if "INCIDENT" in l or "RECOVERED" in l][-8:][::-1])


PAGE = """<!doctype html><meta charset="utf-8"><title>Server Monitor</title>
<style>
body{font-family:sans-serif;background:#0f172a;color:#e2e8f0;margin:24px}
.row{display:flex;gap:12px;flex-wrap:wrap}.card{background:#1e293b;border-radius:10px;padding:14px;min-width:140px}
.card b{display:block;font-size:28px}.ok{color:#4ade80}.bad{color:#f87171}
svg{width:100%;height:160px;background:#1e293b;border-radius:10px}pre{background:#1e293b;padding:14px;border-radius:10px;white-space:pre-wrap}
</style>
<h1>Linux Server Monitor</h1><div class="row" id="cards"></div>
<h3>Live usage: <span style="color:#38bdf8">CPU</span> / <span style="color:#fbbf24">Memory</span></h3>
<svg viewBox="0 0 590 100" preserveAspectRatio="none"><polyline id="c" fill="none" stroke="#38bdf8"/><polyline id="m" fill="none" stroke="#fbbf24"/></svg>
<h3>Services and network</h3><div class="row" id="status"></div>
<h3>Top processes by memory</h3><pre id="proc"></pre><h3>Incident history</h3><pre id="events"></pre>
<script>
const $ = id => document.getElementById(id);
const card = (name, value, ok) => `<div class="card">${name}<b class="${ok ? 'ok' : 'bad'}">${value}</b></div>`;
async function refresh() {
  try {
    const d = await (await fetch('/data')).json();
    $('cards').innerHTML = card('CPU', d.cpu + '%', d.cpu < 85) + card('Memory', d.memory + '%', d.memory < 85)
      + card('Disk', d.disk + '%', d.disk < 90) + card('App', d.up ? 'UP' : 'DOWN', d.up)
      + card('Response', d.up ? d.ms + ' ms' : '-', d.up)
      + card('Uptime (checks)', d.uptime === null ? '-' : d.uptime + '%', d.uptime >= 99);
    $('status').innerHTML = Object.entries(d.status).map(([k, v]) => card(k, v ? 'OK' : 'FAIL', v)).join('');
    [['c', 0], ['m', 1]].forEach(([id, i]) =>
      $(id).setAttribute('points', d.history.map((p, x) => `${x * 10},${100 - p[i]}`).join(' ')));
    $('proc').textContent = d.processes.join('\\n');
    $('events').textContent = d.events.join('\\n') || 'No incidents yet';
  } catch (e) { $('cards').innerHTML = card('Dashboard', 'OFFLINE', false); }
  setTimeout(refresh, 3000);
}
refresh();
</script>"""


@app.get("/")
def home():
    return PAGE


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000)
