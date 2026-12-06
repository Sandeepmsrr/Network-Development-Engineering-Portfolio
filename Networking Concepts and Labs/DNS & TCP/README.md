# TCP and DNS Packet Analysis

I used Windows Command Prompt and Wireshark to trace two network operations: an IPv4 DNS lookup for `www.amazon.in`, and a TCP connection carrying encrypted TLS traffic while browsing Bewakoof.

## 1. Verify the Windows Wi-Fi configuration

I unchecked IPv6 on the Wi-Fi adapter for this lab to focus on IPv4. I then ran:

```cmd
ipconfig /all
```

| Wi-Fi setting | Value |
| --- | --- |
| Preferred IPv4 address | `192.168.12.247` |
| Subnet mask | `255.255.255.0` (`/24`) |
| Default gateway | `192.168.12.1` |
| Configured DNS server | `192.168.12.1` |

The same local address served as both my default gateway and my configured DNS server.

<details>
<summary>Screenshots</summary>

![Wi-Fi adapter properties](./screenshots/No%20ipv6%20ip%20address.png)

![Windows Wi-Fi addressing and DNS settings](./screenshots/ip%20of%20Host%20and%20destination.png)

</details>

## 2. Trace the Amazon India DNS lookup

I used the `dns` display filter in the capture overview. To narrow the view to this hostname, use `dns.qry.name == "www.amazon.in"`. A **standard query** is an ordinary DNS lookup. In frame 2216, the query type is **A**, so the question is “What IPv4 address does `www.amazon.in` resolve to?” The query also has **Recursion Desired** set, which asks the configured DNS server to return the result.

| Frame | Direction | Source | Destination | DNS details |
| --- | --- | --- | --- | --- |
| 2216 | Query | `192.168.12.247:54521` | `192.168.12.1:53` | UDP, transaction ID `0xe200`, A query for `www.amazon.in` |
| 2217 | Response | `192.168.12.1:53` | `192.168.12.247:54521` | UDP, transaction ID `0xe200`, two CNAME records and one A record |

Windows selected `54521` as the temporary source port for this query. The reply went back to that same port. Wireshark links both frames and shows a DNS response time of **136.768 ms**.

On a cache miss, a recursive resolver can follow referrals from a root server to a top-level domain (TLD) server and then to an authoritative server. It can follow any CNAME aliases and return the resulting records to the client. A local DNS server can also forward the question to an upstream resolver. This capture shows the exchange between my PC and its configured DNS server. The upstream resolution path is outside the captured exchange.

**Where the Amazon IP appears:** Select **frame 2217** and expand **Domain Name System (response) → Answers**. The third answer is an **A record** for `cf.c95e7e602-frontier.amazon.in` with address **`99.84.204.30`**. The IPv4 header of frame 2217 shows the local DNS server and my PC because those devices are exchanging the DNS response. The Amazon address is inside the DNS answer.

<details>
<summary>Screenshots</summary>

![DNS packet list with frames 2216 and 2217](./screenshots/Packet%20Capture%20%282%29.png)

![Frame 2216 IPv4 and UDP headers](./screenshots/Frame%202216%28a%29.png)

![Frame 2216 DNS question](./screenshots/Frame%202216%28b%29.png)

![Frame 2217 IPv4 and UDP headers](./screenshots/Frame%202217%28a%29.png)

![Frame 2217 DNS answer with 99.84.204.30](./screenshots/Frame%202217%28b%29.png)

</details>

### Verify the resolved address with ping

```cmd
ping www.amazon.in
```

The command resolved the hostname to the same IPv4 address, `99.84.204.30`, and received **3 of 3** ICMP echo replies with a **30 ms** average round-trip time. The ping ran in Windows Command Prompt. The Google screenshot shows the search results for the hostname. To look for the echo packets in Wireshark while running the command, use `icmp && ip.addr == 99.84.204.30` for this observed address.

<details>
<summary>Screenshots</summary>

![Amazon ping output](./screenshots/Ping%20Amazon.in.png)

![Command Prompt confirmation](./screenshots/Confirming%20ip%20address%20in%20cmd.png)

</details>

## 3. Trace the Bewakoof TCP three-way handshake

The Bewakoof ping output showed an Akamai hostname, `e1557.a.akamaiedge.net`, at `23.214.125.224`. I used that address to find browser traffic to the same endpoint. Ping uses ICMP to test reachability. The browser connection in this capture used TCP port `443`.

I used `ip.addr == 23.214.125.224` to show traffic in both directions. The display filter `tcp.stream == 1186` isolates this TCP connection in this capture.

<details>
<summary>Screenshots</summary>

![Bewakoof page](./screenshots/Bewakoof%20UI.png)

![Bewakoof ping output](./screenshots/Ping%20bewakoof.com.png)

![Bewakoof packet list](./screenshots/Bewakoof%20packet%20cap.png)

![Wireshark IP display filter](./screenshots/Filtering%20data%20with%20ip%20addr.png)

![Wireshark packet overview](./screenshots/Screenshot%202026-12-05%20070406.png)

</details>

| Frame | Source | Destination | TCP flags | Wireshark relative numbers |
| --- | --- | --- | --- | --- |
| 343802 | `192.168.12.247:65284` | `23.214.125.224:443` | SYN | Seq 0 |
| 343803 | `23.214.125.224:443` | `192.168.12.247:65284` | SYN, ACK | Seq 0, Ack 1 |
| 343805 | `192.168.12.247:65284` | `23.214.125.224:443` | ACK | Seq 1, Ack 1 |

The client sent **SYN** to start the connection. The server replied with **SYN, ACK** to acknowledge the client's SYN and send its own. The client completed the handshake with **ACK** in frame **343805**. Each SYN consumes one sequence number, which explains the acknowledgments of `1` in Wireshark's relative numbering.

<details>
<summary>Screenshots</summary>

![Frame 343802 endpoint details](./screenshots/Frame%20343802%20.png)

![Frame 343802 SYN flags](./screenshots/Frame%20343802%20SYN.png)

![Frame 343803 endpoint details](./screenshots/Frame%20343803.png)

![Frame 343803 SYN and ACK flags](./screenshots/Frame%20343803%20SYN%2CACK.png)

![Frame 343805 endpoint details](./screenshots/Frame%20343805.png)

![Frame 343805 ACK flags](./screenshots/Frame%20343805%20ACK.png)

</details>

## 4. Identify encrypted application data

In **frame 344080**, my PC sent traffic from `192.168.12.247:65284` to `23.214.125.224:443` using the same TCP connection. Wireshark shows a **TLS 1.2 Application Data** record and identifies **HTTP/2** as the application protocol. The TCP handshake established the connection, and TLS protected the application payload. I could see the IP addresses and ports in the capture, while the application content appeared as encrypted bytes.

<details>
<summary>Screenshots</summary>

![TLS Application Data in the packet list](./screenshots/Application%20Data%28344080%29.png)

![Frame 344080 TCP and TLS details](./screenshots/Frame%20344080.png)

![Frame 344080 encrypted payload](./screenshots/Frame%20344080%20encrypted%20data.png)

</details>
