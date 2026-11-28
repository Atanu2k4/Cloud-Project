<!-- markdownlint-disable -->
<div align="center">

# ☁️ <b><i> Cloud-Based Network Topology... </i></b>

<img src="assets/Cloud.svg" alt="Cloud network illustration" width="280"/>

<br/>

# <b><i> ...Traffic Visualization System </i></b> 🚀

<p align="center">
  <em>Mininet Virtual Networking • Telemetry Pipeline • EC2 Live Dashboard</em>
</p>

</div>

---

> [!NOTE]
> **Academic Evaluation Notice:** This project was developed, deployed, and submitted in partial fulfilment of the requirements for the **Cloud Computing Laboratory (CSE12045)** course evaluation under the Department of Computer Science & Engineering, ADAMAS University, Kolkata.

---

## 🌟 Project Description

Students will create a network visualization application representing hosts,
switches, routers and their connections. They will use Ubuntu on VirtualBox and
Mininet to create a small virtual network topology and generate network traffic.
An Amazon EC2 instance can be used to host the dashboard. The website displays
the network structure, communication paths and basic traffic statistics,
demonstrating network virtualization, SDN concepts and cloud networking.

The current deployment runs the Mininet topology and collector in an Ubuntu
VirtualBox VM and hosts the FastAPI dashboard on an Ubuntu EC2 instance. The
collector sends data through an SSH tunnel; viewers open the dashboard directly
through the EC2 public address.

## ✨ Features

- Interactive graph of hosts, switches, routers, and links
- Source/destination selection and communication-path highlighting
- Link status, throughput, packet totals, and data volume
- Recent per-link throughput history
- API-key protection for collector updates
- Collector freshness status in the dashboard

## 🏗️ Architecture

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'lineColor': '#1A365D'}}}%%
flowchart TD
  %% Subgraph Container
  subgraph VM["Ubuntu VM in VirtualBox"]
    P["ping / iperf3 traffic"]
    T["topo.py / Mininet"]
    J["/tmp/topology.json"]
    S["OVS interface counters"]
    C["collector.py<br/>samples every 2 seconds"]
    F["SSH local forward<br/>VM:18000 to EC2:5000"]

    T -->|"writes"| J
    P --> S
    S --> C
    J --> C
    C -->|"HTTP POST to 127.0.0.1:18000"| F
  end

  %% External Cloud & Presentation Nodes
  F -->|"SSH over TCP 22"| API["EC2 FastAPI dashboard<br/>Uvicorn on port 5000"]
  API -->|"dashboard, /api/state, /api/history"| B["Public browser / teacher<br/>HTTP to EC2 public IP:5000"]

  %% Styling Definitions (Light backgrounds with pure black text)
  style VM fill:#F4F6F9,stroke:#4A6984,stroke-width:2px,color:#000000

  style P fill:#FFF9C4,stroke:#FBC02D,stroke-width:1.5px,color:#000000
  style T fill:#E1F5FE,stroke:#0288D1,stroke-width:1.5px,color:#000000
  style J fill:#ECEFF1,stroke:#78909C,stroke-width:1.5px,color:#000000
  style S fill:#E8F8F5,stroke:#26A69A,stroke-width:1.5px,color:#000000
  style C fill:#E8F5E9,stroke:#43A047,stroke-width:1.5px,color:#000000
  style F fill:#F3E5F5,stroke:#8E24AA,stroke-width:1.5px,color:#000000
  style API fill:#FFE0B2,stroke:#FB8C00,stroke-width:2px,color:#000000
  style B fill:#E0F7FA,stroke:#00ACC1,stroke-width:1.5px,color:#000000

  %% High-contrast bold arrows across light and dark themes
  linkStyle default stroke:#1A365D,stroke-width:2.5px
```

The collector tunnel and public dashboard access are separate paths:

- **Collector path:** VM `127.0.0.1:18000` is forwarded over SSH to EC2
  `127.0.0.1:5000`. The tunnel is needed while the collector is running.
- **Viewer path:** a browser opens `http://<EC2_PUBLIC_IP>:5000/` directly.
  The tunnel is not the public website URL.

## 🕸️ Mininet Topology

The topology has seven nodes and six links. The Linux router `r1` connects two
subnets; each subnet has one Open vSwitch switch and two hosts.

```mermaid
flowchart LR
  h1 --- s1
  h2 --- s1
  s1 --- r1
  r1 --- s2
  s2 --- h3
  s2 --- h4
```

| Nodes | Addressing | Role |
| --- | --- | --- |
| `h1`, `h2` | `10.0.1.100/24`, `10.0.1.101/24` | Hosts on `10.0.1.0/24` |
| `r1` | `10.0.1.1/24`, `10.0.2.1/24` | Linux router with IPv4 forwarding |
| `h3`, `h4` | `10.0.2.100/24`, `10.0.2.101/24` | Hosts on `10.0.2.0/24` |
| `s1`, `s2` | Open vSwitch | Connect hosts to the router |

`topo.py` uses Mininet's `OVSController`. Ryu is not integrated into this
implementation and is not required for the demonstrated topology. The topology
starts iperf3 servers on `h3` and `h4`.

## 📂 Project Files

| File | Purpose |
| --- | --- |
| `topo.py` | Creates the Mininet topology and writes `/tmp/topology.json`. |
| `collector.py` | Reads switch-side interface counters, calculates throughput, and sends updates. |
| `main.py` | FastAPI application for collector updates and dashboard APIs. |
| `index.html` | Browser dashboard using vis-network and Chart.js. |
| `assets/Cloud.svg` | Cloud illustration displayed near the project title. |
| `assets/screenshots/` | AWS console, dashboard, and Ubuntu VM deployment screenshots. |
| `Cloud_Project_13_Report_Complete.pdf` | Comprehensive final project documentation and verification report. |

## 🧰 Requirements

### 🖥️ Ubuntu VM

- Ubuntu Server running in Oracle VirtualBox
- Python 3
- Mininet and Open vSwitch
- iperf3
- OpenSSH client and the EC2 private key
- Python `requests` package for the collector

Install the VM packages:

```bash
sudo apt update
sudo apt install -y mininet openvswitch-switch iperf3 python3-requests openssh-client
```

### ☁️ Amazon EC2 Dashboard

- Ubuntu EC2 instance
- Python 3, FastAPI, and Uvicorn
- The project server files under `/home/ubuntu/app`
- A `dashboard` systemd service running Uvicorn on `0.0.0.0:5000`

The deployed service must have the `API_KEY` environment variable set. The API
fails to start if this variable is missing. Install FastAPI and Uvicorn in the
same Python environment used by the service.

## 🔒 EC2 Network and Security Setup

In the inbound rules of the security group attached to the EC2 instance, allow:

| Purpose | Protocol / port | Source |
| --- | --- | --- |
| SSH tunnel from the VM | TCP `22` | The VM's current public egress IP with `/32` |
| Public dashboard | TCP `5000` | Intended viewers; use `0.0.0.0/0` only for a temporary public demo |

Find the VM's current public egress IP from the VM:

```bash
curl -4 https://checkip.amazonaws.com
```

Use the returned address followed by `/32` for the SSH rule. Do not expose SSH
to `0.0.0.0/0`. Port `5000` serves the dashboard over HTTP; restrict or remove
the public rule after the demonstration. For a sustained deployment, use HTTPS
through a reverse proxy and a domain name.

### 📷 AWS Console Screenshots

The screenshots show the EC2 instance state, its public network details, and
the security-group update.

![AWS EC2 instance running with status checks](assets/screenshots/aws-ec2-running.png)

*Figure: EC2 instance running with all status checks passed.*

![AWS EC2 instance details](assets/screenshots/aws-ec2-instance-details.png)

*Figure: EC2 instance details and public address used for the demonstration.*

![AWS security-group update](assets/screenshots/aws-security-group.png)

*Figure: AWS console confirmation that the project's inbound security-group
rules were modified.*

## 🔑 Configure the API Key

The server and collector must use the same private key. The collector sends it
in the `x-api-key` header for `POST /api/update`. Never commit the key, put it
in the source code, or paste it into this README.

1. Generate a key in an Ubuntu VM terminal:

   ```bash
   openssl rand -hex 32
   ```

   Keep the generated value private. This command only creates the key; it does
   not configure either service.

2. Connect to EC2 from the VM and edit the existing service override:

   ```bash
   EC2_PUBLIC_IP="replace-with-current-EC2-public-IP"
   ssh -i ~/netviz-vm/cloud-key.pem "ubuntu@${EC2_PUBLIC_IP}"
   ```

   After the SSH connection opens, run this command **at the EC2 prompt**:

   ```bash
   sudo systemctl edit dashboard
   ```

   Add the following under `[Service]`, replacing the placeholder with the
   generated key:

   ```ini
   [Service]
   Environment="API_KEY=REPLACE_WITH_THE_GENERATED_KEY"
   ```

   If an `API_KEY` entry already exists, replace its value rather than adding a
   second entry. Save and exit, then reload and restart the service:

   ```bash
   sudo systemctl daemon-reload
   sudo systemctl restart dashboard
   sudo systemctl status dashboard --no-pager
   ```

   Confirm the service is `active (running)`. Do not share output that exposes
   the key.

   ![API-key generation and EC2 SSH session, with the key redacted](assets/screenshots/ubuntu/01-api-key-and-ec2-login.png)

   *Figure: Generate the API key and configure the EC2 dashboard service. The
   key value is redacted in this project copy.*

3. When starting the collector below, paste this same key at its hidden prompt.
   If the key changes, update the EC2 service and restart the collector with
   the new value.

## 🚀 Run the EC2 Demonstration

The commands below assume the VM project directory is `~/netviz-vm` and the
EC2 login user is `ubuntu`. Replace `<EC2_PUBLIC_IP>` with the instance's
current public IPv4 address.

### 🖥️ Terminal 1: Start Mininet

In the first Ubuntu VM terminal:

```bash
cd ~/netviz-vm
sudo mn -c
sudo python3 topo.py
```

Wait for the `mininet>` prompt and leave this terminal open. The topology
exports nodes, links, and interface names to `/tmp/topology.json`. Do not run
`ryu-manager`; this topology uses `OVSController`.

![Mininet topology startup and successful host connectivity test](assets/screenshots/ubuntu/02-mininet-topology.png)

*Figure: Start the Mininet topology and confirm connectivity between hosts.*

### 🔐 Terminal 2: Start the SSH Tunnel

In a second Ubuntu VM terminal, run:

```bash
EC2_PUBLIC_IP="replace-with-current-EC2-public-IP"
ssh -i ~/netviz-vm/cloud-key.pem -N \
  -o ExitOnForwardFailure=yes \
  -o ServerAliveInterval=30 \
  -L 18000:127.0.0.1:5000 \
  "ubuntu@${EC2_PUBLIC_IP}"
```

Leave the command running. It is normally quiet after it connects. This
forwards VM port `18000` to EC2's local port `5000`; it does not make the
dashboard public by itself.

![SSH port-forwarding command from the Ubuntu VM to EC2](assets/screenshots/ubuntu/03-ssh-tunnel.png)

*Figure: Keep the SSH port-forward command running in its own terminal.*

### 📡 Terminal 3: Verify the Tunnel and Start the Collector

From a third Ubuntu VM terminal, verify the dashboard through the tunnel:

```bash
curl -i http://127.0.0.1:18000/
curl -i http://127.0.0.1:18000/api/state
```

Both should return `200 OK`. Before the collector starts, the state may have
empty node and link arrays.

![HTTP response from the dashboard through the local SSH tunnel](assets/screenshots/ubuntu/04-dashboard-http-response.png)

*Figure: Check the dashboard page and API through the VM's forwarded port.*

Start the collector with the same API key configured on EC2:

```bash
cd ~/netviz-vm
read -rsp "Paste the EC2 API key: " API_KEY; echo
SERVER_URL="http://127.0.0.1:18000" API_KEY="$API_KEY" python3 collector.py
```

Expected startup message:

```text
Collector sending to http://127.0.0.1:18000
```

![Dashboard response and collector launch command in the Ubuntu terminal](assets/screenshots/ubuntu/05-collector-command.png)

*Figure: The collector command uses the local tunnel URL and reads the API key
without echoing it.*

![Dashboard script displayed in the Ubuntu terminal](assets/screenshots/ubuntu/06-dashboard-script-terminal.png)

*Figure: Dashboard page script returned during the tunnel check.*

![Collector startup message showing the local tunnel endpoint](assets/screenshots/ubuntu/07-collector-running.png)

*Figure: Confirm that the collector is sending data to the local forwarded
endpoint.*

Leave the collector running. Do not use `sudo -E`; the collector does not need
root, and `sudo` may discard the environment variables.

### 📈 Verify the Live Dashboard

The dashboard service runs on EC2, not in the Ubuntu VM. If your prompt still
shows `vboxuser@ubuntu-server`, connect to EC2 from the VM first:

```bash
EC2_PUBLIC_IP="replace-with-current-EC2-public-IP"
ssh -i ~/netviz-vm/cloud-key.pem "ubuntu@${EC2_PUBLIC_IP}"
```

Run the following checks only after the prompt changes to `ubuntu@...`:

```bash
sudo systemctl status dashboard --no-pager
sudo ss -lntp | grep ':5000'
curl -i http://127.0.0.1:5000/api/state
```

![SSH session showing the dashboard systemd service active on EC2](assets/screenshots/ubuntu/08-ec2-service-status.png)

*Figure: Confirm the dashboard service is active and listening on port `5000`.*

Port `5000` is on EC2. On the Ubuntu VM, do not run
`systemctl status dashboard` or check `127.0.0.1:5000`; use the SSH tunnel's
local port `18000` instead. From the VM, check that the collector is sending
current data:

```bash
curl -s http://127.0.0.1:18000/api/state
```

The response should include seven nodes, six links, and a recent `age` value.
A `bps` value of zero is normal when the network is idle.

![EC2 port 5000 listener and API state response](assets/screenshots/ubuntu/09-ec2-api-checks.png)

*Figure: Verify the EC2 listener and confirm the API returns the topology state.*

Open the public dashboard from a browser outside the VM network, such as a
phone using mobile data:

```text
http://<EC2_PUBLIC_IP>:5000/
```

Use the current EC2 public IPv4 address; it can change when the instance is
stopped and restarted. Testing the public address from EC2 itself may fail due
to public-IP loopback behavior, so verify public access from an external
device.

To follow service and request logs from an EC2 SSH session:

```bash
sudo journalctl -u dashboard -f
```

![Dashboard logs showing successful API requests and browser access](assets/screenshots/ubuntu/10-dashboard-request-logs.png)

*Figure: Review successful collector and browser requests in the dashboard logs.*

### 📱 Dashboard Screenshots

The screenshots show the dashboard running live inside the virtual environment as well as accessed remotely outside the VM network from a mobile browser over cellular data.

![Live dashboard inside the Ubuntu VirtualBox VM](assets/screenshots/dashboard-inside-vm.png)

*Figure: VirtualBox Ubuntu VM displaying the live dashboard through the local
SSH-forwarded address.*

![Live network dashboard in the browser](assets/screenshots/dashboard-browser-view.png)

*Figure: Browser view of the live topology, communication path, link statistics,
and traffic history through the VM's local forwarded address.*

![Live dashboard accessed outside VM from mobile browser](assets/screenshots/dashboard-outside-vm-from-mobile.png)

*Figure: Out-of-band verification confirming public web dashboard accessibility from a mobile device connected via cellular data (`http://16.178.234.216:5000/`).*

## 📊 Generate Test Traffic

At the `mininet>` prompt in Terminal 1:

```text
mininet> pingall
mininet> h1 iperf3 -c h3 -t 20
mininet> h2 iperf3 -c h4 -t 20
```

`pingall` checks connectivity between hosts. The iperf3 commands generate
traffic across the network; observe the link throughput and history chart in
the dashboard while the tests run.

## 🔌 API Endpoints

| Method and path | Description |
| --- | --- |
| `GET /` | Serves the dashboard. |
| `POST /api/update` | Accepts a topology and traffic snapshot; requires `x-api-key`. |
| `GET /api/state` | Returns current nodes, links, and the age of the latest update. |
| `GET /api/history` | Returns up to 150 recent throughput samples (about five minutes at a two-second interval). |

The collector posts a JSON payload containing `timestamp`, `nodes`, and
`links`. Each link reports its status, throughput in bits per second, packet
count, and byte count.

## 🛠️ Troubleshooting

| Symptom | Check |
| --- | --- |
| `curl` cannot connect to `127.0.0.1:18000` | Start the SSH tunnel in Terminal 2 and leave it running. Run `curl` from the VM, not an EC2 shell. |
| SSH says `Connection refused` | Verify EC2 is running, its security group permits SSH/TCP 22 from the VM egress IP, and the EC2 SSH service is active. |
| SSH says `Permission denied (publickey)` | Confirm the command is run from the VM and `~/netviz-vm/cloud-key.pem` is the correct private key. |
| Collector receives `401 Unauthorized` | The EC2 service and collector have different API keys, or the service was not restarted after its key changed. |
| Dashboard says it is waiting for data | Confirm Mininet created `/tmp/topology.json`, the collector is running, and the tunnel is connected. |
| Throughput stays at zero | Idle traffic can produce zero throughput; run `pingall` or an iperf3 test. |
| Public dashboard does not load | Confirm the EC2 service listens on `0.0.0.0:5000` and the attached security group allows inbound TCP `5000` from the viewer. |

For detailed implementation and verification evidence, refer to [Cloud_Project_13_Report_Complete.pdf](Cloud_Project_13_Report_Complete.pdf).

## 🧹 Shutdown

1. Press `Ctrl+C` in the collector terminal.
2. At the `mininet>` prompt, enter `exit`.
3. Press `Ctrl+C` in the SSH tunnel terminal.
4. Keep the EC2 dashboard running only if it is still needed. From EC2, stop
   it with `sudo systemctl stop dashboard`.
5. Restrict or remove the public TCP `5000` security-group rule when the public
   demonstration is over.

## 📄 License

This project is open-source and available under the terms of the [MIT License](LICENSE).

## 🙏 Acknowledgements

We sincerely thank our project guide, **Prof. Anusuya Bera (Department of
CSE)**, for valuable guidance and support. Our team members collectively
contributed to the design, implementation, testing, deployment, and
documentation of the system:

- Aninda Debta
- Atanu Saha
- Babin Bid
- Sahnik Biswas
- Shreyas Saha

<div align="center">

<br/>

<img src="https://capsule-render.vercel.app/api?type=waving&color=gradient&customColorList=5B90B8,236B8E,173B57&height=100&section=footer" width="100%" alt="Footer Wave Animation"/>

**Thank you for exploring our cloud networking project!** 👋✨

</div>
