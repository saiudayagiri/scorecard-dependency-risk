# Research log

I write every step here: what I ran, what I got, and what I think it means so
far. Newest entry is at the bottom. If a later step proves an earlier one wrong,
I say so in the later entry and leave the old one as it was.

---

## 1. First look with public APIs (5 Dec 2026)

**What I ran**

`exploration/mini_pipeline.py` on three PyPI packages. For one package it gets
the dependency list from deps.dev, the source repo of each dependency, the
Scorecard score of that repo, and known vulnerabilities from OSV.

```
python3 exploration/mini_pipeline.py requests 2.31.0
python3 exploration/mini_pipeline.py sympy 1.13.3
python3 exploration/mini_pipeline.py flask 3.0.0
```

**What I got**

| Package | Own score | Dependencies (score) |
|---|---|---|
| requests 2.31.0 | 8.2 | certifi 6.3, idna 8.5, urllib3 8.6, charset-normalizer none |
| sympy 1.13.3 | 5.7 | mpmath 4.7 |
| flask 3.0.0 | 7.1 | click 7.4, werkzeug 6.0, jinja2 5.9, markupsafe 5.6, itsdangerous 5.4, blinker none |

**What I think so far**

- The effect exists even in three packages. Flask is 7.1 but four of its six
  dependencies are between 5.4 and 6.0.
- Some dependencies have no Scorecard result at all (charset-normalizer, blinker).
  Missing data is going to be a real part of this.
- Mapping a package to its repo is fragile. Scorecard did not know
  `mpmath/mpmath`, only the old address `fredrik-johansson/mpmath`.
- The score for requests was 8.2 in deps.dev and 7.7 in the Scorecard API on the
  same day. I have to pick one source and write down the date.
- deps.dev resolved requests 2.31.0 (from 2023) with today's newest dependencies.
  So "which version of the dependency" is a decision, not a given.
