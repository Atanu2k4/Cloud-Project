#!/usr/bin/env python3
import json
from mininet.net import Mininet
from mininet.node import Node, OVSKernelSwitch, OVSController
from mininet.cli import CLI
from mininet.link import TCLink
from mininet.log import setLogLevel, info

TOPO_FILE = "/tmp/topology.json"


class LinuxRouter(Node):
    """A host with IP forwarding turned on = a router."""
    def config(self, **params):
        super().config(**params)
        self.cmd("sysctl net.ipv4.ip_forward=1")

    def terminate(self):
        self.cmd("sysctl net.ipv4.ip_forward=0")
        super().terminate()


def export_topology(net):
    nodes = []
    for h in net.hosts:
        nodes.append({"id": h.name,
                      "type": "router" if isinstance(h, LinuxRouter) else "host"})
    for s in net.switches:
        nodes.append({"id": s.name, "type": "switch"})

    links = []
    for l in net.links:
        a, b = l.intf1, l.intf2
        # Switch-side interfaces live in the VM's root namespace,
        # so the collector can read their counters from /sys.
        sw_intf = a if a.node in net.switches else b
        links.append({
            "id": f"{a.node.name}-{b.node.name}",
            "source": a.node.name,
            "target": b.node.name,
            "iface": sw_intf.name,
        })

    with open(TOPO_FILE, "w") as f:
        json.dump({"nodes": nodes, "links": links}, f, indent=2)
    info(f"*** Topology written to {TOPO_FILE}\n")


def run():
    net = Mininet(controller=OVSController, switch=OVSKernelSwitch,
                  link=TCLink, autoSetMacs=True)
    net.addController("c0")

    r1 = net.addHost("r1", cls=LinuxRouter, ip="10.0.1.1/24")
    s1 = net.addSwitch("s1")
    s2 = net.addSwitch("s2")

    # router <-> switches (one interface per subnet)
    net.addLink(s1, r1, intfName2="r1-eth1", params2={"ip": "10.0.1.1/24"})
    net.addLink(s2, r1, intfName2="r1-eth2", params2={"ip": "10.0.2.1/24"})

    h1 = net.addHost("h1", ip="10.0.1.100/24", defaultRoute="via 10.0.1.1")
    h2 = net.addHost("h2", ip="10.0.1.101/24", defaultRoute="via 10.0.1.1")
    h3 = net.addHost("h3", ip="10.0.2.100/24", defaultRoute="via 10.0.2.1")
    h4 = net.addHost("h4", ip="10.0.2.101/24", defaultRoute="via 10.0.2.1")

    net.addLink(h1, s1)
    net.addLink(h2, s1)
    net.addLink(h3, s2)
    net.addLink(h4, s2)

    net.start()
    export_topology(net)

    info("*** Testing connectivity\n")
    net.pingAll()

    info("*** Starting iperf3 servers on h3 and h4\n")
    h3.cmd("iperf3 -s -D")
    h4.cmd("iperf3 -s -D")

    info("\n*** Topology is up. Generate traffic from this CLI.\n")
    CLI(net)

    h3.cmd("pkill iperf3")
    h4.cmd("pkill iperf3")
    net.stop()


if __name__ == "__main__":
    setLogLevel("info")
    run()
