# Ubuntu and EC2 Verification Guide

This guide verifies the deployed dashboard, Mininet topology, collector, and
traffic visualization. It assumes:

- The EC2 public IPv4 address is `16.178.234.216`.
- EC2 runs the `dashboard` systemd service on port `5000`.
- The VM project directory is `~/netviz-vm`.
- The EC2 SSH key is `~/netviz-vm/cloud-key.pem` on the VM.
- The collector reaches EC2 through an SSH tunnel. This avoids relying on
  direct VM-to-EC2 access to port `5000`.

If the EC2 public IPv4 address changes, replace `16.178.234.216` in the
commands below.

## Before Starting

For a globally accessible demo URL, the EC2 security group must allow inbound
TCP port `5000` from the intended viewers. For a temporary public demo, that
means source `0.0.0.0/0`; restrict or remove this rule after the demo. The
dashboard uses HTTP, not HTTPS.

The collector and server must use the same `API_KEY`. Do not put the key in
this guide, source control, or a command that will be saved in shell history.

## Set Up the API Key (Before Starting the Collector)

The API key is a private shared value. The EC2 dashboard checks it on
`POST /api/update`; the collector sends it in the `x-api-key` HTTP header.
Generate one key and configure the same value on EC2 and in the collector.
Do not use `changeme`.

### 1. Generate a key on the Ubuntu VM

In an Ubuntu VM terminal, run:

```bash
openssl rand -hex 32
```

Copy the 64-character value it prints and keep it private. Running this command
generates a key; it does not configure the server or collector. Do not paste
the key into this guide or commit it to Git.

### 2. Configure that key on EC2

From the Ubuntu VM terminal, connect to EC2:

```bash
ssh -i ~/netviz-vm/cloud-key.pem ubuntu@16.178.234.216
```

At the `ubuntu@ip-...` EC2 prompt, edit the existing service override:

```bash
sudo systemctl edit dashboard
```

Ensure the override contains one `API_KEY` entry under `[Service]`, replacing
the placeholder with the generated key:

```ini
[Service]
Environment="API_KEY=PASTE_THE_GENERATED_KEY_HERE"
```

If an `API_KEY` entry already exists, replace its value rather than adding a
second one. Save and exit the editor, then apply the change:

```bash
sudo systemctl daemon-reload
sudo systemctl restart dashboard
sudo systemctl status dashboard --no-pager
```

The service should show `active (running)`. Do not share output that contains
the API key.

### 3. Use the same key with the collector

When you start the collector in Terminal 3 below, paste this same key at its
hidden prompt. The command passes it to the collector as an environment
variable, and the collector sends it in the `x-api-key` header. Do not put the
key in the URL or in `collector.py`. If you change the key, update the EC2
service and restart the collector with that same new key.

## Terminal 1: Start the Mininet Topology

Open an Ubuntu VM terminal:

```bash
cd ~/netviz-vm
```

If an old Mininet topology is still running, exit its Mininet CLI first. Then
clean up any stale Mininet state and start the topology:

```bash
sudo mn -c
sudo python3 topo.py
```

Wait for the `mininet>` prompt and leave this terminal open. The topology
should write `/tmp/topology.json` and report successful connectivity tests.
Do not run `ryu-manager`; this topology uses Mininet's `OVSController`.

## Terminal 2: Start the SSH Tunnel

Open a second Ubuntu VM terminal. The prompt should be
`vboxuser@ubuntu-server`, not `ubuntu@ip-...`.

```bash
ssh -i ~/netviz-vm/cloud-key.pem -N \
  -o ExitOnForwardFailure=yes \
  -o ServerAliveInterval=30 \
  -L 18000:127.0.0.1:5000 \
  ubuntu@16.178.234.216
```

Leave this terminal open. No output after connecting is normal. The tunnel
forwards VM port `18000` to the dashboard's EC2-local port `5000`.

## Terminal 3: Verify the Tunnel and Start the Collector

Open a third Ubuntu VM terminal:

```bash
curl -i http://127.0.0.1:18000/
curl -i http://127.0.0.1:18000/api/state
```

Both requests should return `HTTP/1.1 200 OK`. Before the collector starts,
`/api/state` may contain empty node and link arrays.

Start the collector, entering the same API key configured for the EC2 service
as described in **Set Up the API Key**:

```bash
cd ~/netviz-vm
read -rsp "Paste the EC2 API key: " API_KEY; echo
SERVER_URL="http://127.0.0.1:18000" API_KEY="$API_KEY" python3 collector.py
```

Expected output:

```text
Collector sending to http://127.0.0.1:18000
```

Leave the collector running. Do not add `sudo -E`; it may discard the
environment variables.

## Troubleshooting the Tunnel and API Key

### `curl: (7) Failed to connect to 127.0.0.1 port 18000`

The VM's local SSH tunnel is not running. Start the command in **Terminal 2**
and leave that terminal open, then retry from Terminal 3:

```bash
curl -i http://127.0.0.1:18000/api/state
```

The tunnel command must run at the `vboxuser@ubuntu-server` VM prompt, not
inside an EC2 SSH session. If the tunnel terminal was closed, start the tunnel
again. A successful SSH tunnel is usually quiet and stays connected.

### Collector receives `401 Unauthorized`

The server and collector API keys do not match, or the EC2 service was not
restarted after its key changed. Update the `API_KEY` in the EC2 service
override, run `sudo systemctl daemon-reload` and
`sudo systemctl restart dashboard` on EC2, then restart the collector with
that same key.

### SSH reports `Permission denied (publickey)`

Run the SSH command from the Ubuntu VM, where the private key is stored:

```bash
ls -l ~/netviz-vm/cloud-key.pem
```

Do not run `ssh -i ~/netviz-vm/cloud-key.pem ...` from the EC2 shell; the key
is on the VM, not EC2. Never copy or publish the private key.

## Terminal 4: Verify the EC2 Service (Optional)

Open another Ubuntu VM terminal and connect to EC2:

```bash
ssh -i ~/netviz-vm/cloud-key.pem ubuntu@16.178.234.216
```

On the EC2 prompt, check the service and its local API:

```bash
sudo systemctl status dashboard --no-pager
sudo ss -lntp | grep ':5000'
curl -i http://127.0.0.1:5000/api/state
```

The service should be `active (running)`, listen on port `5000`, and return
`200 OK`. Do not test EC2's public IP from EC2 itself; test it from the VM or
another external device.

To watch collector requests in the EC2 log:

```bash
sudo journalctl -u dashboard -f
```

Successful collector requests appear as `POST /api/update` with `200 OK`.
Press `Ctrl+C` to stop viewing the log; this does not stop the service.

## Generate and Verify Traffic

In Terminal 1, at the `mininet>` prompt, run:

```text
mininet> pingall
mininet> h1 iperf3 -c h3 -t 20
```

While iperf3 runs, the dashboard should show the topology and updated
throughput. The collector samples about every two seconds.

From Terminal 3, you can verify that the latest state contains nodes and links:

```bash
curl -s http://127.0.0.1:18000/api/state
```

Look for nodes such as `h1`, `r1`, and `s1`, links with `"up": true`, and a
recent `"age"` value. A `bps` value of zero while the network is idle is normal.

## Verify the Public URL

From the Ubuntu VM, test direct public access:

```bash
curl -i --connect-timeout 5 http://16.178.234.216:5000/
```

If the security group permits access from that source, this should return
`200 OK`. To verify global access, open the URL from a device outside the VM's
network, such as a phone using mobile data:

```text
http://16.178.234.216:5000/
```

If the tunnel works but direct public access times out, the collector can still
send data through the tunnel, but the dashboard is not globally reachable.
Check the EC2 security group attached to the instance and its inbound TCP
`5000` rule.

## Clean Shutdown

1. Press `Ctrl+C` in the collector terminal.
2. At the `mininet>` prompt, type `exit`.
3. Press `Ctrl+C` in the SSH tunnel terminal.
4. Leave the EC2 dashboard service running if the public demo URL should remain
   available. To stop it from an EC2 SSH terminal:

   ```bash
   sudo systemctl stop dashboard
   ```

   Restart it later with:

   ```bash
   sudo systemctl start dashboard
   ```
