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

---

## 2. Running Scorecard myself (5 Dec 2026)

**What I ran**

- The Scorecard GitHub Action (v2.6.0, example workflow from the action's README)
  on an empty test repo.
- Scorecard v5.7.0 in Docker on a real project I maintain,
  `nst-sdc/Open-Source-Tracker-NST`.

**What I got**

- Empty test repo: 4.2. A new repo gets 0 on Maintained for its first 90 days,
  and 0 on License, Security-Policy and Branch-Protection until you add them.
- My project: 4.5. It got 10 on Maintained and CI-Tests, and 0 on
  Vulnerabilities with 48 known advisories in its dependencies.
- A repo that runs the action itself gets 18 checks. Repos that are only scanned
  by the weekly Scorecard job get fewer.

**What I think so far**

- My own project is an example of the research question: actively maintained,
  CI on every PR, and 48 dependency vulnerabilities.
- The Vulnerabilities check inside Scorecard uses OSV data. So "Scorecard score"
  and "OSV vulnerabilities" are not two independent measurements. If I compare
  them I should either drop that check from the score or compare check by check.
- The number of checks is not the same for every repo, so comparing total scores
  between repos is not fully fair. Comparing single checks is safer.

---

## 3. Syft and GUAC on one repo (5 Dec 2026)

**What I ran**

- Syft 1.57.2 on the same project, output as SPDX JSON.
- GUAC v1.1.0 (demo compose, in memory). Ingested the SBOM, let its deps.dev
  collector and OSV certifier run.
- `exploration/guac_report.py`, which asks GUAC for every package: its repo, the
  repo's Scorecard result, and its vulnerabilities.

**What I got**

- SBOM: 207 packages (139 Rust, 57 npm, 9 GitHub Actions).
- After GUAC: npm 57 packages, 40 with a Scorecard result, median 6.8.
  Rust 392 packages, 304 with a result, median 4.6.
- Low score and known vulnerability together: source-map-js (2.8), atty (2.3),
  fxhash (1.8).

**What I think so far**

- The full tool chain from the mentorship description works on my machine.
- GUAC's collector added packages that are not in my lockfile. Cargo.lock has
  140 packages, the graph had 392. So numbers taken straight from GUAC count
  things I do not ship. The lockfile or SBOM has to stay the source of truth for
  "what is a dependency".
- Syft left out dev dependencies (57 of 505 npm lockfile entries). Whether dev
  dependencies count as inherited risk has to be decided and written down.
- My report joined by package name, not version, so its vulnerability counts
  were too high. The real pipeline must join on name and version.
- Three tools gave three different vulnerability counts for the same repo.
  Scope differences, not errors, but a report must say which scope it uses.

---

## 4. Decisions for the pilot (6 Dec 2026)

I fixed these before running the pilot so I cannot tune them to get a nicer
result afterwards.

| Decision | Choice | Why |
|---|---|---|
| Ecosystems | PyPI, npm, crates.io | Three with different habits, all covered by deps.dev, Scorecard and OSV |
| Sample | 100 most downloaded packages per ecosystem | Simple and repeatable. Only a pilot size |
| Version | Newest release that deps.dev has resolved, at most 180 days older than the latest | See entry 5 |
| Dependencies | The resolved graph from deps.dev, direct and indirect | Same resolver for all three ecosystems |
| "External" dependency | Its repo is different from the root's repo | A package in the same repo is not inherited from someone else |
| Scorecard source | api.scorecard.dev first, deps.dev copy if missing, and I record which | One main source, fallback is visible |
| Vulnerabilities | OSV, by exact package version | Only public advisories |
| Well-scored | score >= 7.0 | |
| Low-scoring | score < 5.0 | |
| Failing check | check score 0 to 3. -1 is left out | -1 means Scorecard could not tell |
| Missing data | Never filled in. Counted and reported separately | |

Not decided yet: whether to drop the Vulnerabilities check from the score
(entry 2), and how to treat dev dependencies (entry 3).

---

## 5. Pilot collection, and what broke (6 Dec 2026)

**What I ran**

```
python3 sample.py 100
python3 collect.py
```

**What I got, first try**

Only 199 of 300 packages resolved. deps.dev returned 404 for the dependency
graph of the newest release of 101 packages. boto3, packaging, certifi and idna
were all in that list.

**What I changed**

1. If the newest release has no graph, use the newest older release that has
   one. This got 290 of 300. But then I checked how old those releases were:
   one was 3,035 days older than the latest (futures-util 0.2.1 instead of
   0.3.34). That is not the current package any more.
2. So I limited the fallback to releases at most 180 days older than the latest.

**What I got, final**

| | PyPI | npm | crates.io |
|---|---|---|---|
| Resolved | 99 / 100 | 95 / 100 | 63 / 100 |

Totals: 598 package versions, 589 with a source repo, 411 repos, 339 with a
Scorecard result, 14 package versions with a known vulnerability.

**What I think so far**

- deps.dev is behind the registries. A study that says "latest version" is
  really studying "latest version deps.dev has resolved". I record both versions
  for every package.
- crates.io through deps.dev is not reliable right now. 37 of the 100 most
  downloaded crates have no graph, and deps.dev's own error for most of them is
  "no candidates found" for a dependency (for example `bytes/^1` for tokio,
  hyper and http). The missing ones are not random: it is the async and web
  stack. So the crates.io numbers below are biased and I do not trust them yet.
  Next step for Rust is to resolve dependencies from crates.io directly.
- Some of the failing requirements are dev dependencies (trybuild). So deps.dev
  seems to include dev dependencies for Rust. I need to check if that is true
  for the graphs that did resolve.

---

## 6. Pilot results (6 Dec 2026)

**What I ran**

```
python3 analyze.py
```

**What I got**

Coverage:

| | PyPI | npm | crates.io |
|---|---|---|---|
| Roots with a Scorecard result | 77 / 99 | 90 / 95 | 58 / 63 |
| Roots with a score and at least one external dependency | 32 | 35 | 39 |
| Dependency links with a Scorecard result | 84% | 81% | 81% |
| Median root score | 6.7 | 4.2 | 5.0 |

Question 1, checks failing most often (share of scored repos):

| PyPI | npm | crates.io |
|---|---|---|
| CII-Best-Practices 88% | Branch-Protection 98% | CII-Best-Practices 100% |
| Branch-Protection 76% | CII-Best-Practices 98% | SAST 94% |
| SAST 64% | Fuzzing 98% | Branch-Protection 87% |
| Pinned-Dependencies 54% | SAST 90% | Pinned-Dependencies 82% |
| Signed-Releases 54% | Pinned-Dependencies 78% | Fuzzing 80% |

Question 2, roots that have at least one low-scoring (< 5.0) external dependency:

| | PyPI | npm | crates.io |
|---|---|---|---|
| Well-scored roots (>= 7.0) | 6 / 15 | 2 / 3 | 2 / 3 |
| All scored roots with dependencies | 9 / 32 (28%) | 29 / 35 (83%) | 33 / 39 (85%) |
| With a dependency that has a known vulnerability | 0 / 32 | 1 / 35 | 8 / 39 |

Question 3, weak packages that most roots depend on: h11 and six (PyPI),
ansi-regex and get-east-asian-width (npm), quote and cfg-if (crates.io).

**What I think so far**

These numbers are too small to be a result. What the pilot really showed:

- **The sample is wrong for this question.** The most downloaded packages are
  mostly small libraries at the bottom of the tree (six, idna, semver, debug).
  Only about a third of them have any external dependency. For question 2 I
  ended with 15, 3 and 3 well-scored roots. Nothing can be claimed from that.
  The sample has to be projects that sit higher up: applications and
  frameworks, or at least packages with a minimum number of dependencies.
- **The ecosystems are very different at the top.** Median score of the most
  downloaded packages is 6.7 on PyPI and 4.2 on npm. With a fixed 7.0 line
  almost no npm package counts as well-scored. A fixed threshold may hide more
  than it shows. Comparing a root with its own dependencies (the gap) could be
  fairer than one cut-off for all ecosystems.
- **Known vulnerabilities are rare when you resolve to the newest versions.**
  No PyPI root had one. That is expected: newest versions are patched. So the newest
  resolution gives a lower bound. What users really have installed is older.
- **Some checks fail for almost everyone.** CII-Best-Practices and SAST fail in
  64% to 100% of repos. A check that nearly all repos fail cannot separate good
  from weak. The useful checks are the ones in the middle.
- **Missing scores are about one in five dependency links** in every ecosystem.

**Next**

1. Change the sample to roots that have dependencies, and make it much bigger.
2. Resolve Rust dependencies from crates.io so that ecosystem is not biased.
3. Recompute scores without the Vulnerabilities check and see if results move.
4. Add uncertainty (confidence intervals) before stating any percentage.
5. Load the snapshot into GUAC and check that it gives the same counts.

---

## 7. Decisions for the bigger run (6 Dec 2026)

The pilot showed the sample was wrong (entry 6). These are the changes, written
down before I run anything.

| Decision | Pilot | Now | Why |
|---|---|---|---|
| Sample size | 100 per ecosystem | 2,000 most downloaded per ecosystem | Enough roots left after filtering |
| Which roots are analysed | all | only roots with at least 5 external dependencies | A root with no dependencies cannot inherit anything. 5 is a round number I picked, I will also show 1 and 10 |
| Well-scored, main definition | >= 7.0 | >= 7.0 (unchanged) | So pilot and full run can be compared |
| Well-scored, second definition | none | top quarter of root scores inside the same ecosystem | Median scores differ a lot between ecosystems, a fixed line is unfair to npm |
| Low-scoring, second definition | none | bottom quarter of all scored repos in that ecosystem | Same reason |
| Uncertainty | none | 95% Wilson interval on every percentage | So small groups are visible as small |

Everything else stays as in entry 4.

What I expect, so I can be proven wrong: most well-scored roots with 5 or more
dependencies will have at least one low-scoring dependency, in all three
ecosystems, and the share will be highest in npm because trees are deepest there.

Rust: I run it through deps.dev again first, to see how many of 2,000 resolve.
If it is still around 60% I will report Rust separately and not mix it into the
main numbers.

One more decision, added while the collection was still running and before I
saw any number from it:

"At least one low-scoring dependency" goes up by itself when a project has more
dependencies. With 50 dependencies almost anyone has one weak one. So that
percentage alone proves little. I add three things:

- What share would have a low-scoring dependency **by chance**, if each
  dependency was drawn at random from the scored repos of that ecosystem.
- The **share** of a root's dependencies that are low-scoring, compared between
  well-scored roots and the rest.
- The **rank correlation** (Spearman) between a root's score and the median
  score of its dependencies, with a bootstrap interval.

If well-scored roots choose better dependencies, the correlation is clearly
positive and their share of weak dependencies is lower. If a good score says
nothing about what is underneath, the correlation is near zero. That is the
real test of the research question.

---

## 8. The bigger collection (6 Dec 2026)

**What I ran**

```
python3 sample.py 2000
python3 collect.py
```

About 35 minutes. Every API answer is cached, so a rerun takes seconds.

**What I got**

| | PyPI | npm | crates.io |
|---|---|---|---|
| Sampled | 2,000 | 2,000 | 2,000 |
| Dependency graph resolved | 1,950 (98%) | 1,946 (97%) | 1,223 (61%) |
| Used an older release because the newest had no graph | 615 | 430 | 149 |
| Root has a Scorecard result | 1,348 | 1,635 | 905 |
| With a score and at least 5 external dependencies | 466 | 414 | 536 |

In total: 7,839 package versions, 7,566 with a source repo, 4,344 repos, 3,339
with a Scorecard result, 189 package versions with a known vulnerability.

Where the scores came from: 2,847 from api.scorecard.dev, 492 from the deps.dev
copy, 1,005 repos have none. 564 of the 3,339 scores are older than 90 days, and
almost all of those are the deps.dev copies.

I checked five scores by hand against the live Scorecard API (six, debug,
quote, filelock, wrapt). The four that the API has were identical. wrapt is not
in the API, its score is from deps.dev.

**What I think so far**

- Rust did not get better with a bigger sample: 61% resolved, and 683 of the 777
  failures are the same deps.dev "no candidates found" error. As decided in
  entry 7, Rust is reported separately and I do not mix it into the main claims.
- A third of the most downloaded PyPI packages have no Scorecard result at all.
  Before asking about dependencies, a lot of important roots cannot be scored.
- Many roots live in the same repository: 118 npm roots are babel, 52 PyPI roots
  are google-cloud-python, 42 are the Azure SDK. They share one score and
  similar dependencies, so they are not separate observations. I did not plan
  for this in entry 7. See entry 9.

