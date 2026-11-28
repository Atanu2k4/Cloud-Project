# Cloud-Based Network Topology and Traffic Visualization System

## Project Description

This project implements a network visualization application that represents
hosts, switches, routers, and their connections. Ubuntu on VirtualBox and
Mininet are used to create a small virtual network topology and generate network
traffic. An Amazon EC2 instance can host the dashboard.

The website displays the network structure, communication paths, link status,
throughput, packet counts, and traffic history. The project demonstrates:

- Network virtualization
- Software-defined networking (SDN) concepts
- Cloud networking
- Software-based traffic monitoring
- Data visualization in a web dashboard

## System Architecture

```text
Ubuntu VirtualBox VM
       |
       | Mininet topology
       v
topo.py --> /tmp/topology.json
                 |
                 v
collector.py -- reads Linux interface counters
                 |
                 | HTTPS or HTTP: POST /api/update
                 v
Amazon EC2 or local FastAPI server
                 |
                 +-- /api/state
                 +-- /api/history
                 +-- Web dashboard
```

### Components

- `topo.py` creates the Mininet topology and exports it to
  `/tmp/topology.json`.
- `collector.py` reads interface traffic counters from
  `/sys/class/net`, calculates throughput, and sends topology updates to the
  FastAPI server.
- `main.py` authenticates collector updates and maintains the current topology
  and recent traffic history in memory.
- `index.html` provides the browser dashboard using vis-network and Chart.js.

## Network Topology

The virtual network contains:

- `r1`: Linux router with IP forwarding enabled
- `s1` and `s2`: Open vSwitch switches
- `h1` and `h2`: Hosts on `10.0.1.0/24`
- `h3` and `h4`: Hosts on `10.0.2.0/24`
- iperf3 servers on `h3` and `h4`

```text
h1 --- s1 --- r1 --- s2 --- h3
h2 ---/       |       \--- h4
```

The router connects the two subnets, while the switches and hosts provide
paths for testing connectivity and generating traffic.

## Features

- Interactive network topology graph
- Host, switch, and router node types
- Link status and throughput visualization
- Communication-path selection and route highlighting
- Per-link packet, byte, and throughput statistics
- Approximately five minutes of traffic history
- API-key authentication for collector updates
- Live dashboard status and collector connectivity detection

## Requirements

### Virtual Network VM

- Ubuntu
- VirtualBox
- Python 3
- Mininet
- Open vSwitch
- iperf3
- Python `requests` package
- Root access

### Dashboard Server

- Python 3
- FastAPI
- Uvicorn
- Python `requests`

Install the Python packages:

```bash
python3 -m pip install fastapi uvicorn requests
```

Install Mininet and iperf3 on Ubuntu:

```bash
sudo apt update
sudo apt install mininet openvswitch-switch iperf3
```

Package names may vary by Ubuntu release.

## Configuration

Set the same API key for the server and collector. Both `API_KEY` and
`SERVER_URL` are required by the collector; the server also requires
`API_KEY`. Use a strong random key and never commit it to source control.

```bash
export API_KEY="replace-with-a-long-random-value"
```

Configure the collector's server address (use the actual dashboard host and
port; do not use `localhost` when the dashboard is on EC2):

```bash
export SERVER_URL="http://localhost:8000"
```

For an EC2 deployment, use the instance's public IP or DNS name:

```bash
export SERVER_URL="http://<EC2-PUBLIC-DNS>:8000"
```

| Variable | Default | Used by |
| --- | --- | --- |
| `API_KEY` | Required | Server and collector |
| `SERVER_URL` | Required | Collector |

## Running Locally

1. Start the FastAPI server:

   ```bash
   uvicorn main:app --host 0.0.0.0 --port 8000
   ```

2. Open `http://localhost:8000` in a browser.

3. Start the Mininet topology on the Ubuntu VM:

   ```bash
   sudo python3 topo.py
   ```

4. Start the collector in a separate terminal on the Ubuntu VM:

   ```bash
   python3 collector.py
   ```

The collector reads topology and interface data every two seconds and posts it
to the dashboard server.

## Generating Network Traffic

Mininet prints an interactive CLI after the topology starts. Generate traffic
from that CLI:

```text
mininet> pingall
mininet> h1 iperf3 -c h3
mininet> h2 iperf3 -c h4
mininet> h1 iperf3 -u -c h3 -b 20M
```

The iperf3 servers on `h3` and `h4` start automatically. Enter `exit` or press
`Ctrl-D` to stop the topology.

## Amazon EC2 Deployment

1. Create an Ubuntu EC2 instance.
2. Configure the instance security group to allow:
   - TCP port `8000` for the dashboard, or
   - HTTP/HTTPS ports `80` or `443` when using a reverse proxy.
3. Install Python, FastAPI, and Uvicorn on the instance.
4. Copy the project files to the instance.
5. Set a strong `API_KEY`.
6. Start the server:

   ```bash
   export API_KEY="replace-with-a-long-random-value"
   uvicorn main:app --host 0.0.0.0 --port 8000
   ```

7. In the VirtualBox VM, set `SERVER_URL` to the EC2 public DNS or IP address.
8. Start `topo.py` and `collector.py` in the VM.
9. Open the EC2 dashboard URL in a browser.

Restrict dashboard and API access to trusted networks where possible. Use an
HTTPS reverse proxy and firewall rules before exposing the service publicly.

## API

### `POST /api/update`

Accepts a topology snapshot from `collector.py`.

```text
Header: x-api-key: <API_KEY>
```

Example payload:

```json
{
  "timestamp": 1730000000,
  "nodes": [
    {"id": "h1", "type": "host"}
  ],
  "links": [
    {
      "id": "s1-h1",
      "source": "h1",
      "target": "s1",
      "up": true,
      "bps": 125000,
      "packets": 100,
      "bytes": 50000
    }
  ]
}
```

### `GET /api/state`

Returns the latest topology and the age of the latest collector update.

```json
{
  "nodes": [],
  "links": [],
  "age": null
}
```

### `GET /api/history`

Returns up to 150 throughput samples recorded by the server.

## Troubleshooting

- **Waiting for collector data:** Confirm that `topo.py` wrote
  `/tmp/topology.json` and start `collector.py`.
- **`Send failed`:** Check `SERVER_URL`, EC2 security groups, and network
  connectivity.
- **Server replies `401`:** Set the same `API_KEY` on the server and collector.
- **No traffic displayed:** Generate traffic using `ping` or iperf3.
- **Topology cannot start:** Run `topo.py` with `sudo` and verify that
  Mininet and Open vSwitch are installed.
- **Dashboard cannot load on EC2:** Open the required port in the EC2 security
  group and confirm that Uvicorn is listening on `0.0.0.0`.
- **Static page error:** `main.py` serves `static/index.html`; place
  `index.html` in the project's `static` directory or update the file path.
