# Inter-Subnet Communication Using ARP, ICMP and IPv4 Routing

## 1. Lab Objective

The objective of this lab is to understand how two end devices located in different IPv4 subnets communicate through a router, and to analyze the behavior of ARP, ICMP, Ethernet encapsulation, default gateways and Layer 3 packet forwarding using Wireshark.

## 2. Network Topology

![Network Topology](Topologo%20when%20pc%27s%20are%20in%20different%20network.png)

The network consists of two end devices, PC1 and PC2, connected to a router (R1) through two different Gigabit Ethernet interfaces.

### IP Addressing

| Device | Interface | IP Address | Default Gateway |
|---|---|---|---|
| PC1 | e0 | 192.168.3.1/24 | 192.168.3.100 |
| R1 | G1/0 | 192.168.3.100/24 | N/A |
| R1 | G2/0 | 192.168.4.100/24 | N/A |
| PC2 | e0 | 192.168.4.1/24 | 192.168.4.100 |

- Network 1: 192.168.3.0/24
- Network 2: 192.168.4.0/24
- Subnet Mask: 255.255.255.0

### MAC Addresses Observed

- PC1: 00:50:79:66:68:00
- Router G1/0: ca:01:65:54:00:1c

The packet capture was performed on the link between PC1 and the router's G1/0 interface.

## 3. Initial Connectivity Failure

Initially, PC1 and PC2 were configured with their respective IP addresses and subnet masks without default gateways.

When PC1 attempted to ping PC2, the operation failed with the error:

    No gateway found

PC1 uses its subnet mask to determine whether the destination IP address belongs to its local network or a remote network.

Since PC2 belongs to a different subnet, PC1 cannot deliver the packet directly to PC2. Without a default gateway or another suitable route, PC1 does not know where to forward the packet.

The same issue occurs when PC2 attempts to communicate with PC1.

## 4. PC Configuration

### PC1 Configuration

    ip 192.168.3.1 255.255.255.0 192.168.3.100
    save

![PC1 Configuration](PC1.png)

PC1 is configured with the IP address of the router's G1/0 interface as its default gateway.

### PC2 Configuration

    ip 192.168.4.1 255.255.255.0 192.168.4.100
    save

![PC2 Configuration](PC2.png)

PC2 is configured with the IP address of the router's G2/0 interface as its default gateway.

These default gateways allow both devices to communicate with destinations outside their respective local subnets.

## 5. Router Configuration

The router interfaces are configured with IP addresses belonging to their respective networks.

    configure terminal

    interface GigabitEthernet1/0
    ip address 192.168.3.100 255.255.255.0
    no shutdown
    exit

    interface GigabitEthernet2/0
    ip address 192.168.4.100 255.255.255.0
    no shutdown
    exit

    end
    write memory

![Router Configuration](Router%201.png)

Both networks are directly connected to the router. When the interfaces are operational, the router automatically installs the connected network routes in its routing table.

Therefore, no additional static routes or dynamic routing protocols are required for this topology.

## 6. Wireshark Packet Capture Overview

![Wireshark Packet Capture](Packet%20Capture.png)

After configuring the router interfaces and default gateways, PC1 successfully communicated with PC2.

The packet capture demonstrates the following sequence:

| Frame | Protocol | Description |
|---|---|---|
| 192 | ARP | Gateway MAC address resolution request |
| 193 | ARP | Gateway MAC address resolution reply |
| 194 | ICMP | Echo Request from PC1 to PC2 |
| 195 | ICMP | Echo Reply from PC2 to PC1 |
| 196-203 | ICMP | Subsequent Echo Requests and Replies |

## 7. Frame 192 - ARP Request

![ARP Request](Frame%20192.png)

When PC1 initiates a ping to 192.168.4.1, it identifies the destination as belonging to a remote network.

PC1 selects its default gateway, 192.168.3.100, as the next hop.

Before transmitting the ICMP packet over Ethernet, PC1 must determine the MAC address of its default gateway if the mapping is not already available in its ARP cache.

PC1 broadcasts an ARP request:

    Who has 192.168.3.100?
    Tell 192.168.3.1.

### Observed Packet Details

- Source MAC: 00:50:79:66:68:00
- Destination MAC: ff:ff:ff:ff:ff:ff
- Sender IP: 192.168.3.1
- Target IP: 192.168.3.100
- ARP Opcode: 1 (Request)

The destination MAC address is a broadcast address because PC1 does not yet know the MAC address of the gateway.

An important observation is that PC1 requests the MAC address of its default gateway, not the MAC address of PC2.

## 8. Frame 193 - ARP Reply

![ARP Reply](Frame%20193.png)

The router's G1/0 interface receives the ARP request and recognizes that the requested IP address belongs to itself.

The router responds with its own interface MAC address through a unicast ARP reply.

    192.168.3.100 is at ca:01:65:54:00:1c

### Observed Packet Details

- Source MAC: ca:01:65:54:00:1c
- Destination MAC: 00:50:79:66:68:00
- Sender IP: 192.168.3.100
- Target IP: 192.168.3.1
- ARP Opcode: 2 (Reply)

PC1 can now store the gateway IP-to-MAC mapping in its ARP cache.

This process is normal ARP resolution, not Proxy ARP, because the router responds to an ARP request for its own interface IP address.

## 9. Frame 194 - ICMP Echo Request

![ICMP Echo Request](Frame%20194.png)

After resolving the gateway's MAC address, PC1 transmits the ICMP Echo Request toward PC2 through the router.

### Layer 2 - Ethernet Header

- Source MAC: 00:50:79:66:68:00
- Destination MAC: ca:01:65:54:00:1c

### Layer 3 - IPv4 Header

- Source IP: 192.168.3.1
- Destination IP: 192.168.4.1
- TTL: 64
- Protocol: ICMP (1)

### ICMP Details

- Type: 8 (Echo Request)
- Code: 0
- Frame Length: 98 bytes

Although the final destination is PC2, the destination MAC address belongs to the router's G1/0 interface.

The destination IP address remains the IP address of PC2.

This demonstrates the difference between Layer 2 next-hop delivery and Layer 3 end-to-end addressing.

## 10. Router Packet Forwarding

When the router receives the Ethernet frame, it processes the IPv4 packet and examines its destination IP address.

The router performs a routing table lookup and identifies that the destination network, 192.168.4.0/24, is directly connected through its G2/0 interface.

The router then:

1. Removes the incoming Ethernet encapsulation.
2. Performs a routing table lookup.
3. Decrements the IPv4 TTL by one.
4. Updates the IPv4 header checksum.
5. Resolves PC2's MAC address using ARP if necessary.
6. Encapsulates the packet in a new Ethernet frame.
7. Forwards the packet through G2/0 toward PC2.

The source and destination IP addresses remain unchanged because no NAT is involved.

However, the Ethernet source and destination MAC addresses are replaced for delivery on the next network segment.

This describes the expected forwarding behavior on the PC2 side, which was not directly captured in this experiment.

## 11. Frame 195 - ICMP Echo Reply

![ICMP Echo Reply](Frame%20195.png)

After receiving the ICMP Echo Request, PC2 generates an ICMP Echo Reply.

Since PC1 belongs to a different subnet, PC2 sends the reply through its default gateway, 192.168.4.100.

The router forwards the reply through its G1/0 interface toward PC1.

### Layer 2 - Ethernet Header

- Source MAC: ca:01:65:54:00:1c
- Destination MAC: 00:50:79:66:68:00

### Layer 3 - IPv4 Header

- Source IP: 192.168.4.1
- Destination IP: 192.168.3.1
- TTL: 63
- Protocol: ICMP (1)

### ICMP Details

- Type: 0 (Echo Reply)
- Code: 0
- Frame Length: 98 bytes

The source MAC address belongs to the router, whereas the source IP address belongs to PC2.

The received TTL value of 63 is consistent with the reply traversing one router, assuming an initial TTL of 64.

The successful Echo Reply confirms that inter-subnet communication has been established.

## 12. ARP Cache Behavior

The packet capture shows an ARP Request and ARP Reply before the first ICMP Echo Request.

Subsequent ICMP packets are transmitted without another gateway ARP exchange in the displayed capture.

This demonstrates how ARP caching avoids repeated address resolution and reduces unnecessary broadcast traffic.

## 13. Connectivity Verification

Five ICMP Echo Requests were transmitted from PC1 to PC2, and all five received successful replies.

| Metric | Result |
|---|---|
| ICMP Requests | 5 |
| ICMP Replies | 5 |
| Observed Packet Loss | 0% |
| Minimum RTT | 30.278 ms |
| Maximum RTT | 45.798 ms |
| Average RTT | 33.683 ms |
| Received TTL | 63 |

The results confirm successful bidirectional communication between two different IPv4 subnets.

## 14. Key Technical Observations

- Devices use subnet masks to identify local and remote destinations.
- A default gateway enables communication with remote networks when no more specific route exists.
- ARP resolves IPv4 addresses to MAC addresses on the local network segment.
- ARP broadcasts are not forwarded across routed network boundaries.
- Routers perform Layer 3 forwarding using routing tables.
- Ethernet MAC addresses change across routed Ethernet segments.
- Source and destination IP addresses remain unchanged during normal routing without NAT.
- IPv4 TTL decreases when a packet traverses a router.
- ICMP Echo Requests and Replies verify network reachability.
- Directly connected networks do not require additional static routes.
- Normal ARP and Proxy ARP are different mechanisms.

## 15. Conclusion

This lab successfully demonstrates inter-subnet communication using IPv4 routing, ARP and ICMP.

The initial connectivity failure was caused by missing default gateway configurations. After configuring the end devices and router interfaces, successful communication was established between both networks.

Wireshark packet analysis provided practical visibility into gateway MAC address resolution, Ethernet encapsulation, IP addressing, ICMP communication and TTL behavior.

This experiment strengthened my understanding of packet flow across Layer 2 and Layer 3 network boundaries and fundamental network troubleshooting.

## 16. Tools and Technical Skills

- GNS3
- Wireshark
- Cisco IOS
- IPv4 Addressing and Subnetting
- ARP and ICMP
- Layer 2 and Layer 3 Networking
- Routing and Default Gateways
- Packet Capture and Analysis
- Network Troubleshooting
