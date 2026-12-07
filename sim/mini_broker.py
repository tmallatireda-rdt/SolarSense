#!/usr/bin/env python3
"""Tiny MQTT 3.1.1 broker for local development (TCP 1883 + WebSockets 9001).

DEV ONLY – the project uses Mosquitto (server/docker-compose.yml) for the real
system: TLS, passwords and per-topic ACLs. This broker exists so the whole
simulation can run on a laptop with no Docker and no internet.

Supports CONNECT, PUBLISH (QoS 0/1/2 in, delivered at QoS 0), SUBSCRIBE with
+ and # wildcards, retained messages, UNSUBSCRIBE, PING, DISCONNECT.

    python sim/mini_broker.py [--tcp 1883] [--ws 9001]
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import hashlib
import struct


def topic_matches(flt: str, topic: str) -> bool:
    f, t = flt.split("/"), topic.split("/")
    if t[0].startswith("$") and f[0] in ("+", "#"):
        return False
    for i, part in enumerate(f):
        if part == "#":
            return True
        if i >= len(t) or (part != "+" and part != t[i]):
            return False
    return len(f) == len(t)


def encode_len(n: int) -> bytes:
    out = bytearray()
    while True:
        b, n = n % 128, n // 128
        out.append(b | (0x80 if n else 0))
        if not n:
            return bytes(out)


def mqtt_str(b: bytes, i: int) -> tuple[str, int]:
    n = struct.unpack_from("!H", b, i)[0]
    return b[i + 2:i + 2 + n].decode("utf-8", "replace"), i + 2 + n


def publish_packet(topic: str, payload: bytes, retain: bool = False) -> bytes:
    t = topic.encode()
    body = struct.pack("!H", len(t)) + t + payload
    return bytes([0x30 | (1 if retain else 0)]) + encode_len(len(body)) + body


# ---------------------------------------------------------------- transports
class TcpStream:
    def __init__(self, reader, writer):
        self.r, self.w = reader, writer

    async def readexactly(self, n):
        return await self.r.readexactly(n)

    def write(self, data: bytes):
        self.w.write(data)

    def close(self):
        self.w.close()


class WsStream:
    """MQTT over WebSocket (RFC 6455, binary frames, subprotocol 'mqtt')."""

    def __init__(self, reader, writer):
        self.r, self.w, self.buf = reader, writer, bytearray()

    async def handshake(self) -> bool:
        head = await self.r.readuntil(b"\r\n\r\n")
        headers = {}
        for line in head.decode("latin-1").split("\r\n")[1:]:
            if ":" in line:
                k, v = line.split(":", 1)
                headers[k.strip().lower()] = v.strip()
        key = headers.get("sec-websocket-key")
        if not key:
            self.w.write(b"HTTP/1.1 400 Bad Request\r\n\r\n")
            return False
        accept = base64.b64encode(hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest())
        proto = "Sec-WebSocket-Protocol: mqtt\r\n" if "mqtt" in headers.get("sec-websocket-protocol", "") else ""
        self.w.write(b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                     b"Sec-WebSocket-Accept: " + accept + b"\r\n" + proto.encode() + b"\r\n")
        return True

    async def _frame(self):
        b0, b1 = await self.r.readexactly(2)
        op, masked, n = b0 & 0x0F, b1 & 0x80, b1 & 0x7F
        if n == 126:
            n = struct.unpack("!H", await self.r.readexactly(2))[0]
        elif n == 127:
            n = struct.unpack("!Q", await self.r.readexactly(8))[0]
        mask = await self.r.readexactly(4) if masked else b"\0\0\0\0"
        data = bytearray(await self.r.readexactly(n))
        for i in range(n):
            data[i] ^= mask[i % 4]
        return op, bytes(data)

    async def readexactly(self, n):
        while len(self.buf) < n:
            op, data = await self._frame()
            if op == 8:
                raise asyncio.IncompleteReadError(b"", n)
            if op == 9:
                self._send(0xA, data)
            elif op in (0, 1, 2):
                self.buf += data
        out, self.buf = bytes(self.buf[:n]), self.buf[n:]
        return out

    def _send(self, op, data):
        n = len(data)
        head = bytes([0x80 | op])
        if n < 126:
            head += bytes([n])
        elif n < 65536:
            head += bytes([126]) + struct.pack("!H", n)
        else:
            head += bytes([127]) + struct.pack("!Q", n)
        self.w.write(head + data)

    def write(self, data: bytes):
        self._send(0x2, data)

    def close(self):
        self.w.close()


# -------------------------------------------------------------------- broker
class Broker:
    def __init__(self, verbose=False):
        self.clients: dict[object, set[str]] = {}
        self.retained: dict[str, bytes] = {}
        self.verbose = verbose

    def route(self, topic: str, payload: bytes, retain: bool):
        if retain:
            if payload:
                self.retained[topic] = payload
            else:
                self.retained.pop(topic, None)
        pkt = publish_packet(topic, payload)
        for stream, subs in list(self.clients.items()):
            if any(topic_matches(f, topic) for f in subs):
                try:
                    stream.write(pkt)
                except Exception:
                    pass

    async def session(self, stream, peer):
        cid = "?"
        try:
            while True:
                h = (await stream.readexactly(1))[0]
                mult, length = 1, 0
                while True:
                    b = (await stream.readexactly(1))[0]
                    length += (b & 0x7F) * mult
                    mult *= 128
                    if not b & 0x80:
                        break
                body = await stream.readexactly(length) if length else b""
                ptype, flags = h >> 4, h & 0x0F

                if ptype == 1:                                   # CONNECT
                    _, i = mqtt_str(body, 0)
                    i += 1                                       # protocol level
                    i += 1 + 2                                   # flags + keepalive
                    cid, i = mqtt_str(body, i)
                    self.clients[stream] = set()
                    stream.write(b"\x20\x02\x00\x00")
                    print(f"[broker] + {cid} ({peer})")
                elif ptype == 3:                                 # PUBLISH
                    qos, retain = (flags >> 1) & 3, bool(flags & 1)
                    topic, i = mqtt_str(body, 0)
                    if qos:
                        pid = body[i:i + 2]
                        i += 2
                        stream.write((b"\x40\x02" if qos == 1 else b"\x50\x02") + pid)
                    if self.verbose and not topic.endswith("/status"):
                        print(f"[broker] {topic} {body[i:][:120]!r}")
                    self.route(topic, body[i:], retain)
                elif ptype == 6:                                 # PUBREL -> PUBCOMP
                    stream.write(b"\x70\x02" + body[:2])
                elif ptype == 8:                                 # SUBSCRIBE
                    pid, i, codes = body[:2], 2, bytearray()
                    while i < len(body):
                        flt, i = mqtt_str(body, i)
                        i += 1
                        self.clients.setdefault(stream, set()).add(flt)
                        codes.append(0)                          # granted QoS 0
                        for t, p in self.retained.items():
                            if topic_matches(flt, t):
                                stream.write(publish_packet(t, p, retain=True))
                    stream.write(b"\x90" + encode_len(2 + len(codes)) + pid + bytes(codes))
                elif ptype == 10:                                # UNSUBSCRIBE
                    pid, i = body[:2], 2
                    while i < len(body):
                        flt, i = mqtt_str(body, i)
                        self.clients.get(stream, set()).discard(flt)
                    stream.write(b"\xb0\x02" + pid)
                elif ptype == 12:                                # PINGREQ
                    stream.write(b"\xd0\x00")
                elif ptype == 14:                                # DISCONNECT
                    break
        except (asyncio.IncompleteReadError, ConnectionError, OSError):
            pass
        finally:
            self.clients.pop(stream, None)
            stream.close()
            print(f"[broker] - {cid}")

    async def on_tcp(self, reader, writer):
        await self.session(TcpStream(reader, writer), writer.get_extra_info("peername"))

    async def on_ws(self, reader, writer):
        ws = WsStream(reader, writer)
        try:
            if not await ws.handshake():
                writer.close()
                return
        except (asyncio.IncompleteReadError, asyncio.LimitOverrunError, ConnectionError):
            writer.close()
            return
        await self.session(ws, writer.get_extra_info("peername"))


async def main(args):
    b = Broker(args.verbose)
    tcp = await asyncio.start_server(b.on_tcp, args.bind, args.tcp)
    ws = await asyncio.start_server(b.on_ws, args.bind, args.ws)
    print(f"[broker] dev MQTT broker on tcp://{args.bind}:{args.tcp} and ws://{args.bind}:{args.ws}")
    async with tcp, ws:
        await asyncio.gather(tcp.serve_forever(), ws.serve_forever())


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bind", default="0.0.0.0")
    ap.add_argument("--tcp", type=int, default=1883)
    ap.add_argument("--ws", type=int, default=9001)
    ap.add_argument("-v", "--verbose", action="store_true", help="print every non-status message")
    try:
        asyncio.run(main(ap.parse_args()))
    except KeyboardInterrupt:
        pass
