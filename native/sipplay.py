#!/usr/bin/env python3
"""Minimal SIP "exhibit" server for bench testing, no Docker and no Asterisk.

Why this exists: on a Mac, Docker Desktop NATs the RTP audio, so the HT801 never
hears the file. This runs natively (stdlib only, Python 3.12) so signalling and
audio use the Mac's real LAN address. Same behaviour as the Asterisk dialplan:

  call to 100 -> dial tone, dial clicks, pickup (narration + modem + outro), hang up
  call to 101 -> dial tone, 102 -> dial clicks, 103 -> modem, 104 -> story

It answers REGISTER (no password: bench/LAN use only) and INVITE, streams
G.711 u-law RTP, then sends BYE. Ringing the phone from the server is NOT
implemented here (the Asterisk kit's ring.sh does that).

Usage:  python3 native/sipplay.py [--host-ip 192.168.1.50] [--audio audio]
Verified 2026-11-20: HT801V2 lifted handset -> full 40 s pickup sequence heard.
"""
import argparse, asyncio, audioop, os, random, re, socket, sys, time, wave

SEQUENCES = {
    "100": ["dial-tone", "dial-clicks", "pickup"],
    "101": ["dial-tone"],
    "102": ["dial-clicks"],
    "103": ["modem-bell103"],
    "104": ["story"],
}
FRAME = 160  # 20 ms at 8 kHz


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def load_ulaw(path):
    with wave.open(path, "rb") as w:
        assert w.getframerate() == 8000 and w.getnchannels() == 1 and w.getsampwidth() == 2, path
        return audioop.lin2ulaw(w.readframes(w.getnframes()), 2)


def parse(data):
    text = data.decode("utf-8", "replace")
    head, _, body = text.partition("\r\n\r\n")
    lines = head.split("\r\n")
    start = lines[0]
    hdrs = {}
    vias = []
    for ln in lines[1:]:
        if ":" not in ln:
            continue
        k, v = ln.split(":", 1)
        k = k.strip().lower()
        v = v.strip()
        if k in ("via", "v"):
            vias.append(v)
        else:
            hdrs.setdefault(k, v)
    return start, hdrs, vias, body


def uri_user(s):
    m = re.search(r"sips?:(?:([^@;>]+)@)?", s)
    return m.group(1) if m and m.group(1) else ""


def contact_addr(c):
    m = re.search(r"sips?:(?:[^@>]+@)?([^:;>]+)(?::(\d+))?", c)
    return (m.group(1), int(m.group(2) or 5060)) if m else None


class Call:
    pass


class Server(asyncio.DatagramProtocol):
    def __init__(self, host_ip, audio_dir):
        self.host_ip = host_ip
        self.audio = {}
        for n in {n for seq in SEQUENCES.values() for n in seq}:
            self.audio[n] = load_ulaw(os.path.join(audio_dir, n + ".wav"))
        self.calls = {}
        self.registered = None  # (ip, port) of the phone
        self.reg_contact = None

    def connection_made(self, transport):
        self.t = transport

    def send(self, msg, addr):
        self.t.sendto(msg.encode(), addr)

    def response(self, code, reason, hdrs, vias, addr, to_tag=None, extra="", body=""):
        v = []
        for i, via in enumerate(vias):
            if i == 0:
                via = re.sub(r";rport(=\d*)?", "", via)
                via += f";received={addr[0]};rport={addr[1]}"
            v.append("Via: " + via)
        to = hdrs.get("to", hdrs.get("t", ""))
        if to_tag and "tag=" not in to:
            to += f";tag={to_tag}"
        out = [f"SIP/2.0 {code} {reason}", *v,
               "From: " + hdrs.get("from", hdrs.get("f", "")), "To: " + to,
               "Call-ID: " + hdrs.get("call-id", hdrs.get("i", "")), "CSeq: " + hdrs.get("cseq", ""),
               "Server: pots-exhibit-bench", "Content-Length: %d" % len(body.encode())]
        if extra:
            out.append(extra.rstrip("\r\n"))
        if body:
            out.append("Content-Type: application/sdp")
        return "\r\n".join(out) + "\r\n\r\n" + body

    def datagram_received(self, data, addr):
        try:
            self.handle(data, addr)
        except Exception as e:  # keep the server alive
            log("error handling packet:", repr(e))

    def handle(self, data, addr):
        if data.strip() in (b"", b"\r\n\r\n"):
            return
        start, hdrs, vias, body = parse(data)
        if start.startswith("SIP/2.0"):
            return  # responses (to our BYE / INVITE) need no action for bench use
        method = start.split()[0]
        callid = hdrs.get("call-id", hdrs.get("i", ""))
        if method == "REGISTER":
            exp = re.search(r"expires=(\d+)", hdrs.get("contact", "")) or None
            expires = exp.group(1) if exp else hdrs.get("expires", "3600")
            self.registered = addr
            self.reg_contact = hdrs.get("contact", "")
            if self.reg_contact:
                ca = contact_addr(self.reg_contact)
                if ca:
                    self.registered = ca
            log("REGISTER from", addr, "expires", expires)
            self.send(self.response(200, "OK", hdrs, vias, addr, to_tag="reg",
                      extra=f"Contact: {hdrs.get('contact','')};expires={expires}\r\nExpires: {expires}\r\n"), addr)
        elif method == "OPTIONS":
            self.send(self.response(200, "OK", hdrs, vias, addr, to_tag="opt",
                      extra="Allow: INVITE, ACK, CANCEL, BYE, OPTIONS\r\n"), addr)
        elif method == "INVITE":
            if callid in self.calls:
                self.send(self.calls[callid].last_200, addr)
                return
            asyncio.ensure_future(self.incoming(hdrs, vias, body, addr, start))
        elif method == "ACK":
            pass
        elif method == "BYE":
            c = self.calls.get(callid)
            self.send(self.response(200, "OK", hdrs, vias, addr), addr)
            if c:
                log("BYE from phone (handset replaced) after %.1fs" % (time.time() - c.t0))
                c.cancel = True
        elif method == "CANCEL":
            self.send(self.response(200, "OK", hdrs, vias, addr), addr)
            c = self.calls.get(callid)
            if c:
                c.cancel = True
        else:
            self.send(self.response(405, "Method Not Allowed", hdrs, vias, addr), addr)

    async def incoming(self, hdrs, vias, sdp, addr, start):
        callid = hdrs.get("call-id", hdrs.get("i", ""))
        ext = uri_user(start.split()[1])
        seq = SEQUENCES.get(ext)
        log(f"INVITE for '{ext}' from {addr}")
        if not seq:
            self.send(self.response(404, "Not Found", hdrs, vias, addr, to_tag="x"), addr)
            return
        m = re.search(r"c=IN IP4 (\S+)", sdp)
        p = re.search(r"m=audio (\d+) RTP/AVP ([\d ]+)", sdp)
        if not m or not p or "0" not in p.group(2).split():
            log("phone does not offer PCMU:", p.group(0) if p else sdp[:80])
            self.send(self.response(488, "Not Acceptable Here", hdrs, vias, addr, to_tag="x"), addr)
            return
        remote = (m.group(1), int(p.group(1)))
        # RTP socket
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        for port in range(10000, 10100, 2):
            try:
                sock.bind(("0.0.0.0", port)); break
            except OSError:
                continue
        sock.setblocking(False)
        lport = sock.getsockname()[1]
        c = Call(); c.cancel = False; c.t0 = time.time(); c.callid = callid
        self.calls[callid] = c
        tag = "%08x" % random.getrandbits(32)
        osdp = ("v=0\r\no=exhibit 1 1 IN IP4 %s\r\ns=exhibit\r\nc=IN IP4 %s\r\nt=0 0\r\n"
                "m=audio %d RTP/AVP 0\r\na=rtpmap:0 PCMU/8000\r\na=ptime:20\r\na=sendrecv\r\n"
                % (self.host_ip, self.host_ip, lport))
        c.last_200 = self.response(200, "OK", hdrs, vias, addr, to_tag=tag,
                        extra=f"Contact: <sip:exhibit@{self.host_ip}:5060>\r\nAllow: INVITE, ACK, CANCEL, BYE, OPTIONS\r\n", body=osdp)
        self.send(c.last_200, addr)
        log(f"answered; sending audio to {remote} from port {lport}")
        c.remote = remote; c.rx = 0
        loop = asyncio.get_running_loop()

        def on_rx():
            try:
                d, a = sock.recvfrom(2048)
            except BlockingIOError:
                return
            c.rx += 1
            if c.rx == 1:
                log("first RTP packet FROM phone:", a)
            c.remote = a  # symmetric RTP
        loop.add_reader(sock.fileno(), on_rx)
        await asyncio.sleep(0.5)
        # stream
        ssrc = random.getrandbits(32); seqn = random.getrandbits(16); ts = random.getrandbits(32)
        first = True; sent = 0
        t_next = time.perf_counter()
        for name in seq:
            data = self.audio[name]
            log("playing", name, "(%.1fs)" % (len(data) / 8000))
            for i in range(0, len(data), FRAME):
                if c.cancel:
                    break
                chunk = data[i:i + FRAME]
                if len(chunk) < FRAME:
                    chunk += b"\xff" * (FRAME - len(chunk))
                hdr = bytes([0x80, 0x80 if first else 0x00]) + seqn.to_bytes(2, "big") + ts.to_bytes(4, "big") + ssrc.to_bytes(4, "big")
                first = False
                try:
                    sock.sendto(hdr + chunk, c.remote)
                except OSError as e:
                    log("rtp send error", e)
                seqn = (seqn + 1) & 0xFFFF; ts = (ts + FRAME) & 0xFFFFFFFF; sent += 1
                t_next += 0.02
                d = t_next - time.perf_counter()
                if d > 0:
                    await asyncio.sleep(d)
            if c.cancel:
                break
        log(f"done: sent {sent} RTP packets, received {c.rx} from phone")
        loop.remove_reader(sock.fileno())
        sock.close()
        if not c.cancel:
            self.bye(hdrs, addr, tag)
            await asyncio.sleep(1)
        self.calls.pop(callid, None)

    def bye(self, hdrs, addr, tag):
        ca = contact_addr(hdrs.get("contact", "")) or addr
        msg = (f"BYE sip:{uri_user(hdrs.get('from',''))}@{ca[0]}:{ca[1]} SIP/2.0\r\n"
               f"Via: SIP/2.0/UDP {self.host_ip}:5060;branch=z9hG4bK{random.getrandbits(32):x}\r\n"
               f"From: {hdrs.get('to','')};tag={tag}\r\nTo: {hdrs.get('from','')}\r\n"
               f"Call-ID: {hdrs.get('call-id','')}\r\nCSeq: 1 BYE\r\nMax-Forwards: 70\r\nContent-Length: 0\r\n\r\n")
        self.send(msg, ca)
        log("sent BYE")


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host-ip", default=os.environ.get("HOST_IP", "192.168.1.50"))
    ap.add_argument("--audio", default=os.path.join(os.path.dirname(__file__), "..", "audio"))
    a = ap.parse_args()
    loop = asyncio.get_running_loop()
    srv = Server(a.host_ip, a.audio)
    await loop.create_datagram_endpoint(lambda: srv, local_addr=("0.0.0.0", 5060))
    log(f"exhibit server listening on {a.host_ip}:5060 (UDP). Ctrl-C to stop.")
    await asyncio.Event().wait()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
