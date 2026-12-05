"""Pick the packages to study: the most downloaded packages in each ecosystem.

Writes data/sample-<N>.json. Usage:  python3 sample.py 2000
"""
import datetime
import json
import re
import sys
import time
import urllib.request

UA = {"User-Agent": "scorecard-dependency-risk-study"}


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode()


def pypi(n):
    url = "https://hugovk.github.io/top-pypi-packages/top-pypi-packages.min.json"
    data = json.loads(fetch(url))
    return url, data["last_update"], [r["project"] for r in data["rows"][:n]]


def npm(n):
    meta = json.loads(fetch("https://unpkg.com/npm-high-impact/package.json"))
    url = f"https://unpkg.com/npm-high-impact@{meta['version']}/lib/top-download.js"
    names = re.findall(r"^\s*'([^']+)',?\s*$", fetch(url), flags=re.M)
    return url, meta["version"], names[:n]


def cargo(n):
    url = "https://crates.io/api/v1/crates?sort=downloads&per_page=100&page="
    names, page = [], 1
    while len(names) < n:
        names += [c["id"] for c in json.loads(fetch(url + str(page)))["crates"]]
        page += 1
        time.sleep(1)   # crates.io asks for at most one request per second
    return url, "live", names[:n]


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    out = {"retrieved": datetime.date.today().isoformat(), "size_per_ecosystem": n, "ecosystems": {}}
    for eco, fn in (("pypi", pypi), ("npm", npm), ("cargo", cargo)):
        source, source_version, names = fn(n)
        out["ecosystems"][eco] = {"source": source, "source_version": source_version, "packages": names}
        print(eco, len(names), names[:5])
    with open(f"data/sample-{n}.json", "w") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
