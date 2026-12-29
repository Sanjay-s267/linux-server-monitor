# Linux Server Monitor

Run on Ubuntu (a VM, WSL or a cloud server).

## 1. Set up
    sudo apt update && sudo apt install -y python3-venv cron curl
    unzip server-monitor.zip && cd server-monitor
    python3 -m venv .venv && .venv/bin/pip install flask

## 2. Run the app as a service
Run this inside the project folder. It restarts the app if it crashes.

    sudo tee /etc/systemd/system/demoapp.service >/dev/null <<UNIT
    [Unit]
    Description=Demo Flask app
    After=network.target

    [Service]
    User=$USER
    WorkingDirectory=$PWD
    ExecStart="$PWD/.venv/bin/python" app.py
    Restart=on-failure

    [Install]
    WantedBy=multi-user.target
    UNIT
    sudo systemctl daemon-reload && sudo systemctl enable --now demoapp
    curl http://127.0.0.1:5000/health

(This uses Flask's development server, which is fine for practice but not for production.)

On WSL, systemd must be enabled first.

## 3. Check every minute with cron
    (crontab -l 2>/dev/null; echo "* * * * * cd \"$PWD\" && .venv/bin/python monitor.py >> cron.log 2>&1") | crontab -

## 4. Practise an incident
    sudo systemctl stop demoapp     # wait a minute
    tail monitor.log                # shows INCIDENT
    sudo systemctl status demoapp
    journalctl -u demoapp -n 20
    sudo systemctl start demoapp    # wait a minute, then check for RECOVERED

Write down what broke, how you noticed, how you fixed it and how to prevent it.

## Dashboard
    .venv/bin/python dashboard_v3.py
Open http://127.0.0.1:8000

Shows live CPU and memory, service, network and DNS checks, uptime,
statistical anomaly detection, rule-based advice and incident reports.

## AI assistant
Run dashboard_ai.py with Ollama and the llama3.2:1b model.
