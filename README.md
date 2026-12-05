# scorecard-dependency-risk

A project can have a good OpenSSF Scorecard score and still depend on packages
that are poorly maintained or have known vulnerabilities. I want to measure how
often that happens.

This started from the OpenSSF BEAR mentorship idea "Measuring Inherited Supply
Chain Risk Across Open Source Ecosystems". I am trying the idea on a small scale
first, to learn the tools and to see where the hard parts are.

## The three questions

1. Which Scorecard checks fail most often, and is it different between ecosystems?
2. How often do well-scored projects depend on low-scoring or vulnerable packages?
3. Do many projects depend on the same few weak packages?

## Where things are

- `LOG.md` is the research log. Every step is written there: what I ran, what I
  got, and what I think it means so far. Read this first.
- `sample.py` picks the packages to study.
- `collect.py` gets the dependency graph, source repo, Scorecard result and OSV
  vulnerabilities for each one.
- `analyze.py` prints the numbers for the three questions.
- `data/sample-N.json` and `data/snapshot-N/` are the data of a run with N packages per ecosystem.
- `exploration/` has the first small scripts from when I was learning the tools.

## Run it

Python 3.9 or newer, no packages to install.

```
python3 sample.py 2000
python3 collect.py 2000
python3 analyze.py
```

## Check your own project

`check.py` reads a lock file and tells you the Scorecard status of everything in it:

    python3 check.py path/to/package-lock.json
    python3 check.py path/to/Cargo.lock
    python3 check.py path/to/requirements.txt

It prints how many dependencies score below 5, which ones have no score at all,
which have a known vulnerability, and the weak checks of the lowest ones. It
installs nothing and runs no package code. `--json` gives the same as JSON.

There is also a page to browse the study data: https://depstudy.airis.org.in/

## Status

Pilot only. The numbers in the log are from 100 packages per ecosystem and are
not conclusions yet. The log says what is wrong with the pilot and what changes
next.
