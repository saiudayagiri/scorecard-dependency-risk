"""Join the package-manager resolutions from the cluster with repos, scores and OSV.

Reads  data/resolved-<N>/<eco>.jsonl.gz     (output of cluster/resolve.py)
Writes data/snapshot-<N>pm/               (same layout as collect.py, so analyze.py works on it)

The dependency lists come from pip (uv), npm and cargo. deps.dev is used only to
find each package's source repository.

Usage:  python3 enrich.py 10000
"""
import datetime
import gzip
import json
import os
import sys

from collect import DEPS, get, osv, pmap, quote, scorecard

TAG = sys.argv[1] if len(sys.argv) > 1 else "10000"
SRC = f"data/resolved-{TAG}"
OUT = f"data/snapshot-{TAG}pm"
# every ecosystem that has a resolver file in the folder
ECOSYSTEMS = [e for e in ("pypi", "npm", "cargo", "rubygems", "go") if os.path.exists(f"{SRC}/{e}.jsonl.gz")]


def repos_in(data):
    return [p["projectKey"]["id"] for p in (data or {}).get("relatedProjects", [])
            if p.get("relationType") == "SOURCE_REPO"]


def source_repo(key):
    """Repo of this exact version. deps.dev may not know a very new version yet,
    then take the repo of the newest version it does know."""
    eco, name, version = key
    base = f"{DEPS}/systems/{eco}/packages/{quote(name)}"
    found = repos_in(get(f"{base}/versions/{quote(version)}"))
    if found:
        return found[0]
    pkg = get(base)
    if not pkg:
        return None
    versions = sorted((v for v in pkg["versions"] if v.get("publishedAt")),
                      key=lambda v: v["publishedAt"], reverse=True)
    for v in versions[:3]:
        found = repos_in(get(f"{base}/versions/{quote(v['versionKey']['version'])}"))
        if found:
            return found[0]
    return None


def main():
    os.makedirs(OUT, exist_ok=True)
    roots = []
    for eco in ECOSYSTEMS:
        with gzip.open(f"{SRC}/{eco}.jsonl.gz", "rt") as f:
            for row in map(json.loads, f):
                root = {"eco": eco, "rank": row["n"] + 1, "name": row["name"],
                        "version": row["version"], "latest": row["version"],
                        "deps": [], "error": row["error"]}
                if row["packages"] is None or row["version"] == "-":
                    root["error"] = root["error"] or "root version not found in its own resolution"
                    root["version"] = None
                else:
                    for p in row["packages"]:
                        flag = p[2] if len(p) > 2 else False
                        if eco == "cargo" and flag:
                            continue        # not used on Linux
                        root["deps"].append({"name": p[0], "version": p[1], "optional": bool(flag)})
                roots.append(root)
    roots.sort(key=lambda r: (r["eco"], r["rank"]))
    print("roots resolved:", sum(r["error"] is None for r in roots), "of", len(roots))

    keys = sorted({(r["eco"], r["name"], r["version"]) for r in roots if r["version"]} |
                  {(r["eco"], d["name"], d["version"]) for r in roots for d in r["deps"]})
    repo_of = dict(zip(keys, pmap(source_repo, keys)))
    print("package versions:", len(keys), " with a source repo:", sum(v is not None for v in repo_of.values()))

    repos = sorted({r for r in repo_of.values() if r})
    cards = pmap(scorecard, repos)
    print("repositories:", len(repos), " with a Scorecard result:", sum(c["score"] is not None for c in cards))

    vulns = osv(keys)
    print("package versions with a known vulnerability:", sum(bool(v) for v in vulns.values()))

    def dump(name, rows):
        with gzip.open(os.path.join(OUT, name + ".gz"), "wt") as f:
            for row in rows:
                f.write(json.dumps(row, sort_keys=True) + "\n")

    dump("roots.jsonl", roots)
    dump("packages.jsonl", [{"eco": e, "name": n, "version": v, "repo": repo_of[(e, n, v)],
                             "vulns": vulns[(e, n, v)]} for e, n, v in keys])
    dump("repos.jsonl", cards)
    with open(os.path.join(OUT, "meta.json"), "w") as f:
        json.dump({"collected": datetime.datetime.utcnow().isoformat(timespec="seconds") + "Z",
                   "dependencies_from": "pip (uv), npm, cargo on the cluster", "sample": TAG}, f, indent=1)


if __name__ == "__main__":
    main()
