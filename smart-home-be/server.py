from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from random import choice, randint, uniform
from time import monotonic
from uuid import uuid4

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR.parent / "smart-home-fe"

DEFAULT_DEVICE_ID = "esp32-smart-home"
DEFAULT_ROOM = "Phong khach"
MAX_HISTORY = 240
MAX_ALERTS = 100

RULES = {
    "temperatureHigh": 35.0,
    "humidityLow": 35.0,
    "gasAnalogHigh": 1800,
    "staleDeviceSeconds": 20,
}

DEFAULT_COMMANDS = {
    "light": False,
    "fan": False,
    "autoMode": True,
    "buzzerMuted": False,
}

devices = {}
history = deque(maxlen=MAX_HISTORY)
alerts = deque(maxlen=MAX_ALERTS)
latest_data = {}


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def to_float(value, default=0.0):
    try:
        if value is None or value == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def to_int(value, default=0):
    try:
        if value is None or value == "":
            return default
        return int(float(value))
    except (TypeError, ValueError):
        return default


def to_bool(value, default=False):
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on", "co", "có"}
    return default


def default_telemetry(device_id=DEFAULT_DEVICE_ID):
    return {
        "deviceId": device_id,
        "room": DEFAULT_ROOM,
        "firmwareVersion": None,
        "temperature": 0.0,
        "humidity": 0.0,
        "heatIndex": 0.0,
        "gasAnalog": 0,
        "gasDetected": False,
        "flameDetected": False,
        "light": False,
        "fan": False,
        "buzzer": False,
        "autoMode": True,
        "buzzerMuted": False,
        "rssi": None,
        "uptimeSeconds": 0,
        "riskLevel": "unknown",
        "reasons": [],
        "recommendedActions": [],
        "updatedAt": None,
    }


def make_device(device_id):
    created_at = now_iso()
    return {
        "deviceId": device_id,
        "room": DEFAULT_ROOM,
        "createdAt": created_at,
        "updatedAt": None,
        "lastSeen": None,
        "_lastSeenMono": 0,
        "telemetry": default_telemetry(device_id),
        "commands": DEFAULT_COMMANDS.copy(),
        "commandUpdatedAt": created_at,
        "riskLevel": "unknown",
        "reasons": [],
        "recommendedActions": [],
        "lastAlertSignature": None,
    }


def ensure_device(device_id):
    device_id = device_id or DEFAULT_DEVICE_ID
    if device_id not in devices:
        devices[device_id] = make_device(device_id)
    return devices[device_id]


def is_device_online(device):
    last_seen = device.get("_lastSeenMono", 0)
    return bool(last_seen) and monotonic() - last_seen <= RULES["staleDeviceSeconds"]


def device_response(device):
    return {
        "deviceId": device["deviceId"],
        "room": device["room"],
        "createdAt": device["createdAt"],
        "updatedAt": device["updatedAt"],
        "lastSeen": device["lastSeen"],
        "online": is_device_online(device),
        "telemetry": device["telemetry"],
        "commands": device["commands"],
        "commandUpdatedAt": device["commandUpdatedAt"],
        "riskLevel": device["riskLevel"],
        "reasons": device["reasons"],
        "recommendedActions": device["recommendedActions"],
    }


def evaluate_safety(data):
    severity = 0
    reasons = []
    actions = []

    def mark(level, reason, action):
        nonlocal severity
        severity = max(severity, level)
        reasons.append(reason)
        actions.append(action)

    if data["flameDetected"]:
        mark(2, "Phat hien lua", "Tat thiet bi dien, kich hoat coi bao va kiem tra khu vuc ngay.")

    if data["gasDetected"]:
        mark(2, "Phat hien gas/khoi", "Mo quat thong gio, tat nguon lua va canh bao nguoi trong nha.")
    elif data["gasAnalog"] >= RULES["gasAnalogHigh"]:
        mark(1, "Nong do gas tang cao", "Theo doi MQ2 va tang thong gio phong.")

    if data["temperature"] >= RULES["temperatureHigh"]:
        mark(1, "Nhiet do cao", "Bat quat hoac dieu hoa de on dinh moi truong.")

    if data["humidity"] and data["humidity"] <= RULES["humidityLow"]:
        mark(1, "Do am thap", "Can bang do am de bao ve suc khoe va thiet bi.")

    if severity == 0:
        return "normal", [], ["He thong hoat dong binh thuong."]
    if severity == 1:
        return "warning", reasons, actions
    return "critical", reasons, actions


def register_alert(device, data, risk_level, reasons, actions):
    if risk_level == "normal":
        device["lastAlertSignature"] = None
        return None

    signature = f"{risk_level}:{'|'.join(reasons)}"
    if device.get("lastAlertSignature") == signature:
        return None

    alert = {
        "id": str(uuid4()),
        "deviceId": data["deviceId"],
        "room": data["room"],
        "level": risk_level,
        "reasons": reasons,
        "recommendedActions": actions,
        "createdAt": data["updatedAt"],
        "resolved": False,
    }
    alerts.appendleft(alert)
    device["lastAlertSignature"] = signature
    return alert


def normalize_telemetry(payload):
    device_id = str(payload.get("deviceId") or DEFAULT_DEVICE_ID)
    room = str(payload.get("room") or DEFAULT_ROOM)

    return {
        "deviceId": device_id,
        "room": room,
        "firmwareVersion": payload.get("firmwareVersion"),
        "temperature": round(to_float(payload.get("temperature")), 2),
        "humidity": round(to_float(payload.get("humidity")), 2),
        "heatIndex": round(to_float(payload.get("heatIndex")), 2),
        "gasAnalog": to_int(payload.get("gasAnalog")),
        "gasDetected": to_bool(payload.get("gasDetected")),
        "flameDetected": to_bool(payload.get("flameDetected")),
        "light": to_bool(payload.get("light")),
        "fan": to_bool(payload.get("fan")),
        "buzzer": to_bool(payload.get("buzzer")),
        "autoMode": to_bool(payload.get("autoMode"), True),
        "buzzerMuted": to_bool(payload.get("buzzerMuted")),
        "rssi": payload.get("rssi"),
        "uptimeSeconds": to_int(payload.get("uptimeSeconds")),
        "updatedAt": now_iso(),
    }


def store_telemetry(payload):
    global latest_data

    data = normalize_telemetry(payload)
    risk_level, reasons, actions = evaluate_safety(data)

    data["riskLevel"] = risk_level
    data["reasons"] = reasons
    data["recommendedActions"] = actions

    device = ensure_device(data["deviceId"])
    device["room"] = data["room"]
    device["updatedAt"] = data["updatedAt"]
    device["lastSeen"] = data["updatedAt"]
    device["_lastSeenMono"] = monotonic()
    device["telemetry"] = data
    device["riskLevel"] = risk_level
    device["reasons"] = reasons
    device["recommendedActions"] = actions

    history.append(data)
    latest_data = data
    alert = register_alert(device, data, risk_level, reasons, actions)

    return data, device, alert


def read_limit(default=60, maximum=MAX_HISTORY):
    return max(1, min(maximum, to_int(request.args.get("limit"), default)))


devices[DEFAULT_DEVICE_ID] = make_device(DEFAULT_DEVICE_ID)
latest_data = devices[DEFAULT_DEVICE_ID]["telemetry"]


@app.get("/")
def frontend():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.get("/health")
def health():
    return jsonify({
        "status": "ok",
        "service": "smart-home-be",
        "time": now_iso(),
    })


@app.route("/api/telemetry", methods=["GET", "POST"])
def telemetry():
    if request.method == "GET":
        return jsonify(latest_data)

    payload = request.get_json(silent=True) or {}
    if not payload:
        return jsonify({"error": "JSON body is required"}), 400

    data, device, alert = store_telemetry(payload)
    print("Telemetry received:", data)

    return jsonify({
        "message": "OK",
        "data": data,
        "device": device_response(device),
        "alert": alert,
    })


@app.get("/api/telemetry/latest")
def latest():
    return jsonify(latest_data)


@app.get("/api/telemetry/history")
def telemetry_history():
    limit = read_limit()
    device_id = request.args.get("deviceId")
    records = list(history)

    if device_id:
        records = [item for item in records if item["deviceId"] == device_id]

    return jsonify(records[-limit:])


@app.get("/api/dashboard")
def dashboard():
    limit = read_limit(default=80)
    return jsonify({
        "serverTime": now_iso(),
        "latest": latest_data,
        "devices": [device_response(device) for device in devices.values()],
        "history": list(history)[-limit:],
        "alerts": list(alerts)[:20],
        "rules": RULES,
    })


@app.get("/api/devices")
def list_devices():
    return jsonify([device_response(device) for device in devices.values()])


@app.get("/api/devices/<device_id>")
def get_device(device_id):
    return jsonify(device_response(ensure_device(device_id)))


@app.route("/api/devices/<device_id>/commands", methods=["GET", "PUT", "POST"])
def device_commands(device_id):
    device = ensure_device(device_id)

    if request.method == "GET":
        return jsonify({
            "deviceId": device_id,
            "commands": device["commands"],
            "updatedAt": device["commandUpdatedAt"],
        })

    payload = request.get_json(silent=True) or {}
    command_payload = payload.get("commands") if isinstance(payload.get("commands"), dict) else payload

    for key in DEFAULT_COMMANDS:
        if key in command_payload:
            device["commands"][key] = to_bool(command_payload[key], device["commands"][key])

    device["commandUpdatedAt"] = now_iso()
    return jsonify({
        "message": "Commands updated",
        "deviceId": device_id,
        "commands": device["commands"],
        "updatedAt": device["commandUpdatedAt"],
    })


@app.route("/api/rules", methods=["GET", "PUT"])
def rules():
    if request.method == "GET":
        return jsonify(RULES)

    payload = request.get_json(silent=True) or {}
    for key, current_value in RULES.items():
        if key in payload:
            if isinstance(current_value, int):
                RULES[key] = to_int(payload[key], current_value)
            else:
                RULES[key] = to_float(payload[key], current_value)

    return jsonify({
        "message": "Rules updated",
        "rules": RULES,
    })


@app.get("/api/alerts")
def list_alerts():
    limit = read_limit(default=20, maximum=MAX_ALERTS)
    return jsonify(list(alerts)[:limit])


@app.post("/api/demo/sample")
def demo_sample():
    scenario = (request.get_json(silent=True) or {}).get("scenario") or request.args.get("scenario") or "normal"
    scenario = scenario.lower()

    payload = {
        "deviceId": DEFAULT_DEVICE_ID,
        "room": DEFAULT_ROOM,
        "firmwareVersion": "demo",
        "temperature": round(uniform(26, 31), 1),
        "humidity": round(uniform(45, 70), 1),
        "heatIndex": round(uniform(27, 33), 1),
        "gasAnalog": randint(250, 850),
        "gasDetected": False,
        "flameDetected": False,
        "light": choice([True, False]),
        "fan": choice([True, False]),
        "buzzer": False,
        "autoMode": True,
        "buzzerMuted": False,
        "rssi": randint(-70, -40),
        "uptimeSeconds": randint(100, 50000),
    }

    if scenario == "hot":
        payload.update({"temperature": round(uniform(35, 40), 1), "humidity": round(uniform(30, 45), 1)})
    elif scenario == "gas":
        payload.update({"gasAnalog": randint(2100, 3200), "gasDetected": True, "fan": True, "buzzer": True})
    elif scenario == "fire":
        payload.update({"temperature": round(uniform(42, 55), 1), "flameDetected": True, "fan": True, "buzzer": True})

    data, device, alert = store_telemetry(payload)
    return jsonify({
        "message": "Demo sample created",
        "scenario": scenario,
        "data": data,
        "device": device_response(device),
        "alert": alert,
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=3000, debug=True)
