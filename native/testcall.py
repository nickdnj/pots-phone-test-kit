#!/usr/bin/env python3
"""Offline check that the exhibit server on THIS PC is answering.

Places a short test call (extension 101, 3 s of dial tone) to the server over
127.0.0.1 and counts the audio packets that come back. No phone or HT801 needed.
Run while the exhibit is running:  python testcall.py
"""
import socket, sys, time

HOST = "127.0.0.1"
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind((HOST, 0)); s.settimeout(3)
r = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); r.bind((HOST, 0)); r.settimeout(3)
sp, rp = s.getsockname()[1], r.getsockname()[1]
sdp = ("v=0\r\no=t 1 1 IN IP4 %s\r\ns=t\r\nc=IN IP4 %s\r\nt=0 0\r\n"
       "m=audio %d RTP/AVP 0\r\na=rtpmap:0 PCMU/8000\r\n" % (HOST, HOST, rp))
msg = ("INVITE sip:101@%s SIP/2.0\r\nVia: SIP/2.0/UDP %s:%d;branch=z9hG4bKtest%d;rport\r\n"
       "From: <sip:test@%s>;tag=t1\r\nTo: <sip:101@%s>\r\nCall-ID: testcall-%d\r\nCSeq: 1 INVITE\r\n"
       "Contact: <sip:test@%s:%d>\r\nContent-Type: application/sdp\r\nContent-Length: %d\r\n\r\n"
       % (HOST, HOST, sp, int(time.time()), HOST, HOST, int(time.time()), HOST, sp, len(sdp))) + sdp
s.sendto(msg.encode(), (HOST, 5060))
try:
    reply = s.recvfrom(4096)[0].decode("utf-8", "replace").split("\r\n")[0]
except socket.timeout:
    print("FAIL: no answer on port 5060. Is the exhibit running? (C:\\exhibit\\show-log.bat)")
    sys.exit(1)
print("server answered:", reply)
n, t = 0, time.time()
try:
    while time.time() - t < 5:
        r.recvfrom(2048); n += 1
except socket.timeout:
    pass
print("audio packets received:", n, "(about 150 expected)")
if n >= 100:
    print("PASS: the exhibit server is working on this PC.")
    sys.exit(0)
print("FAIL: answered but sent little or no audio.")
sys.exit(1)
