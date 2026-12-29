"""Checks CPU, memory, disk and the web app. Logs incidents and recoveries."""
import json
import logging
import os
import shutil
import time
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent
STATE_FILE = BASE / "state.json"
URL = os.getenv("APP_URL", "http://127.0.0.1:5000/health")
WEBHOOK = os.getenv("ALERT_WEBHOOK")  # optional Slack-style webhook
LIMITS = {"cpu": 85.0, "memory": 85.0, "disk": 90.0}  # percent

logging.basicConfig(filename=BASE / "monitor.log", level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")


def cpu_percent():
    def read():
        values = [int(v) for v in Path("/proc/stat").read_text().split("\n")[0].split()[1:9]]
        return values[3] + values[4], sum(values)  # idle + iowait, total

    idle1, total1 = read()
    time.sleep(1)
    idle2, total2 = read()
    return 100 * (1 - (idle2 - idle1) / max(total2 - total1, 1))


def memory_percent():
    info = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        key, value = line.split(":")
        info[key] = int(value.split()[0])
    return 100 * (1 - info["MemAvailable"] / info["MemTotal"])


def disk_percent():
    usage = shutil.disk_usage("/")
    return 100 * usage.used / (usage.used + usage.free)


def app_is_up():
    try:
        with urllib.request.urlopen(URL, timeout=5) as response:
            return response.status == 200
    except OSError:
        return False


def alert(message, level=logging.WARNING):
    logging.log(level, message)
    print(message)
    if WEBHOOK:
        try:
            request = urllib.request.Request(
                WEBHOOK, data=json.dumps({"text": message}).encode(),
                headers={"Content-Type": "application/json", "User-Agent": "server-monitor"})
            urllib.request.urlopen(request, timeout=5)
        except (OSError, ValueError) as error:
            logging.error("Could not send alert: %s", error)


def main():
    readings = {"cpu": cpu_percent(), "memory": memory_percent(), "disk": disk_percent()}
    problems = {name: f"{name} at {value:.0f}%"
                for name, value in readings.items() if value >= LIMITS[name]}
    if not app_is_up():
        problems["app"] = f"app not responding at {URL}"

    try:
        previous = json.loads(STATE_FILE.read_text())
    except (OSError, ValueError):
        previous = []

    # Alert only when something changes, so one fault is not reported every minute
    for name, detail in problems.items():
        if name not in previous:
            alert(f"INCIDENT: {detail}")
    for name in previous:
        if name not in problems:
            alert(f"RECOVERED: {name}", logging.INFO)

    STATE_FILE.write_text(json.dumps(list(problems)))
    logging.info("cpu=%.0f memory=%.0f disk=%.0f app=%s", *readings.values(),
                 "down" if "app" in problems else "up")


if __name__ == "__main__":
    main()
