"""Point 5c: external data for the link analysis (no Telegram, no site is opened).

Two steps, both resumable:
  blocklists  download public scam / phishing domain lists once (static files from GitHub /
              abuse.ch) into data/interim/links/blocklists/ (raw files gitignored; a manifest
              with URL, date, size and sha256 is committed).
  rdap        ask the domain **registries** (RDAP, the successor of WHOIS) for the
              registration date of every web domain linked in the window. Only the domain
              name is sent; the linked site itself is never contacted. Cached in
              data/interim/links/rdap.csv (rerun continues where it stopped).

Usage:
    python scripts/links_external.py blocklists
    python scripts/links_external.py rdap [--workers 4]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import socket
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "interim" / "links"
BL_DIR = OUT / "blocklists"
socket.setdefaulttimeout(20)
UA = {"User-Agent": "research-measurement-client/1.0"}

BLOCKLISTS = {
    "metamask": "https://raw.githubusercontent.com/MetaMask/eth-phishing-detect/main/src/config.json",
    "scamsniffer": "https://raw.githubusercontent.com/scamsniffer/scam-database/main/blacklist/domains.json",
    "polkadot": "https://raw.githubusercontent.com/polkadot-js/phishing/master/all.json",
    "phishing_database": "https://raw.githubusercontent.com/mitchellkrogza/Phishing.Database/master/phishing-domains-ACTIVE.txt",
}


def get(url: str, timeout: int = 60) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def blocklists() -> None:
    BL_DIR.mkdir(parents=True, exist_ok=True)
    manifest = []
    for name, url in BLOCKLISTS.items():
        path = BL_DIR / f"{name}.raw"
        try:
            data = get(url, timeout=180)
        except (urllib.error.URLError, TimeoutError) as e:
            print(f"{name}: FAILED ({e})")
            continue
        path.write_bytes(data)
        manifest.append({"name": name, "url": url, "downloaded_utc":
                         datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
                         "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
        print(f"{name}: {len(data):,} bytes")
    with open(OUT / "blocklists_manifest.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(manifest[0]))
        w.writeheader()
        w.writerows(manifest)


# --- RDAP --------------------------------------------------------------------------------
def rdap_servers() -> dict[str, str]:
    """TLD → RDAP base URL, from the IANA bootstrap file."""
    boot = json.loads(get("https://data.iana.org/rdap/dns.json"))
    out = {}
    for tlds, urls in boot["services"]:
        base = next((u for u in urls if u.startswith("https")), urls[0])
        for t in tlds:
            out[t.lower()] = base if base.endswith("/") else base + "/"
    return out


def rdap_one(domain: str, servers: dict[str, str]) -> dict:
    tld = domain.rsplit(".", 1)[-1]
    base = servers.get(tld)
    row = {"domain": domain, "status": "", "registered": "", "registrar": "", "checked_utc":
           datetime.now(timezone.utc).strftime("%Y-%m-%d")}
    if not base:
        row["status"] = "no_rdap_for_tld"
        return row
    for attempt in range(3):
        try:
            d = json.loads(get(base + "domain/" + domain, timeout=15))
            ev = {e.get("eventAction"): e.get("eventDate", "") for e in d.get("events", [])}
            row["registered"] = (ev.get("registration") or "")[:10]
            for ent in d.get("entities", []):
                if "registrar" in ent.get("roles", []):
                    v = ent.get("vcardArray", [None, []])[1]
                    fn = [x[3] for x in v if x and x[0] == "fn"]
                    row["registrar"] = fn[0] if fn else ""
            row["status"] = "ok"
            return row
        except urllib.error.HTTPError as e:
            if e.code == 404:
                row["status"] = "not_found"
                return row
            if e.code == 429:
                time.sleep(10 * (attempt + 1))
                continue
            row["status"] = f"http_{e.code}"
            return row
        except Exception as e:  # timeouts, bad JSON
            row["status"] = f"error_{type(e).__name__}"
            time.sleep(2)
    return row


def rdap(workers: int) -> None:
    import pandas as pd
    links = pd.read_csv(OUT / "links_raw.csv.gz", usecols=["kind", "target"])
    domains = sorted(set(links.loc[links["kind"] == "web", "target"]))
    cache = OUT / "rdap.csv"
    done = set()
    if cache.exists():
        done = set(pd.read_csv(cache)["domain"])
    todo = [d for d in domains if d not in done]
    print(f"{len(domains)} domains, {len(done)} cached, {len(todo)} to query")
    servers = rdap_servers()
    new = not cache.exists()
    with open(cache, "a", newline="") as f, ThreadPoolExecutor(workers) as ex:
        w = csv.DictWriter(f, fieldnames=["domain", "status", "registered", "registrar",
                                          "checked_utc"])
        if new:
            w.writeheader()
        futures = [ex.submit(rdap_one, d, servers) for d in todo]
        for i, fut in enumerate(as_completed(futures), 1):  # a slow registry blocks nothing
            w.writerow(fut.result())
            f.flush()
            if i % 200 == 0:
                print(f"{i}/{len(todo)}", flush=True)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("step", choices=["blocklists", "rdap"])
    p.add_argument("--workers", type=int, default=4)
    a = p.parse_args()
    blocklists() if a.step == "blocklists" else rdap(a.workers)


if __name__ == "__main__":
    sys.exit(main())
