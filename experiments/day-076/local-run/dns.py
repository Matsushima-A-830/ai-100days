# Minimal DNS: host.docker.internal -> 172.17.0.1; everything else forwarded to the WSL resolver.
import socket, struct
NAME = b"host.docker.internal"; IP = socket.inet_aton("172.17.0.1"); UPSTREAM = ("10.255.255.254", 53)
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind(("0.0.0.0", 53))
print("dns ready", flush=True)
while True:
    data, addr = s.recvfrom(4096)
    try:
        tid, flags, qd = struct.unpack(">HHH", data[:6]); i = 12; labels = []
        while data[i]: labels.append(data[i+1:i+1+data[i]]); i += 1 + data[i]
        qtype, qclass = struct.unpack(">HH", data[i+1:i+5]); q = data[12:i+5]
        name = b".".join(labels).lower()
        if name == NAME:
            ans = (b"\xc0\x0c" + struct.pack(">HHIH", 1, 1, 60, 4) + IP) if qtype == 1 else b""
            hdr = struct.pack(">HHHHHH", tid, 0x8180, 1, 1 if ans else 0, 0, 0)
            s.sendto(hdr + q + ans, addr); print(name.decode(), qtype, "-> local", flush=True); continue
        u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); u.settimeout(5)
        u.sendto(data, UPSTREAM); resp, _ = u.recvfrom(4096); u.close()
        s.sendto(resp, addr); print(name.decode(), qtype, "-> fwd", flush=True)
    except Exception as e: print("err", e, flush=True)
