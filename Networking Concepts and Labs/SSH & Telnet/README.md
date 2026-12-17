# SSH vs. Telnet on Cisco routers

Why could Iowa-R1 open a Telnet session to WA-R2 while WA-R2 got “Connection refused” going back? I used GNS3 and Wireshark to trace both attempts on the same Ethernet link. The difference came down to which protocols the receiving router allowed on its virtual terminal (VTY) lines.

![GNS3 topology with Iowa-R1 directly connected to WA-R2](images/topology.webp)

| Client → destination | Test | Result | Wireshark evidence |
|---|---|---|---|
| Iowa-R1 → WA-R2 | ICMP ping | 4 of 5 replies | Frames 10–17 show four request/reply pairs |
| WA-R2 → Iowa-R1 | SSH, TCP 22 | Connected | Frames 1220–1222 show the handshake. Encrypted packets appear from frame 1251 |
| Iowa-R1 → WA-R2 | Telnet, TCP 23 | Connected | Frames 1988 and 1990 reveal individual characters |
| WA-R2 → Iowa-R1 | Telnet, TCP 23 | Refused | Frame 2159 sends SYN. Frame 2160 returns RST, ACK |

## 1. Configure the link and verify reachability

I assigned both GigabitEthernet1/0 interfaces addresses in the same /24 subnet and brought them up with `no shutdown`. I used `show ip interface brief` to verify that each interface and its line protocol were up.

| Router | IPv4 address | MAC address |
|---|---|---|
| Iowa-R1 | 192.168.1.1/24 | ca:01:66:44:00:1c |
| WA-R2 | 192.168.1.2/24 | ca:02:56:28:00:1c |

<details>
<summary>Interface configuration and verification</summary>

Iowa-R1

![R1 interface configuration and up/up status](images/r1.png)

WA-R2

![R2 interface configuration and up/up status](images/r2.png)

On R2, IOS rejected the IP address command in global configuration mode. I selected the interface first, assigned the address there and corrected the typo in the activation command.

</details>

I ran `ping 192.168.1.2` from Iowa-R1. Because the destination was on the local subnet, R1 needed R2’s MAC address to send the Ethernet frame directly.

1. **Frame 8** — R1 broadcast an ARP request asking who owned 192.168.1.2.
2. **Frame 9** — R2 replied directly with its MAC address, `ca:02:56:28:00:1c`.
3. **Frames 10–17** — R1 sent four ICMP Echo Requests and received four Echo Replies.

![ARP broadcast, unicast reply and four ICMP exchanges](images/arp-icmp.png)

The console showed `.!!!!` and 80% success. The first probe timed out, consistent with initial ARP resolution. The screenshot alone cannot establish the exact cause. On R2, `show arp` also showed R1’s address mapping after the exchange.

[View R1 ping results](images/ping.png) · [Compare R2’s ARP table before and after](images/arp-table.png)

## 2. Set the inbound access policy

I configured SSH on both routers. I kept Iowa-R1 restricted to SSH and changed WA-R2 from SSH-only to `transport input all` for the Telnet comparison. These excerpts summarize the VTY settings during the tests.

**Iowa-R1**

```text
line vty 0 4
 login local
 transport input ssh
```

**WA-R2**

```text
line vty 0 4
 login local
 transport input all
```

`login local` checks the receiving router’s local accounts. `transport input` selects the protocols those lines accept. R1 could initiate Telnet from its console even though its VTY lines accepted only incoming SSH. The separate `transport output` setting controls connections initiated from the line where it is configured.

## 3. Follow SSH from WA-R2 to Iowa-R1

```text
WA-R2#ssh -l sandy 192.168.1.1
Password:
Iowa-R1>
```

The lowercase `-l` specifies a username on Iowa-R1. The prompt changed to `Iowa-R1>`, confirming that I was working on the remote router.

![SSH login and transition to privileged EXEC on R1](images/ssh-login.png)

The first `enable` attempt returned `% No password set`. After I configured an enable secret on R1, I could enter privileged EXEC mode (`Iowa-R1#`). SSH login and privilege elevation were separate steps.

![TCP handshake, SSH version exchange, key exchange and encrypted packets](images/ssh-start.webp)

- **Frames 1220–1222** — WA-R2 used source port 50831 to reach TCP 22 on Iowa-R1. SYN, SYN-ACK and ACK completed the TCP handshake.
- **Frames 1223–1250** — The routers exchanged SSH identification strings and negotiated keys. Wireshark shows New Keys in frames 1247 and 1250.
- **Frame 1251 onward** — Wireshark labeled the SSH payload as encrypted. IP addresses and TCP ports were still visible.

### How the SSH session ended

I typed `exit` on R1 and returned to the WA-R2 prompt. The close shown below belongs to a **different SSH connection** using client port 55650. R1 sent FIN in frame 1839, R2 sent its own FIN in 1843, and R1 acknowledged it in 1844. Both FIN packets also carried PSH and ACK. FIN signals that a sender has finished sending data.

[View the exit command](images/exit.png) · [Inspect the TCP close](images/ssh-close.webp)

## 4. Inspect Telnet from Iowa-R1 to WA-R2

```text
Iowa-R1#telnet 192.168.1.2
Trying 192.168.1.2 ... Open
```

![Successful Telnet authentication ending at the WA-R2 prompt](images/telnet-login.png)

[Frames 1968–1970](images/telnet-start.webp) show a successful TCP handshake from R1 port 17219 to R2 port 23. Telnet then negotiated terminal options. After login, the prompt changed to `WA-R2>`.

Wireshark displayed the typed character **r** in frame 1988 and **e** in [frame 1990](images/letter-e.webp). These were readable directly in the Telnet data field. Even when the terminal hides a password as it is typed, ordinary Telnet can expose it on the network.

![Frame 1988 showing the literal character r inside Telnet data](images/letter-r.webp)

## 5. Reverse the Telnet direction

![WA-R2 reports connection refused by remote host](images/refused.png)

| Frame | Source | Destination | TCP flags |
|---|---|---|---|
| 2159 | WA-R2 port 34944 | Iowa-R1 port 23 | SYN |
| 2160 | Iowa-R1 port 23 | WA-R2 port 34944 | RST, ACK |

![Frame 2160 shows Iowa-R1 resetting the Telnet connection attempt](images/reset.png)

R1 responded immediately, so R2 could reach it. The reset stopped the TCP handshake before any username or password could be checked. That matched R1’s SSH-only configuration. The later FIN packets in frames 2168–2171 belong to the earlier successful Telnet connection on client port 17219.

## Recheck the capture in Wireshark

| What to inspect | Display filter |
|---|---|
| Address resolution and ping | `arp \|\| icmp` |
| SSH traffic, including TCP setup | `tcp.port == 22` |
| Accepted Telnet connection | `tcp.port == 23 && tcp.port == 17219` |
| Refused Telnet attempt | `tcp.port == 23 && tcp.port == 34944` |
| Resets sent by R1 | `ip.src == 192.168.1.1 && tcp.flags.reset == 1` |

Frame numbers and client ports refer to this lab. This folder contains screenshots only.

## What I learned

A successful ping tells me the peer answers ICMP. To troubleshoot remote access, I check the destination port and the reply to the first SYN. Here, the reset explained why I never saw a login prompt. Comparing the accepted sessions also showed why I would use SSH for router management.

**Recommended cleanup** — After the comparison, restrict WA-R2 to `transport input ssh` on all applicable VTY lines. Verify SSH access from a second session before closing the console.
