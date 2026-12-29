#!/usr/bin/env python3
"""CmMint agent IRC: tiny local-first IRC server + status bot (stdlib only).

Fred, 2026-12-28: IRC/mIRC-style agent chat on everland, wired up with the
Sonic CLI terminal work. Local-first by construction:

- Server binds ONLY loopback + the host's Tailscale address (100.64.0.0/10).
  Any other bind address is refused (fail-closed). Never public internet.
- No password: the network boundary is loopback/tailnet. Nothing secret is
  stored anywhere; if that ever changes the password belongs in the
  SnackMachine Secret Store, never in a file here.
- Channels: #agents (agent chat) and #sonic (Sonic CLI talk), created at
  boot with topics. Any other channel can be joined on demand.
- Bot mode joins both channels as `sonicbot` and answers !ping / !status /
  !help with host + Sonic version. It runs no shell commands from chat.

Usage:
  agent_irc.py server [--port 6667] [--bind 127.0.0.1] [--bind <tailnet-ip>]
  agent_irc.py bot    [--host 127.0.0.1] [--port 6667] [--nick sonicbot]
"""
from __future__ import annotations

import argparse
import ipaddress
import os
import socket
import subprocess
import sys
import threading
import time

SERVER_NAME = "everland.cmmint"
DEFAULT_CHANNELS = {
    "#agents": "Agent chat — humans and agents, local-first",
    "#sonic": "Sonic CLI talk — try !status",
}
VERSION = "cmmint-agent-irc 1.2"


def bind_allowed(addr: str) -> bool:
    """Loopback or Tailscale CGNAT range only. Fail closed on anything else."""
    try:
        ip = ipaddress.ip_address(addr)
    except ValueError:
        return False
    return ip.is_loopback or ip in ipaddress.ip_network("100.64.0.0/10")


# ---------------------------------------------------------------- server ---
class Client:
    def __init__(self, conn: socket.socket, addr) -> None:
        self.conn = conn
        self.addr = addr
        self.nick = "*"
        self.user = "unknown"
        self.realname = ""
        self.channels: set[str] = set()
        self.registered = False
        self.lock = threading.Lock()

    @property
    def prefix(self) -> str:
        return f"{self.nick}!{self.user}@{self.addr[0]}"

    def send(self, line: str) -> None:
        with self.lock:
            try:
                self.conn.sendall((line + "\r\n").encode("utf-8", "replace"))
            except OSError:
                pass


class Server:
    def __init__(self, binds: list[str], port: int) -> None:
        self.binds = binds
        self.port = port
        self.clients: list[Client] = []
        self.channels: dict[str, dict] = {
            name: {"topic": topic, "members": set()}
            for name, topic in DEFAULT_CHANNELS.items()
        }
        self.lock = threading.Lock()

    def numeric(self, client: Client, code: str, rest: str) -> None:
        client.send(f":{SERVER_NAME} {code} {client.nick} {rest}")

    def channel_members(self, name: str) -> list[Client]:
        with self.lock:
            return list(self.channels.get(name, {}).get("members", set()))

    def broadcast(self, name: str, line: str, exclude: Client | None = None) -> None:
        for member in self.channel_members(name):
            if member is not exclude:
                member.send(line)

    def serve(self) -> None:
        listeners = []
        for addr in self.binds:
            if not bind_allowed(addr):
                raise SystemExit(f"refusing non-local bind address: {addr}")
            # At boot the tailnet address may not be assigned yet (Tailscale
            # still coming up): wait for it, bounded, instead of crashing
            # and relying on systemd restart timing.
            deadline = time.monotonic() + 120
            while True:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                try:
                    sock.bind((addr, self.port))
                    break
                except OSError as exc:
                    sock.close()
                    if exc.errno != 99 or time.monotonic() >= deadline:
                        raise
                    print(f"waiting for {addr} to be assigned...", flush=True)
                    time.sleep(2)
            sock.listen(32)
            listeners.append(sock)
            print(f"listening on {addr}:{self.port}", flush=True)
        threads = [
            threading.Thread(target=self.accept_loop, args=(s,), daemon=True)
            for s in listeners
        ]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

    def accept_loop(self, sock: socket.socket) -> None:
        while True:
            try:
                conn, addr = sock.accept()
            except OSError:
                return
            client = Client(conn, addr)
            with self.lock:
                self.clients.append(client)
            threading.Thread(target=self.handle, args=(client,), daemon=True).start()

    def welcome(self, client: Client) -> None:
        client.registered = True
        self.numeric(client, "001", f":Welcome to CmMint agent IRC, {client.nick}")
        self.numeric(client, "002", f":Your host is {SERVER_NAME}, running {VERSION}")
        self.numeric(client, "003", ":Local-first: loopback + tailnet only, no public access")
        self.numeric(client, "004", f"{SERVER_NAME} {VERSION} o o")
        self.numeric(client, "375", f":- {SERVER_NAME} Message of the day -")
        self.numeric(client, "372", ":- #agents for agent chat, #sonic for Sonic CLI talk. !status asks the bot.")
        self.numeric(client, "376", ":End of MOTD")

    def join(self, client: Client, name: str) -> None:
        if not name.startswith("#"):
            name = "#" + name
        with self.lock:
            chan = self.channels.setdefault(name, {"topic": "", "members": set()})
            chan["members"].add(client)
            client.channels.add(name)
            topic = chan["topic"]
            names = " ".join(sorted(m.nick for m in chan["members"]))
        self.broadcast(name, f":{client.prefix} JOIN {name}")
        if topic:
            self.numeric(client, "332", f"{name} :{topic}")
        self.numeric(client, "353", f"= {name} :{names}")
        self.numeric(client, "366", f"{name} :End of NAMES list")

    def part(self, client: Client, name: str, reason: str = "") -> None:
        with self.lock:
            chan = self.channels.get(name)
            if chan:
                chan["members"].discard(client)
            client.channels.discard(name)
        self.broadcast(name, f":{client.prefix} PART {name} :{reason}")
        client.send(f":{client.prefix} PART {name} :{reason}")

    def handle(self, client: Client) -> None:
        buf = b""
        try:
            while True:
                data = client.conn.recv(4096)
                if not data:
                    break
                buf += data
                while b"\n" in buf:
                    raw, buf = buf.split(b"\n", 1)
                    line = raw.decode("utf-8", "replace").strip("\r\n ")
                    if line:
                        if not self.dispatch(client, line):
                            return
        except OSError:
            pass
        finally:
            self.disconnect(client)

    def disconnect(self, client: Client) -> None:
        for name in list(client.channels):
            self.broadcast(name, f":{client.prefix} QUIT :connection closed", exclude=client)
            with self.lock:
                chan = self.channels.get(name)
                if chan:
                    chan["members"].discard(client)
        with self.lock:
            if client in self.clients:
                self.clients.remove(client)
        try:
            client.conn.close()
        except OSError:
            pass

    def dispatch(self, client: Client, line: str) -> bool:
        if line.startswith(":"):
            _, _, line = line.partition(" ")
        if " :" in line:
            head, _, trailing = line.partition(" :")
            parts = head.split() + [trailing]
        else:
            parts = line.split()
        if not parts:
            return True
        cmd, args = parts[0].upper(), parts[1:]

        if cmd == "CAP":
            client.send(f":{SERVER_NAME} CAP {client.nick} LS :")
        elif cmd == "PASS":
            pass  # no password on loopback/tailnet; accept and ignore
        elif cmd == "NICK" and args:
            old = client.prefix
            client.nick = args[0]
            if client.registered:
                for name in client.channels:
                    self.broadcast(name, f":{old} NICK {client.nick}")
            elif client.user != "unknown":
                self.welcome(client)
        elif cmd == "USER" and len(args) >= 4:
            client.user, client.realname = args[0], args[3]
            if client.nick != "*" and not client.registered:
                self.welcome(client)
        elif cmd == "PING":
            token = args[0] if args else SERVER_NAME
            client.send(f":{SERVER_NAME} PONG {SERVER_NAME} :{token}")
        elif cmd == "JOIN" and args:
            for name in args[0].split(","):
                if name:
                    self.join(client, name)
        elif cmd == "PART" and args:
            self.part(client, args[0], args[1] if len(args) > 1 else "")
        elif cmd in ("PRIVMSG", "NOTICE") and len(args) >= 2:
            target, text = args[0], args[1]
            if target.startswith("#"):
                self.broadcast(target, f":{client.prefix} {cmd} {target} :{text}", exclude=client)
            else:
                with self.lock:
                    peers = [c for c in self.clients if c.nick == target]
                for peer in peers:
                    peer.send(f":{client.prefix} {cmd} {target} :{text}")
                if not peers and cmd == "PRIVMSG":
                    self.numeric(client, "401", f"{target} :No such nick")
        elif cmd == "NAMES" and args:
            names = " ".join(sorted(m.nick for m in self.channel_members(args[0])))
            self.numeric(client, "353", f"= {args[0]} :{names}")
            self.numeric(client, "366", f"{args[0]} :End of NAMES list")
        elif cmd == "LIST":
            self.numeric(client, "321", "Channel :Users Name")
            with self.lock:
                rows = [(n, len(c["members"]), c["topic"]) for n, c in self.channels.items()]
            for name, count, topic in rows:
                self.numeric(client, "322", f"{name} {count} :{topic}")
            self.numeric(client, "323", ":End of LIST")
        elif cmd == "TOPIC" and args:
            with self.lock:
                topic = self.channels.get(args[0], {}).get("topic", "")
            self.numeric(client, "332", f"{args[0]} :{topic}")
        elif cmd == "WHOIS" and args:
            with self.lock:
                peers = [c for c in self.clients if c.nick == args[0]]
            for peer in peers:
                self.numeric(client, "311", f"{peer.nick} {peer.user} {peer.addr[0]} * :{peer.realname}")
            self.numeric(client, "318", f"{args[0]} :End of WHOIS")
        elif cmd == "QUIT":
            return False
        elif cmd in ("MODE", "WHO", "ISON", "AWAY"):
            pass  # accepted, no-op: enough for HexChat/irssi to be happy
        else:
            self.numeric(client, "421", f"{cmd} :Unknown command")
        return True


# ------------------------------------------------------------------- bot ---
def sonic_version() -> str:
    try:
        out = subprocess.run(
            ["sonic", "--version"], capture_output=True, text=True, timeout=10
        )
        text = (out.stdout or out.stderr).strip().splitlines()
        if text:
            return text[0]
    except (OSError, subprocess.TimeoutExpired):
        pass
    return "sonic version unknown (shim not on PATH?)"


def bot_status() -> str:
    host = socket.gethostname()
    try:
        with open("/proc/uptime") as fh:
            up = int(float(fh.read().split()[0]))
        uptime = f"{up // 86400}d {up % 86400 // 3600}h {up % 3600 // 60}m"
    except OSError:
        uptime = "unknown"
    return f"{host} up {uptime} · {sonic_version()} · channels #agents #sonic"


def run_bot(host: str, port: int, nick: str) -> None:
    while True:  # reconnect loop; systemd also restarts us
        try:
            sock = socket.create_connection((host, port), timeout=15)
        except OSError as exc:
            print(f"bot: connect failed ({exc}), retrying in 5s", flush=True)
            time.sleep(5)
            continue
        # create_connection leaves its timeout on the socket; clear it or an
        # idle readline() raises socket.timeout after 15s (the server sends
        # no periodic PING) and the bot loops disconnect/reconnect every 20s.
        sock.settimeout(None)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
        f = sock.makefile("rwb", buffering=0)

        def send(line: str) -> None:
            f.write((line + "\r\n").encode())

        send(f"NICK {nick}")
        send(f"USER {nick} 0 * :CmMint Sonic status bot")
        joined = False
        try:
            while True:
                raw = f.readline()
                if not raw:
                    break
                line = raw.decode("utf-8", "replace").strip()
                if line.startswith("PING"):
                    send("PONG " + line.split(" ", 1)[1] if " " in line else "PONG")
                elif " 001 " in line and not joined:
                    for chan in DEFAULT_CHANNELS:
                        send(f"JOIN {chan}")
                    joined = True
                elif " PRIVMSG " in line and " :" in line:
                    head, _, text = line.partition(" :")
                    target = head.split(" PRIVMSG ", 1)[1].strip()
                    reply_to = target if target.startswith("#") else head[1:].split("!")[0]
                    cmd = text.strip().lower()
                    if cmd == "!ping":
                        send(f"PRIVMSG {reply_to} :pong")
                    elif cmd == "!status":
                        send(f"PRIVMSG {reply_to} :{bot_status()}")
                    elif cmd == "!help":
                        send(f"PRIVMSG {reply_to} :!ping · !status · !help — local agent chat, loopback+tailnet only")
        except OSError as exc:
            print(f"bot: connection error ({exc})", flush=True)
        finally:
            try:
                f.close()
            except OSError:
                pass
            sock.close()
        print("bot: disconnected, reconnecting in 5s", flush=True)
        time.sleep(5)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    srv = sub.add_parser("server")
    srv.add_argument("--port", type=int, default=6667)
    srv.add_argument("--bind", action="append", default=[])
    bot = sub.add_parser("bot")
    bot.add_argument("--host", default="127.0.0.1")
    bot.add_argument("--port", type=int, default=6667)
    bot.add_argument("--nick", default="sonicbot")
    args = parser.parse_args()
    if args.mode == "server":
        binds = args.bind or ["127.0.0.1"]
        Server(binds, args.port).serve()
    else:
        run_bot(args.host, args.port, args.nick)
    return 0


if __name__ == "__main__":
    sys.exit(main())
