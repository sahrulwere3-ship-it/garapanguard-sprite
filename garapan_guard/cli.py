"""CLI: python -m garapan_guard <perintah>"""
from __future__ import annotations

import argparse
import json
import sys

from . import deadlines as dl
from .agent import GarapanGuardAgent
from .connectors import ConnectorService
from .server import serve


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="garapan_guard", description="GarapanGuard Sprite")
    parser.add_argument("--garapans", help="path garapans.json (default: contoh bawaan)")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("deadlines", help="daftar deadline garapan (WIB)")
    sub.add_parser("ringkasan", help="ringkasan + status connector")
    sub.add_parser("connector", help="status gateway Sprites connector")
    p_vet = sub.add_parser("cek", help="vetting deskripsi garapan")
    p_vet.add_argument("text", nargs="+")
    p_search = sub.add_parser("cari", help="cari via connector github/tavily")
    p_search.add_argument("connector", choices=["github", "tavily", "web"])
    p_search.add_argument("query", nargs="+")
    p_chat = sub.add_parser("chat", help="kirim satu pesan ke agent")
    p_chat.add_argument("message", nargs="+")
    p_serve = sub.add_parser("serve", help="jalankan HTTP server")
    p_serve.add_argument("--port", type=int, default=None)
    p_serve.add_argument("--host", default="0.0.0.0")
    args = parser.parse_args(argv)

    garapans = dl.load_garapans(args.garapans)
    agent = GarapanGuardAgent(garapans=garapans, connector_service=ConnectorService())

    if args.cmd == "serve":
        serve(agent, host=args.host, port=args.port).serve_forever()
        return 0
    if args.cmd == "deadlines":
        print(dl.report_text(garapans))
    elif args.cmd == "ringkasan":
        print(agent.respond("ringkasan")["reply"])
    elif args.cmd == "connector":
        print(json.dumps(agent.connectors.status(), indent=2, ensure_ascii=False))
    elif args.cmd == "cek":
        print(agent.respond("cek: " + " ".join(args.text))["reply"])
    elif args.cmd == "cari":
        name = "tavily" if args.connector == "web" else args.connector
        print(agent.respond(f"cari {name}: " + " ".join(args.query))["reply"])
    elif args.cmd == "chat":
        print(agent.respond(" ".join(args.message))["reply"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
