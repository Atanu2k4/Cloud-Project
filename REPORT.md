# Cloud-Based Network Topology and Traffic Visualization System

## Presentation and Demonstration Guide

### Project status

The application and data pipeline were previously demonstrated:

- The FastAPI dashboard is deployed on EC2 as the `dashboard` systemd service
  and listens on port `5000`.
- The Mininet topology runs on an Ubuntu VM.
- The collector previously sent topology and traffic updates to EC2 through an
  SSH tunnel.
- The dashboard API returned seven nodes and six links, with a recent update
  age. Traffic generation with iperf3 updated the displayed statistics.

**Current follow-up:** EC2 was shown as running with public IPv4
`16.178.234.216`, but a later SSH attempt to port `22` was refused. The SSH
tunnel and collector cannot run until SSH access is restored. Public access
must also be tested from outside the VM's network before claiming that the
dashboard is globally reachable.

## 1. Project Overview

### Objective

Build a web application that visualizes hosts, switches, routers, links,
communication paths, and basic network traffic statistics. The project uses
Ubuntu in VirtualBox and Mininet for the virtual network, and Amazon EC2 to
host the dashboard.

### Demonstration goals

Show that the system can:

1. Build a virtual network with Mininet.
2. Verify connectivity between network hosts.
3. Collect interface counters and calculate throughput.
4. Send topology and traffic data to the EC2 dashboard.
5. Display the topology, communication paths, link states, and traffic history
   in a browser.

### Architecture

```text
Browser
  | public HTTP URL (verify before presentation)
  v
Amazon EC2: FastAPI dashboard on port 5000
  |                         ^
  | serves dashboard        | POST /api/update
  |                         |
  +-------------------------+
                            |
                     SSH tunnel
                            |
Ubuntu VirtualBox VM        |
  Mininet topology --> /tmp/topology.json
        |                   |
        +--> collector -----+
             reads interface counters
```

The SSH tunnel carries collector updates from the VM to EC2. It is not the
public website URL. Viewers reach the dashboard through the EC2 public address
and port when the EC2 security group allows it.

### Main components

- `topo.py`: creates the Mininet hosts, switches, router, links, and
  `/tmp/topology.json`.
- `collector.py`: reads Linux interface counters, calculates bits per second,
  and posts updates to the server.
- `main.py`: provides the FastAPI dashboard and API endpoints.
- `static/index.html`: displays the network graph, communication path, link
  statistics, and throughput chart.

The topology uses Mininet's `OVSController`. Ryu was installed during setup but
is **not** integrated into the demonstrated topology.

## 2. Deployment Details

### EC2 dashboard

The dashboard files are deployed at:

```text
/home/ubuntu/app/main.py
/home/ubuntu/app/static/index.html
```

The `dashboard` systemd service starts Uvicorn on `0.0.0.0:5000`. The API key
is configured in the EC2 service environment; do not put the key in this
report, source code, screenshots, or a public repository.

Useful EC2 verification commands:

```bash
sudo systemctl status dashboard --no-pager
sudo ss -lntp | grep ':5000'
curl -i http://127.0.0.1:5000/api/state
```

Expected: the service is `active (running)`, the listener is on port `5000`,
and the local API returns `200 OK`.

### Security-group requirement for a public URL

In the AWS Console, select the EC2 instance and edit the inbound rules of the
security group attached to it. For a temporary public class demonstration, add:

- Type: Custom TCP
- Port: `5000`
- Source: `0.0.0.0/0` (any IPv4 address)

This makes the dashboard available over HTTP to the public internet. Restrict
or remove the rule after the demonstration. For long-term use, configure a
domain name and HTTPS rather than exposing the development server directly.

The current public IPv4 address reported during setup was
`16.178.234.216`. It may change if the EC2 instance is stopped and restarted.

The dashboard and SSH rules serve different purposes:

- **TCP 5000 from `0.0.0.0/0`** allows public browsers to open the dashboard.
- **SSH/TCP 22 from the VM's current public egress IP with `/32`** allows the
  VM to create the collector tunnel. Do not expose SSH to `0.0.0.0/0`.

The VM's egress IP was `49.37.40.135` during setup. Recheck it before adding
the SSH rule:

```bash
curl -4 https://checkip.amazonaws.com
```

In the inbound rules of the security group attached to the EC2 instance, add or
verify:

| Purpose | Protocol/port | Source |
| --- | --- | --- |
| SSH tunnel | TCP `22` | Current VM egress IP followed by `/32`, e.g. `49.37.40.135/32` |
| Public dashboard | TCP `5000` | `0.0.0.0/0` for a temporary public demo |

Save the rules and ensure you edited a security group actually attached to the
selected EC2 instance.

## 3. Prepare the Demonstration

Use separate terminals so each long-running process remains visible:

1. Ubuntu VM Terminal 1: Mininet topology and CLI.
2. Ubuntu VM Terminal 2: SSH tunnel to EC2.
3. Ubuntu VM Terminal 3: collector and API checks.
4. Optional EC2 SSH terminal: service status and logs.
5. Browser: dashboard page.

Do not terminate the EC2 instance during the demonstration. Keep the tunnel,
topology, and collector terminals open while showing live updates.

## 4. Step-by-Step Ubuntu VM and EC2 Commands

### Step 1: Start the Mininet topology

In Ubuntu VM Terminal 1:

```bash
cd ~/netviz-vm
```

If a previous Mininet CLI is running, exit it first. Then clear stale Mininet
state and start the topology:

```bash
sudo mn -c
sudo python3 topo.py
```

Wait for the `mininet>` prompt. The topology should write
`/tmp/topology.json` and run its initial connectivity test. Leave this terminal
open.

### Step 2: Start the collector SSH tunnel

First make sure SSH access to EC2 works from the VM. The command must be run
from the VM prompt (`vboxuser@ubuntu-server`), where `cloud-key.pem` exists:

```bash
ls -l ~/netviz-vm/cloud-key.pem
ssh -i ~/netviz-vm/cloud-key.pem ubuntu@16.178.234.216
```

The second command should open an EC2 shell. Type `exit` to return to the VM
before starting the tunnel. Replace the IP if the EC2 console shows a
different current public IPv4 address. Do not type the placeholder text
`CURRENT_EC2_PUBLIC_IP` literally.

If SSH reports `Connection refused`:

1. In AWS Console, open **EC2 → Instances**, select the instance, and verify
   that its state is `Running` and note its current public IPv4 address.
2. Open **Security**, click the security group attached to that instance, and
   verify that inbound SSH/TCP `22` allows the VM's current public egress IP
   followed by `/32`.
3. If SSH is still refused, use the instance's **Connect** option in the AWS
   Console to access it, then check the SSH service:

   ```bash
   sudo systemctl status ssh
   sudo systemctl enable --now ssh
   sudo ss -lntp | grep ':22'
   ```

`Connection refused` occurs before API-key validation. A `Permission denied
(publickey)` error instead means SSH was reached but the key or login
credentials were rejected.

After normal SSH works, open Ubuntu VM Terminal 2 and start the tunnel:

```bash
ssh -i ~/netviz-vm/cloud-key.pem -N \
  -o ExitOnForwardFailure=yes \
  -o ServerAliveInterval=30 \
  -L 18000:127.0.0.1:5000 \
  ubuntu@16.178.234.216
```

Leave the command running. No output after it connects is normal. It forwards
VM port `18000` to EC2's local port `5000`.

The local address `127.0.0.1:18000` only exists while this SSH command is
running. If `curl` reports `Failed to connect` to port `18000`, restart the
tunnel in Terminal 2 and keep that terminal open. Run `curl` from the VM, not
from the EC2 shell.

### Step 3: Verify the tunnel and start the collector

In Ubuntu VM Terminal 3, verify that the dashboard is reachable through the
tunnel:

```bash
curl -i http://127.0.0.1:18000/
curl -i http://127.0.0.1:18000/api/state
```

Both should return `200 OK`. Before the collector starts, state may contain
empty nodes and links.

Start the collector, entering the same API key configured on EC2:

```bash
cd ~/netviz-vm
read -rsp "Paste the EC2 API key: " API_KEY; echo
SERVER_URL="http://127.0.0.1:18000" API_KEY="$API_KEY" python3 collector.py
```

Expected startup message:

```text
Collector sending to http://127.0.0.1:18000
```

Leave the collector running. Avoid `sudo -E`; the collector can read interface
counters without it, and `sudo` may discard environment variables.

### Step 4: Verify that data is arriving

In a second Ubuntu VM terminal, query the state through the tunnel:

```bash
curl -s http://127.0.0.1:18000/api/state
```

Look for nodes such as `h1`, `r1`, and `s1`, links with `"up": true`, and a
recent `"age"` value. A zero `bps` value is normal while the network is idle.

Optional: open another SSH terminal to EC2 and watch server logs:

```bash
ssh -i ~/netviz-vm/cloud-key.pem ubuntu@16.178.234.216
sudo journalctl -u dashboard -f
```

Successful collector requests appear as `POST /api/update` with `200 OK`.
Press `Ctrl+C` to stop viewing the logs; this does not stop the dashboard.

## 5. Presentation Demonstration Script

### Part A: Introduce the project

Suggested narration:

> This project visualizes a small Mininet network running in an Ubuntu virtual
> machine. A collector reads interface counters and sends network state to a
> FastAPI dashboard hosted on Amazon EC2. The browser displays the topology,
> communication paths, link status, and traffic statistics.

### Part B: Show the topology and connectivity

At the Mininet prompt in Terminal 1:

```text
mininet> pingall
```

Explain that the hosts communicate through switches and the Linux router
connects the two subnets. The provided topology uses `OVSController`; do not
describe it as an Ryu-controlled topology.

### Part C: Show live traffic

At the Mininet prompt:

```text
mininet> h1 iperf3 -c h3 -t 20
```

While iperf3 runs, show the dashboard updating link throughput and its history
chart. The collector samples approximately every two seconds.

### Part D: Show the dashboard features

In the browser, demonstrate:

1. Host, switch, and router icons in the topology graph.
2. Link status and throughput labels.
3. Source and destination host selectors.
4. The highlighted communication path.
5. The per-link packets, bytes, and throughput table.
6. The throughput-over-time chart.

### Part E: Show the public URL

The intended URL using the current EC2 public IP is:

```text
http://16.178.234.216:5000/
```

Verify it from a device outside the VM's network, such as a phone using mobile
data. Testing the EC2 public IP from EC2 itself may time out and does not prove
the public URL is unavailable.

**Presentation status check:** earlier tests confirmed the dashboard through
the SSH tunnel, but direct public access timed out. Do not claim global
accessibility until the public URL loads from an external device and displays
the dashboard.

## 6. Evidence to Capture

Capture screenshots or a short recording of:

- EC2 dashboard service showing `active (running)`.
- EC2 security-group inbound rule for port `5000` (hide unrelated account
  details).
- Mininet `pingall` output.
- Collector startup message and successful server updates.
- Dashboard showing the complete topology.
- Dashboard while the iperf3 traffic test is running.
- The public URL loaded from a device outside the VM network.

Never include the API key, private SSH key contents, or passwords in evidence.

## 7. Results and Limitations

Observed verification results:

- The EC2 dashboard service ran successfully on port `5000`.
- The tunnel returned `200 OK` for the dashboard and state API.
- The API returned seven nodes and six links with a recent update age.
- Traffic generation with iperf3 produced live dashboard updates.
- Direct public access still requires successful external verification.

Known limitations to mention:

- State and history are held in server memory and reset when the service
  restarts.
- The current public endpoint uses HTTP. Use HTTPS and a domain for a
  long-running public deployment.
- The current Mininet topology uses `OVSController`; Ryu is not part of this
  implementation.

## 8. Shutdown After the Presentation

1. Press `Ctrl+C` in the collector terminal.
2. At the Mininet prompt, type:
   ```text
   exit
   ```
3. Press `Ctrl+C` in the SSH tunnel terminal.
4. Keep the EC2 service running if the public URL should remain available.
   To stop the service from an EC2 SSH terminal:
   ```bash
   sudo systemctl stop dashboard
   ```
   Start it again with:
   ```bash
   sudo systemctl start dashboard
   ```
5. Restrict or remove the public port `5000` security-group rule after the
   public demonstration if the service no longer needs to be exposed.
