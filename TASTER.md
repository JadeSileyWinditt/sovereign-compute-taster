# Sovereign Compute — Taster

**Jobs keep running when nodes disappear and packets drop.**

## Run
```bash
bash setup_and_run.sh
```
Requirements: Bash and Python 3. There are no third-party packages. Each run starts with the three demo nodes up, so the command can be repeated.

## Tests
```bash
pip install pytest
pytest -q
```

## What this shows
- k-of-n placement
- a node kill, with a check of whether at least k nodes survive
- resume on the surviving nodes after a delay, accepted only within an allowed window after submission (one hour by default; the job stalls if fewer than k remain)
- packet drops simulated at the sender over a real UDP loopback socket (seeded, so the run is reproducible)
- state that survives restart

## What this does not include
Full dual-ledger isolation, causal checks, production transport, and the complete framework.
Those are available under a paid source license.

Contact: jadeavsileywinditt@gmail.com

Authorship only. No commercial use of this taster without a license.
