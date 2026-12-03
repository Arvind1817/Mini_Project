
from flask import Flask, jsonify, send_from_directory
import serial
import threading
import time

app = Flask(__name__)

# Change COM5 to the Arduino port shown in Arduino IDE.
PORT = "COM5"
BAUD = 9600

latest = {
    "temperature": None,
    "ph": None,
    "tds": None,
    "connected": False,
    "updated": None,
    "error": "Waiting for Arduino"
}


def read_arduino():
    global latest

    while True:
        try:
            with serial.Serial(PORT, BAUD, timeout=2) as board:
                # Opening the serial port may reset the Arduino.
                time.sleep(2)

                latest["connected"] = True
                latest["error"] = ""

                while True:
                    line = board.readline().decode(
                        "utf-8", errors="ignore"
                    ).strip()

                    # Expected: temperature,pH,TDS
                    parts = line.split(",")

                    if len(parts) != 3:
                        continue

                    try:
                        temperature = float(parts[0])
                        ph = float(parts[1])
                        tds = float(parts[2])
                    except ValueError:
                        # Ignore text or incomplete lines.
                        continue

                    latest.update({
                        "temperature": temperature,
                        "ph": ph,
                        "tds": tds,
                        "connected": True,
                        "updated": time.strftime("%H:%M:%S"),
                        "error": ""
                    })

        except Exception as exc:
            latest["connected"] = False
            latest["error"] = str(exc)
            time.sleep(3)


@app.route("/api/latest")
def api_latest():
    return jsonify(latest)


@app.route("/")
def dashboard():
    return send_from_directory(".", "dashboard.html")


if __name__ == "__main__":
    threading.Thread(
        target=read_arduino,
        daemon=True
    ).start()

    print("Milk Testing Dashboard backend starting...")
    print("Open http://127.0.0.1:5000 in your browser.")
    print("Arduino port:", PORT)
    print("Serial baud rate:", BAUD)

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
