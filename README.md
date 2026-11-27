# Cloud-Based Network Topology and Traffic Visualization

A Python-based network monitoring project that combines a Mininet topology, a
traffic collector, and a FastAPI dashboard. It displays the live topology,
link status and throughput, network communication paths, and recent traffic
history in a browser.

## Architecture

```text
Mininet topology (topo.py)
        |
        | writes /tmp/topology.json
        v
Traffic collector (collector.py)
        |
        | POST /api/update with an API key
        v
FastAPI server (main.py)
        |
        +-- /api/state
        +-- /api/history
        +-- Dashboard (index.html)
```

The components use the following roles:

- `topo.py` creates a two-subnet Mininet network with hosts, switches and a
  Linux router. It exports the topology to `/tmp/topology.json`.
- `collector.py` reads interface counters from Linux `/sys/class/net`, computes
  per-link throughput, and posts snapshots to the FastAPI server every two
  seconds.
- `main.py` validates the collector API key and keeps the latest topology and
  up to 150 traffic samples in memory.
- `index.html` renders the topology with vis-network and plots throughput
  history with Chart.js.

## Topology

The default topology contains:

- `r1`, a Linux router connecting two subnets
- `s1` and `s2`, Open vSwitch switches
- `h1` and `h2`, hosts on `10.0.1.0/24`
- `h3` and `h4`, hosts on `10.0.2.0/24`
- iperf3 servers on `h3` and `h4`

```text
h1 --- s1 --- r1 --- s2 --- h3
h2 ---/       |       \--- h4
               r1
```

## Requirements

Run the Mininet components on a Linux machine or VM with root access:

- Python 3
- Mininet
- Open vSwitch
- iperf3
- FastAPI
- Uvicorn
- `requests`

Install the Python server dependencies in an active virtual environment:

```bash
python3 -m pip install fastapi uvicorn requests
```

On Debian or Ubuntu, Mininet and iperf3 can generally be installed with:

```bash
sudo apt update
sudo apt install mininet openvswitch-switch iperf3
```

Package names and availability can vary by Linux distribution.

## Configuration

Both the server and collector use the `API_KEY` environment variable. Set the
same non-default value for both processes:

```bash
export API_KEY="replace-with-a-long-random-value"
```

The collector also supports `SERVER_URL`:

```bash
export SERVER_URL="http://localhost:8000"
```

Defaults:

| Variable | Default | Used by |
| --- | --- | --- |
| `API_KEY` | `changeme` | Server and collector |
| `SERVER_URL` | `http://localhost:8000` | Collector |

For a deployed server, replace `localhost` with a reachable host or URL and
always replace the default API key.

## Running the Project

1. Start the FastAPI dashboard server:

   ```bash
   uvicorn main:app --host 0.0.0.0 --port 8000
   ```

2. Open `http://localhost:8000` in a browser.

3. In a separate terminal on the Mininet Linux host, start the topology:

   ```bash
   sudo python3 topo.py
   ```

   The script opens a Mininet CLI after creating the topology and writing
   `/tmp/topology.json`.

4. Start the collector from the Mininet host:

   ```bash
   python3 collector.py
   ```

The collector sends a snapshot every two seconds. Keep `topo.py`, the collector,
and the server running simultaneously.

## Generating Traffic

Within the Mininet CLI, test connectivity or start traffic with iperf3. For
example:

```text
mininet> pingall
mininet> h1 iperf3 -c h3
```

Additional traffic tests can be run in the Mininet CLI, for example:

```text
mininet> h2 iperf3 -c h4
mininet> h1 iperf3 -u -c h3 -b 20M
```

Press `Ctrl-D` or enter `exit` in the Mininet CLI to stop the topology.

## API

### `POST /api/update`

Accepts a topology snapshot from the collector.

Headers:

```text
x-api-key: <API_KEY>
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

Returns the latest nodes, links and collector data age:

```json
{
  "nodes": [],
  "links": [],
  "age": null
}
```

### `GET /api/history`

Returns up to 150 recorded throughput samples. The server retains approximately
five minutes of history at the collector's two-second interval.

## Troubleshooting

- **Dashboard shows "Waiting for collector data":** Start `collector.py` and
  verify that `/tmp/topology.json` exists.
- **Collector reports `Send failed`:** Confirm that `SERVER_URL` is reachable
  and the server is running.
- **Server replies `401`:** Set the same `API_KEY` in the server and collector.
- **Server replies `404` for `/`:** The dashboard requires `index.html` to be
  available at `static/index.html`, as referenced by `main.py`.
- **Topology cannot start:** Run `topo.py` as root and confirm Open vSwitch and
  Mininet are installed.
- **No throughput appears:** Generate traffic with the Mininet CLI or iperf3;
  idle interfaces normally report zero throughput.