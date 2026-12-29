"""Adds health score, anomaly detection, forecast, fix advice and a report to dashboard_pro."""
from statistics import mean, pstdev

from flask import Response
import dashboard_pro as pro

RUNBOOK = {
    "demoapp service": "Run: sudo docker logs demoapp, then sudo docker start demoapp",
    "cron service": "Run: sudo systemctl start cron",
    "Internet": "Run: ip a, ip route and ping -c 4 1.1.1.1",
    "DNS": "Run: resolvectl status and resolvectl query google.com",
}
original = pro.app.view_functions["data"]
latest = {}


def insights(d):
    advice = [f"{name} failed. {RUNBOOK[name]}" for name, ok in d["status"].items() if not ok]
    score = 100 - 15 * len(advice)
    if not d["up"]:
        score -= 30
        advice.append("App is not responding. Check: sudo docker ps -a")
    for name, limit in (("cpu", 85), ("memory", 85), ("disk", 90)):
        if d[name] >= limit:
            score -= 15
            advice.append(f"High {name}. Check the top processes, or df -h for disk")

    anomalies, forecast = [], "Collecting data..."
    history = d["history"]
    if len(history) >= 20:
        for i, name in enumerate(("CPU", "Memory")):
            past = [p[i] for p in history[:-1]]
            now = history[-1][i]
            # Unusual = more than 3 standard deviations (and at least 10 points) above recent average
            if now - mean(past) > max(3 * pstdev(past), 10):
                anomalies.append(f"{name} spike: {now}% against an average of {mean(past):.0f}%")
        memory = [p[1] for p in history]
        change = mean(memory[-10:]) - mean(memory[:10])
        forecast = "Memory rising: watch for a leak" if change > 5 else "Memory stable"
    return {"score": max(score, 0), "anomalies": anomalies, "forecast": forecast, "advice": advice}


def data():
    d = original().get_json()
    d.update(insights(d))
    latest.clear()
    latest.update(d)
    return pro.jsonify(d)


@pro.app.get("/report")
def report():
    if not latest:
        return "Open the dashboard first"
    lines = ["INCIDENT REPORT", f"Health score: {latest['score']}/100", f"Forecast: {latest['forecast']}",
             "", "Anomalies:", *(latest["anomalies"] or ["None"]),
             "", "Recommended actions:", *(latest["advice"] or ["None"]),
             "", "Recent events:", *(latest["events"] or ["None"])]
    return Response("\n".join(lines), mimetype="text/plain",
                    headers={"Content-Disposition": "attachment; filename=incident_report.txt"})


pro.app.view_functions["data"] = data
pro.PAGE = (pro.PAGE
    .replace('<div class="row" id="cards"></div>',
             '<div class="row" id="cards"></div><h3>Smart insights</h3><pre id="smart"></pre>'
             '<a href="/report" style="color:#38bdf8">Download incident report</a>')
    .replace("$('proc').textContent", "extra(d); $('proc').textContent")
    .replace("refresh();\n</script>", """function extra(d) {
  $('smart').textContent = [`Health score: ${d.score}/100`, d.forecast,
    ...d.anomalies, ...d.advice].join('\\n');
}
refresh();
</script>"""))

if __name__ == "__main__":
    pro.app.run(host="127.0.0.1", port=8000)
