"""Trusted operator chooses account names, credentials rotate on restart."""
import argparse
import re
import secrets
import sys

import uvicorn
from app.main import app
from app.access import Access


def configure(names):
    if not sys.stdout.isatty() or not all(re.fullmatch("[a-z0-9_-]{1,32}", n) for n in names):
        raise SystemExit("Gunakan terminal interaktif dan nama akun a-z, 0-9, _ atau - (1 sampai 32 karakter).")
    accounts = {name: secrets.token_urlsafe(24) for name in names}
    app.state.access = Access(accounts)
    print("Kata sandi sementara. Jaga kerahasiaan terminal ini.")
    for name, password in accounts.items():
        print(name, password)
    return app


def local():
    """Uvicorn factory for the single local development account."""
    return configure(["aziz"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("accounts", nargs="+")
    configure(parser.parse_args().accounts)
    uvicorn.run(app, host="127.0.0.1", port=8001, proxy_headers=False, access_log=False)
