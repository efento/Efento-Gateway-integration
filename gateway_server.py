import json
import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv
from flask import Flask, jsonify, request

PROJECT_DIR = Path(__file__).resolve().parent
load_dotenv(PROJECT_DIR / ".env")

app = Flask(__name__)

DATABASE_CONFIG = {
    "host": os.getenv("DATABASE_HOST", "localhost"),
    "port": int(os.getenv("DATABASE_PORT", "5432")),
    "user": os.getenv("DATABASE_USER", "postgres"),
    "password": os.getenv("DATABASE_PASSWORD"),
    "dbname": os.getenv("DATABASE_NAME", "efento_gateway"),
}


@app.route("/api/v4/measurements", methods=["POST"])
def receive_measurements():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("measurements"), list):
        return jsonify({"error": "Invalid measurements JSON"}), 400

    records = []
    accepted_handles = []
    try:
        for measurement in data["measurements"]:
            if not isinstance(measurement, dict):
                raise ValueError("Invalid measurement object")
            params = measurement["params"]
            if not isinstance(params, list):
                raise ValueError("Invalid params list")
            for param in params:
                if not isinstance(param, dict):
                    raise ValueError("Invalid parameter object")
                records.append((
                    measurement["measured_at"],
                    measurement["serial"],
                    measurement["battery"],
                    measurement.get("signal"),
                    param["channel"],
                    param["type"],
                    str(param["value"]),
                    param.get("status"),
                ))
            handle = measurement.get("response_handle")
            if handle is not None:
                if not isinstance(handle, int) or isinstance(handle, bool):
                    raise ValueError("Invalid response_handle")
                if handle not in accepted_handles:
                    accepted_handles.append(handle)
    except (KeyError, TypeError, ValueError) as error:
        print(f"Invalid measurement data: {error}")
        return jsonify({"error": "Invalid measurement data"}), 400

    conn = None
    try:
        conn = psycopg2.connect(**DATABASE_CONFIG)
        with conn.cursor() as cursor:
            cursor.executemany(
                """
                INSERT INTO measurements
                (measured_at, serial_number, battery, signal, channel, type, value, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                records,
            )
        conn.commit()
    except psycopg2.Error as error:
        if conn is not None:
            conn.rollback()
        print(f"Measurement database error: {error}")
        return jsonify({"error": "Database temporarily unavailable"}), 503
    finally:
        if conn is not None:
            conn.close()

    print(f"Saved {len(records)} measurement parameters from {len(data['measurements'])} measurements.")
    return jsonify({"Y": accepted_handles, "N": []}), 201


@app.route("/api/v2/gateways/heartbeat", methods=["POST"])
def receive_heartbeat():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid heartbeat JSON"}), 400

    conn = None
    try:
        conn = psycopg2.connect(**DATABASE_CONFIG)
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO heartbeats (gateway_mac, payload) VALUES (%s, %s::jsonb)",
                (data.get("mac"), json.dumps(data)),
            )
        conn.commit()
    except psycopg2.Error as error:
        if conn is not None:
            conn.rollback()
        print(f"Heartbeat database error: {error}")
        return jsonify({"error": "Database temporarily unavailable"}), 503
    finally:
        if conn is not None:
            conn.close()

    print(f"Saved heartbeat from gateway {data.get('mac', 'unknown')}.")
    return jsonify({"status": "ok"}), 201


if __name__ == "__main__":
    host = os.getenv("SERVER_HOST", "0.0.0.0")
    port = int(os.getenv("SERVER_PORT", "5000"))
    print(f"Starting Efento Gateway server on {host}:{port}")
    app.run(host=host, port=port)
