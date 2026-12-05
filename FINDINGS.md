# What I found

A short summary of the results so far, for the cover letter. Every number has a
file behind it in `results/`, and the steps that produced it are in `LOG.md`.

The question: a project can have a good OpenSSF Scorecard score and still depend
on packages that score badly. How often does that happen, and is it the same
few packages everywhere?

## How I measured it

- The most downloaded packages in each ecosystem (PyPI, npm, crates.io, and now
  RubyGems and Go), 10,000 to 15,000 per ecosystem.
- For each one I resolved its real dependencies with the package manager itself
  (pip/uv, npm, cargo, bundler, go), not a third-party graph. No package code is
  ever run.
- For every dependency I took its repository's Scorecard score from
  api.scorecard.dev, and known vulnerabilities from OSV.
- An "analysed project" has a Scorecard result and at least five dependencies
  from other repositories. I keep one project per repository. "Low" is a score
  below 5.0, fixed before I looked at any results.
- Every percentage has a 95% Wilson interval. The correlation is Spearman's,
  with a bootstrap interval.

## The three findings

**1. Almost every popular project depends on something weak.**
At least one dependency scores below 5.0 for 78% of PyPI projects, 98% of npm,
97% of crates.io. For projects that themselves score 7.0 or above it is 76%,
93%, 100%. A good score does not protect the dependencies.

**2. A project's own score barely predicts its dependencies' scores — except in npm.**
Rank correlation between a project's score and the median score of its
dependencies: PyPI -0.00, crates.io 0.03, npm 0.37. In three of the five
ecosystems, knowing a project scores well tells you almost nothing about what it
depends on.

**3. It is the same short list of packages everywhere.**
The ten most depended-on weak packages are reached by 49% of PyPI projects, 55%
of npm, 90% of crates.io. In crates.io one package, `quote`, sits under 63% of
all analysed crates. These are not abandoned or dangerous packages: they have no
binaries and a license, but no branch protection, no code review, no security
policy. Fixing one check, Token-Permissions, would lift 31% of the low PyPI
repositories above 5.0 on its own.

## Two things worth saying

- **"Scorecard score" is not one thing.** 96% of the weekly published results
  cover 14 checks, not 18; only repositories that run the action themselves get
  all 18. A score on 14 checks and one on 18 are not on the same scale. A
  pipeline has to record which checks went into each score.
- **The vulnerability count depends on when you resolve.** Package managers pick
  the newest allowed version, so "has a known-vulnerable dependency" dropped from
  12% to 3% in PyPI once I used real resolution instead of an older graph.

## What held up when I pushed on it

- Same answers from two independent sources of dependency lists (deps.dev and
  the package managers).
- Same answers at 10,000 and at 15,000 packages, with tighter intervals.
- Same answers with the Vulnerabilities check removed from every score.
- The whole pipeline reproduced in GUAC: 29,050 SBOMs, scores and OSV attached,
  the question answered in GraphQL, agreeing with the plain-file analysis.

## What it is good for

A short list of packages and a short list of changes. The concentration finding
means a small amount of work on a few packages would raise the floor under a
large share of the ecosystem. The tool in this repo (`check.py`) tells any
project where its own dependencies stand against this baseline.
