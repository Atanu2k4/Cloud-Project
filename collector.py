#!/usr/bin/env python3
import json
import os
import time
import requests

SERVER_URL = os.environ.get("SERVER_URL")
API_KEY = os.environ.get("API_KEY")
if not SERVER_URL:
    raise RuntimeError("SERVER_URL environment variable must be set")
if not API_KEY:
    raise RuntimeError("API_KEY environment variable must be set")
SERVER_URL = SERVER_URL.rstrip("/")
TOPO_FILE = "/tmp/topology.json"
INTERVAL = 2  # seconds


def read_iface(iface):
    base = f"/sys/class/net/{iface}"
    try:
        def num(name):
            with open(f"{base}/statistics/{name}") as f:
                return int(f.read())
        with open(f"{base}/operstate") as f:
            state = f.read().strip()
        return {
            "rx_bytes": num("rx_bytes"), "tx_bytes": num("tx_bytes"),
            "rx_packets": num("rx_packets"), "tx_packets": num("tx_packets"),
            "up": state not in ("down", "lowerlayerdown"),
        }
    except (FileNotFoundError, ValueError):
        return None


def main():
    prev = {}  # link id -> (timestamp, total_bytes)
    print(f"Collector sending to {SERVER_URL}")
    while True:
        try:
            with open(TOPO_FILE) as f:
                topo = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            print("Waiting for /tmp/topology.json (is topo.py running?)")
            time.sleep(INTERVAL)
            continue

        now = time.time()
        links = []
        for l in topo["links"]:
            c = read_iface(l["iface"])
            if c is None:
                continue
            total_bytes = c["rx_bytes"] + c["tx_bytes"]
            total_packets = c["rx_packets"] + c["tx_packets"]

            bps = 0.0
            p = prev.get(l["id"])
            if p and now > p[0]:
                delta = max(0, total_bytes - p[1])
                bps = delta * 8 / (now - p[0])
            prev[l["id"]] = (now, total_bytes)

            links.append({
                "id": l["id"], "source": l["source"], "target": l["target"],
                "up": c["up"], "bps": round(bps, 1),
                "packets": total_packets, "bytes": total_bytes,
            })

        payload = {"timestamp": now, "nodes": topo["nodes"], "links": links}
        try:
            r = requests.post(f"{SERVER_URL}/api/update", json=payload,
                              headers={"x-api-key": API_KEY}, timeout=5)
            if r.status_code != 200:
                print("Server replied", r.status_code, r.text)
        except requests.RequestException as e:
            print("Send failed:", e)

        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
