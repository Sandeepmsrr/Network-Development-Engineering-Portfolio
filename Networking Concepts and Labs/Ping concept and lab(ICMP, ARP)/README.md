# GNS3 Ping Lab — ARP, ICMP, and IPv4 Routing

I built a GNS3 lab to trace how two hosts communicate on the same subnet. I verified the ARP and ICMP exchange in Wireshark and used a second topology to explain how the packet flow changes when the destination is on a different subnet.

![GNS3 topology showing same-subnet and routed ping scenarios](./Topology.png)

## Case 1 — How two PCs on the same subnet ping each other

### Topology and IP configuration

I connected two GNS3 VPCS hosts to Switch1. PC1 connects to switch port `E0`, and PC2 connects to `E1`. I captured traffic on the link between PC1 and Switch1.

| Device | VPCS command | Subnet mask | MAC address |
| --- | --- | --- | --- |
| PC1 | `ip 192.168.1.1` | `255.255.255.0` | `00:50:79:66:68:00` |
| PC2 | `ip 192.168.1.2` | `255.255.255.0` | `00:50:79:66:68:01` |

I ran `ping 192.168.1.2` from PC1 and received four replies. With the `/24` mask, PC1 determined that PC2 was on the same subnet, `192.168.1.0/24`. PC1 used ARP to resolve PC2’s MAC address, then sent the ICMP Echo Request through Switch1 without using a default gateway.

[PC1 configuration and ping results](./PC1.png) · [PC2 configuration](./PC2.png)

### Wireshark walkthrough

Wireshark identifies frames 1–6 as gratuitous ARP requests that appeared during IP configuration. Frame 7 begins the address resolution for the ping.

![Wireshark capture showing ARP followed by four ICMP Echo Request and Reply pairs](./Wireshark.png)

| Frame | What I observed |
| --- | --- |
| [7 — ARP Request](./Frame7.png) | PC1 asks, “Who has `192.168.1.2`? Tell `192.168.1.1`.” The Ethernet destination is the broadcast MAC `ff:ff:ff:ff:ff:ff`. The ARP message carries PC1’s sender IP and MAC, and its target IP is PC2’s address. This VPCS capture also shows the ARP target MAC field set to all `ff`s. |
| [8 — ARP Reply](./Frame8.png) | PC2 sends a unicast reply to PC1, announcing that `192.168.1.2` maps to `00:50:79:66:68:01`. PC1 can now address an Ethernet frame to PC2. |
| [9 — ICMP Echo Request](./Frame9.png) | PC1 sends the ping. The IPv4 header shows `192.168.1.1` → `192.168.1.2`, and the Ethernet header shows `00:50:79:66:68:00` → `00:50:79:66:68:01`. |
| [10 — ICMP Echo Reply](./Frame10.png) | PC2 replies to PC1. The IP and MAC address pairs reverse direction, and Wireshark links the reply to the request in frame 9. |

Frames 11–16 show three more Echo Request and Echo Reply pairs. There is no additional ARP exchange between those pings, which is consistent with PC1 reusing the mapping it learned in frame 8.

### What the hosts and switch learn

- **The hosts use ARP caches to map IP addresses to MAC addresses.** PC1 learns PC2’s mapping from frame 8. PC2 can learn PC1’s mapping from the sender fields in frame 7, which explains why it can reply without a separate ARP request.
- **The switch uses a MAC address table to map MAC addresses to ports.** In this topology, Switch1 learns PC1’s source MAC on `E0` and floods the ARP broadcast out the other ports in the same VLAN, including `E1`. When PC2’s reply arrives on `E1`, the switch learns PC2’s source MAC and can forward the reply to PC1 on `E0`.

## Case 2 — How two PCs on different subnets ping each other

The right side of the topology illustrates the expected packet flow when R1 routes traffic between two subnets.

| Device | IPv4 address | Subnet | Default gateway |
| --- | --- | --- | --- |
| PC3 | `192.168.1.1/24` | `192.168.1.0/24` | `192.168.1.100` (R1 `G1/0`) |
| PC4 | `192.168.20.1/24` | `192.168.20.0/24` | The IP address of R1 `G2/0` on PC4’s subnet |

### 1. PC3 resolves its default gateway’s MAC address

When PC3 runs `ping 192.168.20.1`, it determines that PC4 is on a different subnet. PC3 selects `192.168.1.100` as its next hop. If PC3 has no cached MAC address for that gateway, it broadcasts an ARP request on its local link.

| Field | Value |
| --- | --- |
| Ethernet source MAC | PC3’s MAC address, labeled `AA` in the topology |
| Ethernet destination MAC | `ff:ff:ff:ff:ff:ff` (broadcast) |
| ARP sender MAC | PC3’s MAC address |
| ARP sender IP | `192.168.1.1` |
| ARP target IP | `192.168.1.100` |
| ARP target MAC | Unknown to PC3 when it sends the request |

The Ethernet destination delivers the request to the local broadcast domain. The ARP target IP identifies who should answer. R1 replies with its `G1/0` MAC address because `192.168.1.100` belongs to that interface. This is standard ARP. Proxy ARP occurs when a router answers an ARP request on behalf of another IP address.

### 2. R1 forwards the ICMP Echo Request

PC3 sends the Echo Request in an Ethernet frame addressed to R1’s `G1/0` MAC. The IPv4 destination remains PC4’s address, `192.168.20.1`.

R1 looks up the destination in its routing table and selects `G2/0`. If needed, R1 uses ARP on that link to learn PC4’s MAC address. R1 decrements the IPv4 TTL and forwards the packet in a new Ethernet frame.

| Link | Ethernet source → destination | IPv4 source → destination |
| --- | --- | --- |
| PC3 → R1 | PC3 MAC → R1 `G1/0` MAC | `192.168.1.1` → `192.168.20.1` |
| R1 → PC4 | R1 `G2/0` MAC → PC4 MAC | `192.168.1.1` → `192.168.20.1` |

### 3. PC4 sends the ICMP Echo Reply

PC4 determines that `192.168.1.1` is on a different subnet and sends its Echo Reply to its own default gateway on R1 `G2/0`. R1 routes the reply out `G1/0` toward PC3.

## Comparing the two cases

| Scenario | Which IP does the sender ARP for? | First Ethernet destination | IPv4 destination |
| --- | --- | --- | --- |
| Same subnet | The destination host’s IP | The destination host’s MAC | The destination host’s IP |
| Different subnets | The default gateway’s IP | The gateway interface’s MAC | The destination host’s IP |

The IPv4 destination identifies the host the packet needs to reach. The Ethernet destination identifies where to deliver the frame on the current link.