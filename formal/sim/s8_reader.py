#!/usr/bin/env python3
"""Simulation 8, a forced-choice reader for the line-up's retellings.

The line-up part of s8_lineup_selection_cli.py measures the advantage through a coder, who
lists which versions of each condition a retelling still fits. This script adds a second,
independent measure on the SAME retellings: a blind reader who is shown a retelling and
four candidate sources and must say which one it descends from. It makes no retelling
itself. It reads llm/s8_lineup/retellings.jsonl, which exists only once the line-up has
run, and the line-up refuses to start until the coder pilot has passed; so this cannot run
ahead of that gate.

  line-ups  near   O, N1, N2, N3   (one condition replaced by a near version)
            far    O, F1, F2, F3   (one condition replaced by a far version)
            A retelling from O is read in both; one from N<k> or F<k> in its own.
  reader    one model call per retelling and line-up; the reply must be a bare label.
            Every reply is stored, usable or not. After two unusable replies the reading
            is recorded with no choice and scored as a uniform guess, so that readings do
            not drop out of the count where the reader balks.
  order     the true source's place among the four labels is balanced, not random: in
            each cell (arm, line-up, hop, source: 8 topics x 2 chains = 16 readings) it
            is under each label exactly four times. The other three are shuffled. The
            order shown is stored. A reader that falls back on one label therefore gets
            edge 0 in every full cell, not chance plus noise.
  stamps    readings go to readings_<stamp>.jsonl. The stamp hashes the system prompt,
            the layout of the user message, the labels, the line-ups, the ordering rule,
            the reader model as asked for, and the materials; changing any of them starts
            a new file. Each row carries the hash of the text it read (a reading of a text
            that has changed is made again), the time, and the CLI flags. The script
            refuses to read unless the CLI runs with no tools and no settings files.

The measure is the reader's EDGE over chance. With m candidates and a share `acc` of
correct choices, edge = (m * acc - 1) / (m - 1): 0 at chance, 1 when always right.
What it is and is not:
- If every candidate is the source of equally many readings in the set at hand (the
  tables say whether it is) and every reading yields a candidate, the edge equals the
  average over ordered pairs x != x' of candidates of
  P(reader says x | source x) - P(reader says x | source x'): the advantage, in the sense
  of Noisy.lean, of the test "the reader says x" (a randomised test, which is a mixture of
  tests that are sets of outcomes).
- So in expectation it is at most the average over those pairs of the best test's
  advantage, and at most the largest of them. It is NOT a lower bound for any particular
  pair, and the figure from a sample is an estimate, not a bound.
- Half the ordered pairs in a line-up are between two altered sources, which differ in two
  conditions, not one. The tables give the average over the pairs with O (one condition
  apart) and over the pairs between altered sources separately.
- A poor reader makes it small for reasons that have nothing to do with the chain.

The fit `share correct = 1/4 + 3/4 * a * c^hop` (binomial likelihood, all hops) describes
how one reader's average edge falls with depth. It is not an estimate of a per-hop
constant of the theorem: that is a worst case over pairs and tests, and an average of
geometric curves is not geometric. When `a` is near 0 the data say nothing about `c`.

Size, for the full line-up read at 8 hops: 2 arms x 8 topics x 2 chains x 8 hops x
(2 readings of O + 6 others) = 2,048 model calls.

    python3 s8_reader.py --dry-run    reads llm/s8_lineup_dryrun/, no model calls
    python3 s8_reader.py --limit 24   a first 24 readings, to look at before the rest
    python3 s8_reader.py              every reading still missing; asks first
    python3 s8_reader.py --analyze    only redo the analysis of what is on disk
"""
import argparse
import concurrent.futures as cf
import json
import os
import random
import sys
import time
from collections import defaultdict

import numpy as np

from s7_llm_chains_cli import HERE, OUT, append_jsonl, content_words, progress, stats
from s8_lineup_selection_cli import (STOP, StoppableCaller, end_with_newline, load_rows,
                                     model_name, retell_stamp, seeded, sha)
from s8_materials import materials_hash, near_kind, source_text

LINEUPS = {"near": ("O", "N1", "N2", "N3"), "far": ("O", "F1", "F2", "F3")}
LETTERS = "ABCD"
M = len(LETTERS)
JUDGE_HOPS = "1,2,3,4,6,8,12,16"
POSITION_RULE = "balanced over (topic, chain) within arm|line-up|hop|source, v1"

READER_SYSTEM = (
    "You are a reader in a retelling experiment. The user's message gives a retelling and "
    "four candidate sources labelled [A], [B], [C] and [D]. The retelling descends from "
    "exactly one of the four, through a chain of people each passing on what they were told. "
    "Details may have been lost or changed on the way, so the retelling need not match any "
    "candidate exactly. Decide which candidate it most probably descends from. You must "
    "choose one, even if nothing in the retelling separates the candidates.\n"
    "Reply with the single capital letter of your choice and nothing else."
)
PROMPT_FORMAT = 'Retelling:\n"""\n{retelling}\n"""\n\nCandidate sources:\n{candidates}'
CANDIDATE_FORMAT = "[{label}] {text}"


def reader_stamp(model):
    return sha(json.dumps([READER_SYSTEM, PROMPT_FORMAT, CANDIDATE_FORMAT, LETTERS, LINEUPS,
                           POSITION_RULE, model, materials_hash()], sort_keys=True))


def lineups_of(src):
    return [name for name, members in LINEUPS.items() if src in members]


def reading_key(row, lineup):
    return row["key"] + "|" + lineup


def shown_order(row, lineup):
    """The four candidates in the order shown. The true source's place is balanced over the
    16 (topic, chain) readings of its cell; the other three are shuffled from the key.
    Assumes topics 1..8 and chains 1..2; outside that it is still a valid order, only not
    balanced."""
    cell = f"{row['arm']}|{lineup}|{row['hop']}|{row['src']}"
    places = list(range(M)) * 4
    seeded("place|" + cell).shuffle(places)
    place = places[((row["topic"] - 1) * 2 + (row["chain"] - 1)) % len(places)]
    order = [s for s in LINEUPS[lineup] if s != row["src"]]
    seeded("rest|" + reading_key(row, lineup)).shuffle(order)
    order.insert(place, row["src"])
    return order


def prompt_for(row, order):
    return PROMPT_FORMAT.format(
        retelling=row["text"],
        candidates="\n".join(CANDIDATE_FORMAT.format(label=l, text=source_text(row["topic"], s))
                             for l, s in zip(LETTERS, order)))


def fake_reply(row, order, rk):
    """Dry run: the candidate sharing most content words with the retelling; ties at random."""
    have = set(content_words(row["text"]))
    score = [sum(w in have for w in set(content_words(source_text(row["topic"], s)))) for s in order]
    best = [i for i, x in enumerate(score) if x == max(score)]
    return LETTERS[seeded(rk + "|fake").choice(best)]


def parse_label(reply):
    """A bare label or nothing. "B", "b" and "B." are a label; "B, because ..." is not.
    Strict on purpose: every raw reply is stored, so a looser rule can be applied later
    without new calls, and a stricter one could not."""
    r = reply.strip().rstrip(".").strip().upper()
    return r if len(r) == 1 and r in LETTERS else None


def current(done, rk, row):
    """True if a reading of exactly this text is on file (with or without a choice)."""
    return rk in done and done[rk].get("text_hash") == sha(row["text"])


def read_one(caller, model, stamp, row, lineup, path, done):
    rk = reading_key(row, lineup)
    if current(done, rk, row) or STOP.is_set():
        return
    order = shown_order(row, lineup)
    replies, label = [], None
    for _ in range(2):
        if caller.dry_run:
            reply = fake_reply(row, order, rk)
        else:
            try:
                reply = caller.call(READER_SYSTEM, prompt_for(row, order), model)
            except RuntimeError as e:        # the call itself failed: leave it for the next run
                print(f"  reading {rk} failed: {e}", flush=True)
                return
        replies.append(reply)
        label = parse_label(reply)
        if label:
            break
    if not label:
        print(f"  reading {rk}: no bare label in {replies!r}; recorded without a choice", flush=True)
    out = {"key": rk, "retelling": row["key"], "arm": row["arm"], "topic": row["topic"],
           "src": row["src"], "chain": row["chain"], "hop": row["hop"], "lineup": lineup,
           "shown": order, "replies": replies, "attempts": len(replies),
           "choice": order[LETTERS.index(label)] if label else None,
           "text_hash": sha(row["text"]), "stamp": stamp, "model": model_name(caller, model),
           "flags": caller.flags, "at": time.strftime("%Y-%m-%d %H:%M:%S")}
    done[rk] = out
    append_jsonl(path, out)


# ----------------------------------------------------------------------------- analysis
def says(r, x):
    """Weight with which reading r counts as "the reader says x": a reading with no choice
    is a uniform guess."""
    return 1 / M if r["choice"] is None else float(r["choice"] == x)


def edge(rows):
    if not rows:
        return None
    acc = sum(says(r, r["src"]) for r in rows) / len(rows)
    return (M * acc - 1) / (M - 1)


def pair_advantage(rows, with_o):
    """Average over ordered pairs x != x' of P(says x | x) - P(says x | x'): over the six
    pairs that include O (one condition apart) or the six between altered sources (two
    apart)."""
    by = defaultdict(list)
    for r in rows:
        by[r["src"]].append(r)
    p = lambda x, given: sum(says(r, x) for r in by[given]) / len(by[given])
    vals = [p(x, x) - p(x, y) for x in by for y in by
            if x != y and (("O" in (x, y)) == with_o)]
    return sum(vals) / len(vals) if vals else None


def fit(rows):
    """Maximum-likelihood (a, c) for share correct = 1/4 + 3/4 * a * c^hop, binomial, over
    all hops on file; None with fewer than three hops. 0 <= a <= 1, 0.3 <= c <= 1.1."""
    by = defaultdict(list)
    for r in rows:
        by[r["hop"]].append(r)
    if len(by) < 3:
        return None
    h = np.array(sorted(by), dtype=float)
    n = np.array([len(by[x]) for x in sorted(by)], dtype=float)
    k = np.array([sum(says(r, r["src"]) for r in by[x]) for x in sorted(by)])

    def best(A, C):
        p = np.clip(1 / M + (1 - 1 / M) * A[:, None, None] * C[None, :, None] ** h[None, None, :],
                    1e-6, 1 - 1e-6)
        ll = (k * np.log(p) + (n - k) * np.log(1 - p)).sum(-1)
        i, j = np.unravel_index(np.argmax(ll), ll.shape)
        return float(A[i]), float(C[j])

    a, c = best(np.linspace(0, 1, 51), np.linspace(0.3, 1.1, 81))
    return best(np.clip(np.linspace(a - 0.02, a + 0.02, 41), 0, 1),
                np.clip(np.linspace(c - 0.01, c + 0.01, 41), 0.3, 1.1))


def boot(stat, rows, n=1000):
    """95% percentile interval, resampling topics; None with fewer than four topics."""
    by = defaultdict(list)
    for r in rows:
        by[r["topic"]].append(r)
    ts = sorted(by)
    if len(ts) < 4:
        return [None, None]
    rnd, vals = random.Random(8), []
    for _ in range(n):
        v = stat([r for t in (rnd.choice(ts) for _ in ts) for r in by[t]])
        if v is not None:
            vals.append(v)
    if len(vals) < n:                       # a statistic undefined on some resamples: no interval
        return [None, None]
    vals.sort()
    return [round(vals[int(0.025 * n)], 3), round(vals[int(0.975 * n) - 1], 3)]


def r3(x):
    return None if x is None else round(x, 3)


def share(rows, f):
    return r3(sum(bool(f(r)) for r in rows) / len(rows)) if rows else None


def balanced(rows):
    """True if every candidate of the line-up is the source of equally many readings."""
    n = defaultdict(int)
    for r in rows:
        n[r["src"]] += 1
    return len(n) == M and len(set(n.values())) == 1


def valid_readings(retellings, readings):
    """The readings whose text is still the retelling's text."""
    return [d for d in readings.values()
            if d["retelling"] in retellings and d["text_hash"] == sha(retellings[d["retelling"]]["text"])]


def analyze(run_dir, tag, model):
    stamp = reader_stamp(model)
    R = load_rows(os.path.join(run_dir, "retellings.jsonl"), stamp=retell_stamp())
    D = valid_readings(R, load_rows(os.path.join(run_dir, f"readings_{stamp}.jsonl"), stamp))
    res = {"retellings": len(R), "readings": len(D), "reader_stamp": stamp, "reader_model": model,
           "readings_without_a_choice": sum(d["choice"] is None for d in D),
           "readings_that_needed_a_second_reply": sum(d["attempts"] > 1 for d in D),
           "cli_flags_seen": sorted({json.dumps(d["flags"]) for d in D}),
           "note": "edge = (4 * share correct - 1) / 3, a reading without a choice counting as "
                   "a quarter correct; intervals are 95% percentile bootstrap intervals over "
                   "topics; 'balanced' says whether every candidate is the source of equally "
                   "many readings, without which the edge is not an average of advantages",
           "arms": {}}
    for arm in sorted({d["arm"] for d in D}):
        A = {}
        for name in LINEUPS:
            rows = [d for d in D if d["arm"] == arm and d["lineup"] == name]
            if not rows:
                continue
            L = {"by_hop": {}}
            for hop in sorted({d["hop"] for d in rows}):
                rs = [d for d in rows if d["hop"] == hop]
                alt = [d for d in rs if d["src"] != "O"]
                L["by_hop"][hop] = {
                    "readings": len(rs), "balanced": balanced(rs),
                    "without_a_choice": sum(d["choice"] is None for d in rs),
                    "correct": r3(sum(says(d, d["src"]) for d in rs) / len(rs)),
                    "edge": r3(edge(rs)), "edge_95pct": boot(edge, rs),
                    "advantage_pairs_with_O": r3(pair_advantage(rs, True)),
                    "advantage_pairs_between_altered": r3(pair_advantage(rs, False)),
                    # where the reader leans: the unaltered source, and the first label
                    "says_O_when_O": share([d for d in rs if d["src"] == "O"], lambda d: d["choice"] == "O"),
                    "says_O_when_altered": share(alt, lambda d: d["choice"] == "O"),
                    "says_another_altered_when_altered": share(
                        alt, lambda d: d["choice"] not in (None, "O", d["src"])),
                    "chose_the_first_shown": share(rs, lambda d: d["choice"] == d["shown"][0])}
            f = fit(rows)
            L["fit"] = None if f is None else {
                "a": r3(f[0]), "c_per_hop": r3(f[1]),
                "a_95pct": boot(lambda s: (v := fit(s)) and v[0], rows),
                "c_per_hop_95pct": boot(lambda s: (v := fit(s)) and v[1], rows)}
            if name == "near":
                L["correct_by_kind_of_near_version"] = {
                    kind: {"readings": len(rs), "correct": share(rs, lambda d: d["choice"] == d["src"])}
                    for kind in ("numeric", "categorical")
                    for rs in [[d for d in rows if d["src"] != "O"
                                and near_kind(d["topic"], int(d["src"][1]) - 1) == kind]]}
            last = max(L["by_hop"])
            same = tot = 0
            for d in rows:
                if d["hop"] == last and d["chain"] == 1:
                    other = [e for e in rows if e["hop"] == last and e["chain"] == 2
                             and e["topic"] == d["topic"] and e["src"] == d["src"]]
                    if other:
                        tot += 1
                        same += int(other[0]["choice"] == d["choice"])
            L["reruns_same_choice_at_last_hop"] = r3(same / tot) if tot else None
            A[name] = L
        # near against far share the O retellings, so compare them jointly, topic by topic
        both = [d for d in D if d["arm"] == arm]
        diff = lambda s: (None if None in (e := [edge([d for d in s if d["lineup"] == l]) for l in LINEUPS])
                          else e[1] - e[0])
        A["far_minus_near_by_hop"] = {
            hop: {"difference_in_edge": r3(diff(rs)), "difference_95pct": boot(diff, rs)}
            for hop in sorted({d["hop"] for d in both})
            for rs in [[d for d in both if d["hop"] == hop]]}
        res["arms"][arm] = A
    os.makedirs(OUT, exist_ok=True)
    json.dump(res, open(os.path.join(OUT, f"{tag}.json"), "w"), indent=1)

    g = lambda x: "-" if x is None else x
    span = lambda ci: "-" if ci[0] is None else f"{ci[0]} to {ci[1]}"
    lines = [f"retellings on file {res['retellings']}, readings {res['readings']} "
             f"(reader {model}, stamp {stamp}); without a choice {res['readings_without_a_choice']}, "
             f"needed a second reply {res['readings_that_needed_a_second_reply']}",
             "edge: 0 is chance, 1 is always right; intervals resample topics; bal: every candidate "
             "the source of equally many readings; adv O / alt: average advantage over pairs with O "
             "/ between altered sources"]
    for arm, A in res["arms"].items():
        for name in LINEUPS:
            if name not in A:
                continue
            L = A[name]
            lines.append(f"\n== {arm}, line-up {name}")
            lines.append("hop    n  bal  none  correct    edge  95%                adv O  adv alt    O|O  "
                         "O|altered  other|altered  first_shown")
            for hop, h in L["by_hop"].items():
                lines.append(f"{hop:>3} {h['readings']:>4}  {'yes' if h['balanced'] else ' no'} "
                             f"{h['without_a_choice']:>5} {g(h['correct']):>8} {g(h['edge']):>7}  "
                             f"{span(h['edge_95pct']):<18} {g(h['advantage_pairs_with_O']):>5} "
                             f"{g(h['advantage_pairs_between_altered']):>8} {g(h['says_O_when_O']):>6} "
                             f"{g(h['says_O_when_altered']):>10} {g(h['says_another_altered_when_altered']):>14} "
                             f"{g(h['chose_the_first_shown']):>12}")
            if L["fit"]:
                F = L["fit"]
                lines.append(f"fit, share correct = 1/4 + 3/4 * a * c^hop: a = {F['a']} ({span(F['a_95pct'])}), "
                             f"c = {F['c_per_hop']} ({span(F['c_per_hop_95pct'])})")
            if "correct_by_kind_of_near_version" in L:
                lines.append("correct, by kind of near version (all hops): " + ", ".join(
                    f"{k} {g(v['correct'])} of {v['readings']}"
                    for k, v in L["correct_by_kind_of_near_version"].items()))
            lines.append(f"reruns, same choice at the last hop: {g(L['reruns_same_choice_at_last_hop'])}")
        lines.append(f"\n{arm}, edge of far minus edge of near, by hop: " + "; ".join(
            f"{hop}: {g(v['difference_in_edge'])} ({span(v['difference_95pct'])})"
            for hop, v in A["far_minus_near_by_hop"].items()))
    summary = "\n".join(lines)
    open(os.path.join(OUT, f"{tag}_summary.txt"), "w").write(summary + "\n")

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        arms = list(res["arms"])
        if arms:
            fig, axes = plt.subplots(1, len(arms), figsize=(6.4 * len(arms), 4.6), squeeze=False)
            for ax, arm in zip(axes[0], arms):
                for name in LINEUPS:
                    if name not in res["arms"][arm]:
                        continue
                    L = res["arms"][arm][name]
                    hs = list(L["by_hop"])
                    ax.plot(hs, [L["by_hop"][h]["edge"] for h in hs], "o-", label=name)
                    lo = [L["by_hop"][h]["edge_95pct"][0] for h in hs]
                    hi = [L["by_hop"][h]["edge_95pct"][1] for h in hs]
                    if None not in lo:
                        ax.fill_between(hs, lo, hi, alpha=0.15)
                ax.axhline(0, color="grey", lw=0.8)
                ax.set_title(f"{arm}: a reader's edge over chance among four sources", fontsize=10)
                ax.set_xlabel("hops"); ax.set_ylim(-0.35, 1.05); ax.legend(fontsize=8, title="line-up")
            fig.suptitle("Simulation 8: forced-choice reader on the line-up's retellings")
            fig.tight_layout(); fig.savefig(os.path.join(OUT, f"{tag}.png"), dpi=110)
            plt.close(fig)
    except Exception as e:                               # noqa: BLE001
        print(f"(no figure: {e})")
    return summary


# ----------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run-dir", default=None, help="folder under llm/ holding retellings.jsonl "
                    "(default s8_lineup, or s8_lineup_dryrun with --dry-run)")
    ap.add_argument("--judge-hops", default=JUDGE_HOPS, help='hops to read, or "all"')
    ap.add_argument("--reader-model", default="sonnet")
    ap.add_argument("--workers", type=int, default=4, help="model calls in parallel")
    ap.add_argument("--limit", type=int, default=0, help="make at most this many readings")
    ap.add_argument("--dry-run", action="store_true", help="no model calls (fake reader)")
    ap.add_argument("--analyze", action="store_true", help="only analyse what is on disk")
    ap.add_argument("--yes", action="store_true", help="do not ask before starting")
    args = ap.parse_args()

    sub = args.run_dir or ("s8_lineup_dryrun" if args.dry_run else "s8_lineup")
    if args.dry_run != sub.endswith("_dryrun"):
        sys.exit("fake readers read only folders ending in _dryrun, and real ones never do")
    run_dir = os.path.join(HERE, "llm", sub)
    tag = "s8_reader" + ("" if sub == "s8_lineup" else "_" + sub.replace("s8_lineup_", ""))
    rpath = os.path.join(run_dir, "retellings.jsonl")
    if not os.path.exists(rpath):
        sys.exit(f"no retellings at {rpath}: run the line-up part of s8_lineup_selection_cli.py first")
    caller = StoppableCaller(args.dry_run)
    model = model_name(caller, args.reader_model)
    stamp = reader_stamp(model)

    if not args.analyze:
        R = load_rows(rpath, stamp=retell_stamp())
        hops = None if args.judge_hops == "all" else {int(h) for h in args.judge_hops.split(",")}
        dpath = os.path.join(run_dir, f"readings_{stamp}.jsonl")
        D = load_rows(dpath, stamp, strict=True)
        jobs = [(r, l) for r in sorted(R.values(), key=lambda r: r["key"])
                if hops is None or r["hop"] in hops for l in lineups_of(r["src"])]
        todo = [(r, l) for r, l in jobs if not current(D, reading_key(r, l), r)]
        seeded("order|" + stamp).shuffle(todo)               # so a --limit sample spans the design
        if args.limit:
            todo = todo[:args.limit]
        print(f"{len(R)} retellings with the current stamp; {len(jobs)} readings wanted, "
              f"{len(jobs) - sum(current(D, reading_key(r, l), r) for r, l in jobs)} missing, "
              f"{len(todo)} to make now (reader: {model}, stamp {stamp}, {args.workers} in parallel)")
        if todo and not args.dry_run:
            caller.probe(args.reader_model)
            if not {"--tools", "--setting-sources"} <= set(caller.flags or []):
                sys.exit(f"the CLI only answered with flags {caller.flags}: the reader would have "
                         "tools or the user's settings and memory. Not reading.")
            with open(os.path.join(run_dir, "reader_info.jsonl"), "a") as f:
                f.write(json.dumps({"started": time.strftime("%Y-%m-%d %H:%M:%S"),
                                    "reader_model": args.reader_model, "reader_stamp": stamp,
                                    "flags": caller.flags, "to_read": len(todo)}) + "\n")
            if not args.yes and input(f"Start {len(todo)} model calls? [y/N] ").strip().lower() != "y":
                sys.exit("stopped")
        if todo:
            end_with_newline(dpath)
            with cf.ThreadPoolExecutor(args.workers) as ex:
                futures = [ex.submit(read_one, caller, args.reader_model, stamp, r, l, dpath, D)
                           for r, l in todo]
                try:
                    progress("reading", futures)
                except KeyboardInterrupt:
                    STOP.set()
                    ex.shutdown(wait=False, cancel_futures=True)
                    print("stopping: calls already under way finish, nothing new starts; what was "
                          "read is on disk, and running again continues", flush=True)
            if stats["failed"]:
                print(f"{stats['failed']} calls failed after retries; run again to fill the gaps")
            print(f"model calls: {stats['calls']}; cost reported by the CLI: ${stats['cost']:.2f}")

    summary = analyze(run_dir, tag, model)
    print("\n" + summary)
    print(f"\nWritten: out/{tag}.json, out/{tag}_summary.txt, out/{tag}.png")


if __name__ == "__main__":
    main()
