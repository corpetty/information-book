#!/usr/bin/env python3
"""Simulation 8, check of the line-up analysis on fake data. No model calls.

Runs the line-up of s8_lineup_selection_cli.py many times with its fake reteller (each
condition dropped with probability DROP per hop, blurred with probability BLUR), one arm,
default size, and counts how often the analysis's intervals hold the known truth, how
often it detects the difference between the near and the far factor, and how often its
check for slowing decay fires although nothing slows.

    python3 s8_check_intervals.py --runs 100                       # truth 0.94 / 0.84
    python3 s8_check_intervals.py --runs 100 --drop 0.03 --blur 0.03   # truth 0.97 / 0.94
"""
import argparse
import contextlib
import io
import os
import shutil
import statistics
import tempfile
import types

import s8_lineup_selection_cli as s8
from s8_materials import SOURCES

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--runs", type=int, default=100)
ap.add_argument("--drop", type=float, default=0.06)
ap.add_argument("--blur", type=float, default=0.10)
ap.add_argument("--boot", type=int, default=400, help="bootstrap resamples per interval (the script uses 2000)")
ap.add_argument("--first", type=int, default=0, help="number of the first run, to split the work over processes")
a = ap.parse_args()

s8.DROP, s8.BLUR, s8.BOOT = a.drop, a.blur, a.boot
args = types.SimpleNamespace(hops=16, reteller_model="x", judge_model="x")
jhops = [int(h) for h in s8.JUDGE_HOPS.split(",")]
caller = types.SimpleNamespace(dry_run=True)
seeded = s8.seeded
far, near = 1 - a.drop, 1 - a.drop - a.blur
truth = {"far": far, "near": near, "far, pooled": far, "near, pooled": near, "far at hop 16": far ** 16,
         "near at hop 8": near ** 8, "far factor minus near factor": far - near,
         "far, late minus early": 0.0, "near, late minus early": 0.0}
rows = []
for it in range(a.first, a.first + a.runs):
    d = tempfile.mkdtemp(prefix="s8check_")
    s8.seeded = lambda key, it=it: seeded(f"{it}#{key}")          # another fake world each run
    R, J = {}, {}
    rp, jp = os.path.join(d, "retellings.jsonl"), os.path.join(d, f"judgments_{s8.coder_stamp()}.jsonl")
    for t in range(1, 9):
        for src in SOURCES:
            for c in (1, 2):
                s8.run_lineup_chain(caller, args, R, rp, s8.retell_stamp(), "careful10", t, src, c)
    for r in list(R.values()):
        if r["hop"] in jhops:
            s8.judge_lineup(caller, args, r, jp, J, s8.coder_stamp(), s8.unusable_path(jp), {})
    s8.seeded, s8.OUT = seeded, d
    with contextlib.redirect_stdout(io.StringIO()):
        res, _ = s8.analyze_lineup(d, "check", True)
    A = res["arms"]["careful10"]["advantage"]
    rows.append({**{k: A[k]["per_hop_factor"] for k in ("far", "near", "far, pooled", "near, pooled")},
                 "far at hop 16": A["far"]["by_hop"][16], "near at hop 8": A["near"]["by_hop"][8],
                 "far factor minus near factor": A["far_factor_minus_near_factor"],
                 "far, late minus early": A["far"]["late_factor_minus_early_factor"],
                 "near, late minus early": A["near"]["late_factor_minus_early_factor"]})
    shutil.rmtree(d)

print(f"{len(rows)} fake runs of one arm; drop {a.drop}, blur {a.blur}; {a.boot} resamples per interval")
print(f"{'':<30} {'truth':>7} {'mean':>7} {'sd':>7}  held the truth   excluded 0")
for k, t in truth.items():
    ok = [r[k] for r in rows if r[k]["value"] is not None and r[k]["ci95"][0] is not None]
    vals = [x["value"] for x in ok]
    held = sum(x["ci95"][0] <= t <= x["ci95"][1] for x in ok)
    excl = sum(x["ci95"][0] > 0 or x["ci95"][1] < 0 for x in ok)
    print(f"{k:<30} {t:>7.3f} {statistics.mean(vals):>7.3f} {statistics.pstdev(vals):>7.3f}  "
          f"{held:>4} of {len(ok):<4}    {excl:>4} of {len(ok)}")
