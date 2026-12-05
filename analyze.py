"""Analyse data/snapshot and print the numbers for the three questions.

Definitions (fixed before looking at results):
  well-scored root   Scorecard score >= 7.0
  low-scoring        Scorecard score <  5.0
  failing check      check score 0-3 (-1 means "could not tell" and is left out)
  external dep       dependency whose repository differs from the root's

Usage:  python3 analyze.py
"""
import collections
import json
import statistics

WELL, LOW = 7.0, 5.0


def load(name):
    with open(f"data/snapshot/{name}") as f:
        return [json.loads(line) for line in f]


def pct(a, b):
    return f"{a}/{b} ({100 * a / b:.0f}%)" if b else f"{a}/0"


roots = load("roots.jsonl")
pkg = {(p["eco"], p["name"], p["version"]): p for p in load("packages.jsonl")}
card = {r["repo"]: r for r in load("repos.jsonl")}


def score(repo):
    return card[repo]["score"] if repo in card else None


for eco in ("pypi", "npm", "cargo"):
    R = [r for r in roots if r["eco"] == eco]
    ok = [r for r in R if not r["error"]]
    print(f"\n===== {eco} =====")
    print("coverage")
    print("  roots with a resolved dependency graph:", pct(len(ok), len(R)))

    rows = []          # one row per usable root
    reach = collections.defaultdict(set)   # weak package -> roots that depend on it
    repos_seen = set()
    for r in ok:
        root_repo = pkg[(eco, r["name"], r["version"])]["repo"]
        if root_repo:
            repos_seen.add(root_repo)
        ext = []
        for d in r["deps"]:
            p = pkg[(eco, d["name"], d["version"])]
            if p["repo"]:
                repos_seen.add(p["repo"])
            if p["repo"] and p["repo"] == root_repo:
                continue
            ext.append((d, p, score(p["repo"]) if p["repo"] else None))
        rows.append((r, score(root_repo) if root_repo else None, ext))
        for d, p, s in ext:
            if (s is not None and s < LOW) or p["vulns"]:
                reach[d["name"]].add(r["name"])

    scored_roots = [x for x in rows if x[1] is not None]
    with_deps = [x for x in scored_roots if x[2]]
    all_ext = [e for x in rows for e in x[2]]
    print("  roots with a Scorecard result:", pct(len(scored_roots), len(rows)))
    print("  roots with a score and at least one external dependency:", pct(len(with_deps), len(rows)))
    print("  external dependency links with a Scorecard result:",
          pct(sum(s is not None for _, _, s in all_ext), len(all_ext)))

    print("Q1 failing checks (share of scored repositories, top 6)")
    scored_repos = [card[x] for x in repos_seen if card[x]["score"] is not None]
    fails, seen = collections.Counter(), collections.Counter()
    for c in scored_repos:
        for name, s in c["checks"].items():
            if s >= 0:
                seen[name] += 1
                fails[name] += s <= 3
    for name in sorted(seen, key=lambda n: -fails[n] / seen[n])[:6]:
        print(f"  {name:24} {pct(fails[name], seen[name])}")

    print("Q2 hidden dependency risk")
    if scored_roots:
        print(f"  median root score {statistics.median(x[1] for x in scored_roots):.1f}")
    well = [x for x in with_deps if x[1] >= WELL]
    print(f"  well-scored roots (>= {WELL}) with external dependencies: {len(well)}")
    for label, group in (("well-scored roots", well), ("all scored roots with deps", with_deps)):
        if not group:
            continue
        low = sum(any(s is not None and s < LOW for _, _, s in x[2]) for x in group)
        vuln = sum(any(p["vulns"] for _, p, _ in x[2]) for x in group)
        none = sum(any(s is None for _, _, s in x[2]) for x in group)
        print(f"  {label}:")
        print(f"    at least one low-scoring dependency (< {LOW}):  {pct(low, len(group))}")
        print(f"    at least one dependency with a known vulnerability: {pct(vuln, len(group))}")
        print(f"    at least one dependency with no Scorecard result:   {pct(none, len(group))}")
    gaps = [x[1] - min(s for _, _, s in x[2] if s is not None)
            for x in with_deps if any(s is not None for _, _, s in x[2])]
    if gaps:
        print(f"  root score minus its weakest scored dependency: median {statistics.median(gaps):.1f}, "
              f"max {max(gaps):.1f}  (n={len(gaps)})")

    print("Q3 shared weak points (low-scoring or vulnerable packages, by roots depending on them)")
    for name, rs in sorted(reach.items(), key=lambda kv: -len(kv[1]))[:6]:
        print(f"  {name:28} {len(rs)} roots")
    if not reach:
        print("  none")
