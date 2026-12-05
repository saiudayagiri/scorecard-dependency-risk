"""Resolve dependencies with the real package manager, without running package code.

Runs inside a container that has the package manager (pip, npm or cargo).
Input:  /in/<eco>.txt   one "name version" per line; version "-" means the newest release
Output: /out/<eco>/resolved.jsonl   one JSON line per root
        /out/<eco>/locks/<n>/       the lockfile each resolution produced (for Syft)

  pip    pip install --dry-run --only-binary=:all: --report   (no install, no sdist build)
  npm    npm install --package-lock-only --ignore-scripts     (lockfile only, no scripts)
  cargo  cargo generate-lockfile + cargo metadata             (no build scripts run)

Usage:  python3 resolve.py pypi|npm|cargo [workers]
"""
import concurrent.futures
import json
import os
import subprocess
import sys

ECO = sys.argv[1]
WORKERS = int(sys.argv[2]) if len(sys.argv) > 2 else 16
OUT = f"/out/{ECO}"
TIMEOUT = 600


def run(cmd, cwd):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=TIMEOUT)
    return p.returncode, p.stdout, p.stderr


def pypi(name, version, d):
    code, _, err = run([sys.executable, "-m", "pip", "install", "--dry-run", "--ignore-installed",
                        "--only-binary=:all:", "--no-input", "--disable-pip-version-check",
                        "--quiet", "--report", "report.json",
                        name if version == "-" else f"{name}=={version}"], d)
    if code != 0:
        return None, err.strip().splitlines()[-1][:300] if err.strip() else "pip failed"
    with open(os.path.join(d, "report.json")) as f:
        items = json.load(f)["install"]
    pkgs = sorted((i["metadata"]["name"], i["metadata"]["version"]) for i in items)
    with open(os.path.join(d, "requirements.txt"), "w") as f:
        f.writelines(f"{n}=={v}\n" for n, v in pkgs)
    os.remove(os.path.join(d, "report.json"))
    return pkgs, None


def npm(name, version, d):
    with open(os.path.join(d, "package.json"), "w") as f:
        json.dump({"name": "study-root", "version": "1.0.0",
                   "dependencies": {name: "latest" if version == "-" else version}}, f)
    code, _, err = run(["npm", "install", "--package-lock-only", "--ignore-scripts", "--no-audit",
                        "--no-fund", "--omit=dev", "--loglevel=error"], d)
    if code != 0:
        return None, err.strip().splitlines()[-1][:300] if err.strip() else "npm failed"
    with open(os.path.join(d, "package-lock.json")) as f:
        lock = json.load(f)
    pkgs = set()
    for path, meta in lock.get("packages", {}).items():
        if not path or meta.get("dev") or meta.get("link") or "version" not in meta:
            continue
        pkgs.add((meta.get("name") or path.split("node_modules/")[-1], meta["version"],
                  bool(meta.get("optional"))))
    return sorted(pkgs), None


def cargo(name, version, d):
    os.makedirs(os.path.join(d, "src"))
    open(os.path.join(d, "src", "lib.rs"), "w").close()
    with open(os.path.join(d, "Cargo.toml"), "w") as f:
        f.write('[package]\nname = "study-root"\nversion = "0.0.0"\nedition = "2021"\n\n'
                f'[dependencies]\n{json.dumps(name)} = "{"*" if version == "-" else "=" + version}"\n')
    code, _, err = run(["cargo", "generate-lockfile", "--quiet"], d)
    if code != 0:
        return None, err.strip().splitlines()[-1][:300] if err.strip() else "cargo failed"
    # the lockfile covers every platform; cargo metadata gives the Linux subset
    code, out, err = run(["cargo", "metadata", "--format-version", "1", "--locked",
                          "--filter-platform", "x86_64-unknown-linux-gnu"], d)
    linux = None
    if code == 0:
        meta = json.loads(out)
        by_id = {p["id"]: (p["name"], p["version"]) for p in meta["packages"]}
        linux = {by_id[n["id"]] for n in meta["resolve"]["nodes"]}
    pkgs, cur = set(), {}
    with open(os.path.join(d, "Cargo.lock")) as f:
        for line in f.read().splitlines() + ["[[package]]"]:
            if line.strip() == "[[package]]":
                if cur.get("name") and cur["name"] != "study-root":
                    key = (cur["name"], cur["version"])
                    pkgs.add((key[0], key[1], linux is not None and key not in linux))
                cur = {}
            elif line.startswith(("name = ", "version = ")):
                k, v = line.split(" = ", 1)
                cur[k] = json.loads(v)
    return sorted(pkgs), None


def norm(name):
    return name.lower().replace("_", "-").replace(".", "-")


def one(item):
    i, name, version = item
    d = os.path.join(OUT, "locks", str(i))
    os.makedirs(d, exist_ok=True)
    row = {"n": i, "name": name, "version": version, "packages": None, "error": None}
    try:
        row["packages"], row["error"] = {"pypi": pypi, "npm": npm, "cargo": cargo}[ECO](name, version, d)
        if row["packages"] is not None:
            # the root is in its own list: note its resolved version, keep only dependencies
            same = [p for p in row["packages"] if norm(p[0]) == norm(name)]
            if same:
                row["version"] = same[-1][1]
                row["packages"] = [p for p in row["packages"] if norm(p[0]) != norm(name)]
    except subprocess.TimeoutExpired:
        row["error"] = "timeout"
    except Exception as e:      # keep going, record what happened
        row["error"] = f"{type(e).__name__}: {e}"[:300]
    return row


def main():
    os.makedirs(os.path.join(OUT, "locks"), exist_ok=True)
    with open(f"/in/{ECO}.txt") as f:
        items = [(i, *line.split()) for i, line in enumerate(f) if line.strip()]
    done = 0
    with open(os.path.join(OUT, "resolved.jsonl"), "w") as out, \
            concurrent.futures.ThreadPoolExecutor(WORKERS) as pool:
        for row in pool.map(one, items):
            out.write(json.dumps(row) + "\n")
            out.flush()
            done += 1
            if done % 200 == 0:
                print(f"{ECO}: {done}/{len(items)}", flush=True)
    print(f"{ECO}: finished {done}", flush=True)


if __name__ == "__main__":
    main()
