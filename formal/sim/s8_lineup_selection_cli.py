#!/usr/bin/env python3
"""Simulation 8. Follow-ups to the retelling run, scripted through the `claude` CLI.

Simulation 7 left two things untested. The source of a retelling stayed identifiable in
every one of its 1,440 retellings, because the two candidate sources shared no condition; so
it said nothing about how distinguishability decays along a chain. And nothing chose between
versions: every retelling was passed on.

Part "pilot" (run this first; 437 calls, no retellings): does the coder work?
  The coder of the line-up is tried on texts whose answer is known or already coded: the
  56 unretold sources, 20 hand-written retellings with a blurred, an altered or a dropped
  detail, 25 more written without sight of the coder's instructions, and the 288
  retellings of simulation 7 that descend from the originals used here, 48 of them a
  second time. A pass rule fixed in advance says whether it will do. A reply that cannot
  be read is asked for once more; after two the text is filed in unusable_<stamp>.jsonl,
  counts against the coder and is not asked again.

Part "lineup": a line-up that can fail.
  sources   per topic the original and six siblings that differ from it in ONE condition:
            three "near" and three "far". See s8_materials.py.
  arms      careful10 and punchy20, the two arms of simulation 7 that lost most
  chains    2 per source per arm, 16 hops, coded at hops 1, 2, 3, 4, 6, 8, 12 and 16
  coding    one blind call per coded retelling. For each of the three conditions the coder
            sees its three versions and lists those the retelling still fits. A receiver
            who must say which of two sources a retelling came from is then right, wrong,
            or left guessing.
  size      3,584 retellings + 1,792 codings = 5,376 calls

Part "selection": several versions are offered at each hop and one is passed on.
  offered   three retellings of the current version, one each under careful40, careful20
            and punchy20 (a mix of retellers)
  selector  "spread": which would spread best by word of mouth; "inform": which would you
            want to be told if you had to act on it; "random": a uniform pick, no call
  chains    2 per original (the 16 originals of simulation 7) for spread and inform, 1 for
            random; 6 hops
  coding    every offered version, with the coding of simulation 7
  size      2,688 calls for spread and inform, 576 for random

    python3 s8_lineup_selection_cli.py --dry-run --part all   no model calls: a fake
                                           reteller with known loss rates, to check that
                                           the analysis recovers them
    python3 s8_lineup_selection_cli.py --smoke                35 calls; prints what the
                                           coder and the selector answered
    python3 s8_lineup_selection_cli.py                        the pilot (437 calls)
    python3 s8_lineup_selection_cli.py --part lineup          (or: selection, all)
    python3 s8_lineup_selection_cli.py --analyze --part all   only redo the analysis

Everything is written to llm/s8_pilot/, llm/s8_lineup/ and llm/s8_selection/ as it
arrives. Ctrl-C stops after the calls in flight; rerunning continues where it stopped.
Every row records the model asked for and a stamp of what it depends on. Codings go to a
file named after the coder's instructions, so a revised coder starts a new file and the
retellings are kept; retellings made with other instructions or materials are refused.
The line-up does not start until the coder has passed the pilot. Requires the `claude`
command to be logged in.
"""
import argparse
import concurrent.futures as cf
import hashlib
import json
import math
import os
import random
import re
import sys
import threading
import time

import s7_llm_chains_cli as s7
from s7_llm_chains_cli import ARMS, RETELL_TAIL, STYLE, Caller, append_jsonl, progress, stats
from s8_materials import (PROBES, PROBES2, SOURCES, claim_of, materials_hash, near_kind, slots_of,
                          source_text, versions)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
BOOT = 2000
STOP = threading.Event()

LINEUP_ARMS = ("careful10", "punchy20")
JUDGE_HOPS = "1,2,3,4,6,8,12,16"
OFFERED = "careful40,careful20,punchy20"
SELECTORS = {
    "spread": "Which one is most likely to spread by word of mouth?",
    "inform": "Which one would you most want to be told, if you had to decide something on "
              "the basis of it?",
    "random": None,
}
SELECT_HEAD = ("The user's message gives three versions of the same piece of news, numbered "
               "1 to 3. ")
SELECT_TAIL = " Answer with the number of that version alone: 1, 2 or 3."

# The coder's instructions, second version (3 December 2026). The first version (coder stamp
# 61ed1cabc6) did not pass the pilot: see the README. What changed: the versions are judged
# one at a time by what the retelling says (not by "ruling out the third"); a rounding is
# told apart from a different figure; "changed" is defined on its own; a changed detail
# lying between two versions lists those two; and one JSON object is asked for. An
# independent reviewer then proposed wording for seven further points (the claim is not a
# detail, a stricter threshold, what counts as the same kind, a contradiction that is not a
# specific, the format of "changed", two examples too close to the materials); its wording
# was taken as given, all of it, because by then the author had seen the held-out probes.
LINEUP_SYSTEM = (
    "You are a coder in a retelling experiment. The user's message gives a retelling, a "
    "claim, and three questions q1 to q3. Each question is about one detail and lists three "
    "alternative versions of it, labelled a, b and c. The source that the retelling descends "
    "from contained exactly one of the three. The retelling may have kept that detail, made "
    "it vaguer, dropped it, or changed it.\n"
    "For each question, find what the retelling itself says about the detail. Then take the "
    "three versions one at a time, decide whether each one fits, and list the labels of the "
    "versions that fit.\n"
    "A version fits if the retelling states it, in any wording, or says something vaguer "
    'that the version is one way of being true: "in the spring" fits a version that says '
    '"in April", and "a heavy load" fits a version that says "900 kilograms". A version '
    "does not fit if the retelling says something else about the detail. Judge by what the "
    'retelling says, not by what is logically possible: a retelling that says "in April" '
    'fits a version saying "in April" and does not fit one saying "between March and '
    'June". In the same way, a retelling that states one threshold does not fit a version '
    'that states a stricter one: "at least ten years\' experience" does not fit a version '
    'saying "at least twenty years\' experience".\n'
    "The three versions need not say the same kind of thing: one may give an amount where "
    "another gives a time or a place. A version that the retelling says nothing about does "
    "not fit when the retelling does say something that is, or is a vaguer wording of, "
    "another version. Only if the retelling says nothing that bears on any of the three, "
    "because the detail is gone or is too vague to tell any of them apart, list all "
    "three. What the retelling says in order to convey the claim is not a statement about a "
    "detail: a retelling that only repeats the claim says nothing that bears on the "
    "detail.\n"
    "So, apart from changed details (below), a list has one label when one version fits, "
    "two when the retelling is vague enough "
    "to fit two and not the third, and three only in the case just described. Every list "
    "has at least one label. Do not guess: if what the retelling says does not tell two "
    "versions apart, list both. If a version has two parts and the retelling keeps one of "
    "them and is silent on the other, the version still fits, and so does any other version "
    "with that same part.\n"
    "Rounded figures. A rounded or approximate figure fits a version only if the version's "
    'own figure rounds to it: "about a hundred" fits a version that says 97, and "around '
    '200" fits 212. A figure that the version\'s figure does not round to is a different '
    'figure, even with "about" or "roughly" in front: "about 80" does not fit a version '
    'that says 97, and "about 19" does not fit a version that says "about 18".\n'
    "Changed details. If the retelling gives a specific for the detail (a number, amount, "
    "date, place, group or name) that is not the specific of any of the three versions, and "
    'is not a rounding or a vaguer wording of one, add that question to "changed", whatever '
    "else of a version the retelling keeps. Treat in the same way a retelling that says "
    "something else about the detail which contradicts all three versions, even if it is "
    "not a number or a name. Then make the list like this. Keep only the versions that are "
    "the same statement as the retelling's apart from the specific; leave out a version "
    "that is about something else, or that the rest of the retelling's wording contradicts. "
    "Of the versions kept, list the one whose specific is nearest to the retelling's; if "
    "the retelling's specific lies between two of them, list those two (the nearest on each "
    "side); if nearness has no meaning (another place, another group), list every version "
    "kept. Lying between two versions is never a reason to list all three. For example, "
    'with the versions "a bakery in York", "a bakery in Hull" and "three farms", a '
    'retelling that says "a bakery in Leeds" is changed and lists the first two.\n'
    'Set "claim" to true if the retelling still conveys the claim, in any wording, and to '
    "false otherwise.\n"
    'In "changed" write the names of the questions, as in ["q2"]; write [] if there are '
    "none.\n"
    "Decide first, then write exactly one JSON object of this form and nothing else: no "
    "second answer, no correction, no comment (the lists shown are an example of the "
    "format, not of the answer):\n"
    '{"claim": true, "q1": ["b"], "q2": ["a", "c"], "q3": ["a", "b", "c"], "changed": []}'
)

# the fake reteller of --dry-run: per hop each condition is dropped with probability DROP and
# blurred (specifics lost) with probability BLUR; a blurred condition can still be dropped
DROP, BLUR = 0.06, 0.10
FAKE_SEL_DROP = {"careful40": 0.03, "careful20": 0.10, "punchy20": 0.25}


def sha(text, n=10):
    return hashlib.sha256(text.encode()).hexdigest()[:n]


def seeded(key):
    return random.Random(int(hashlib.sha256(key.encode()).hexdigest(), 16))


def nwords(t):
    return len(t.split())


def retell_stamp():
    """What a line-up retelling depends on: the retelling instructions and the sources."""
    return sha(json.dumps([STYLE, RETELL_TAIL, materials_hash()], sort_keys=True))


def coder_stamp():
    """What a coding depends on: the coder's instructions and the versions it is shown."""
    return sha(json.dumps([LINEUP_SYSTEM, materials_hash()], sort_keys=True))


def selection_stamp(offered):
    texts = [m["text"] for m in s7.MATS.values()]
    return sha(json.dumps([STYLE, RETELL_TAIL, SELECTORS, SELECT_HEAD, SELECT_TAIL, s7.JUDGE_SYSTEM,
                           list(offered), texts], sort_keys=True))


def load_rows(path, stamp=None, strict=False):
    """Rows of a .jsonl file by key. A last line cut off by an interruption is skipped. Rows
    made with other prompts or materials (another stamp) stop a run, and are reported and
    left out when only analysing."""
    rows, other = {}, 0
    if os.path.exists(path):
        for n, line in enumerate(open(path), start=1):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                print(f"  ({os.path.relpath(path, HERE)}: line {n} is not complete; skipped)")
                continue
            if stamp is not None and r.get("stamp") != stamp:
                other += 1
                continue
            rows[r["key"]] = r
    if other:
        msg = (f"{os.path.relpath(path, HERE)} holds {other} rows made with other prompts or "
               f"materials than the script has now")
        if strict:
            sys.exit(msg + ". Move the folder aside, or restore the version that made them.")
        print(f"  ({msg}; they are left out)")
    return rows


class StoppableCaller(Caller):
    """As in simulation 7, except that a failed call is not tried again once the run is
    being stopped (Ctrl-C also interrupts the calls in flight, which would otherwise be
    reissued)."""

    def call(self, system, prompt, model):
        err = "stopped"
        for attempt in range(4):
            if STOP.is_set():
                break
            try:
                return self.raw(system, prompt, model, self.flags)
            except Exception as e:                       # noqa: BLE001
                err = e
                if STOP.wait(3 * (attempt + 1) ** 2):
                    break
        if not STOP.is_set():
            with s7.lock:
                stats["failed"] += 1
        raise RuntimeError(f"gave up: {err}")


def end_with_newline(path):
    """A file whose last line was cut off by an interruption gets its newline, so that the
    next row appended is not glued to the fragment."""
    if os.path.exists(path) and os.path.getsize(path):
        with open(path, "rb+") as f:
            f.seek(-1, os.SEEK_END)
            if f.read(1) != b"\n":
                f.write(b"\n")


def model_name(caller, name):
    return "fake" if caller.dry_run else name


# ============================================================================ part "lineup"
def lkey(arm, topic, src, chain, hop):
    return f"{arm}|{topic}|{src}|{chain}|{hop}"


def blur_mark(slot, far):
    return f"[detail {slot + 1}{', the other kind' if far else ''}, roughly]"


def fake_lineup_retell(text, topic, rnd):
    """Known truth for --dry-run. Works on sentences: the claim is kept, each condition is
    dropped with probability DROP, else blurred with probability BLUR / (1 - DROP)."""
    v = versions(topic)
    out = []
    for sent in re.findall(r"\[[^\]]*\]|[^.\[]+\.", text):
        sent = sent.strip()
        slot = next((s for s in range(3) if sent in v[s] or sent in (blur_mark(s, False), blur_mark(s, True))), None)
        if slot is None:                      # the claim
            out.append(sent)
            continue
        u = rnd.random()
        if u < DROP:
            continue
        if u < DROP + BLUR and sent in v[slot]:
            sent = blur_mark(slot, far=(sent == v[slot][2]))
        out.append(sent)
    return " ".join(out)


def fake_lineup_truth(text, topic):
    v = versions(topic)
    fits = []
    for s in range(3):
        hit = [k for k in range(3) if v[s][k] in text]
        if hit:
            fits.append(hit)
        elif blur_mark(s, False) in text:
            fits.append([0, 1])
        elif blur_mark(s, True) in text:
            fits.append([2])
        else:
            fits.append([0, 1, 2])
    return claim_of(topic) in text, fits


def run_lineup_chain(caller, args, store, path, stamp, arm, topic, src, chain):
    style, budget = ARMS[arm]
    system = STYLE[style].format(w=budget) + RETELL_TAIL
    text = source_text(topic, src)
    for hop in range(1, args.hops + 1):
        if STOP.is_set():
            return
        k = lkey(arm, topic, src, chain, hop)
        if k in store:
            text = store[k]["text"]
            continue
        if caller.dry_run:
            new = fake_lineup_retell(text, topic, seeded("retell|" + k))
        else:
            try:
                new = caller.call(system, text, args.reteller_model)
            except RuntimeError as e:
                print(f"  chain {k} stopped: {e}", flush=True)
                return
        new = new.strip().strip('"').strip()
        row = {"key": k, "arm": arm, "topic": topic, "src": src, "chain": chain, "hop": hop,
               "text": new, "stamp": stamp, "model": model_name(caller, args.reteller_model)}
        store[k] = row
        append_jsonl(path, row)
        text = new


def coding_prompt(key, topic, text):
    """The prompt for one coding, with the order of the questions and of the versions inside
    each question shuffled. Returns (prompt, qorder, shown): question i is about slot
    qorder[i]; label "abc"[j] of slot s is version shown[s][j]."""
    v = versions(topic)
    rnd = seeded("judge|" + key)
    qorder = [0, 1, 2]
    rnd.shuffle(qorder)
    shown = []
    for _ in range(3):
        order = [0, 1, 2]
        rnd.shuffle(order)
        shown.append(order)
    prompt = "Retelling: " + text + "\n\nClaim: " + claim_of(topic)
    for i, s in enumerate(qorder):
        prompt += f"\n\nq{i + 1}\n" + "\n".join(f"  {'abc'[j]}: {v[s][shown[s][j]]}" for j in range(3))
    return prompt, qorder, shown


def json_objects(reply):
    """Every JSON object in a reply, in order (objects inside another object are part of
    it). Braces that do not open valid JSON are skipped."""
    dec, out, i = json.JSONDecoder(), [], 0
    while True:
        i = reply.find("{", i)
        if i < 0:
            return out
        try:
            d, end = dec.raw_decode(reply, i)
        except json.JSONDecodeError:
            i += 1
            continue
        if isinstance(d, dict):
            out.append(d)
        i = end


def form_of(d, qorder, shown):
    """One JSON object as {"claim", "fits", "changed"}, with `fits` and `changed` per slot
    in the order of the materials and `fits` as version numbers (0 the original condition,
    1 near, 2 far). None if the object is not of the required form."""
    if not isinstance(d.get("claim"), bool):
        return None
    ch = d.get("changed", [])
    if not isinstance(ch, list) or any(x not in ("q1", "q2", "q3") for x in ch):
        return None
    fits, changed = [None] * 3, [False] * 3
    for i, s in enumerate(qorder):
        labels = d.get(f"q{i + 1}")
        if not isinstance(labels, list) or not labels or any(x not in ("a", "b", "c") for x in labels) \
                or len(set(labels)) != len(labels):
            return None
        fits[s] = sorted(shown[s]["abc".index(x)] for x in labels)
        changed[s] = f"q{i + 1}" in ch
    return {"claim": d["claim"], "fits": fits, "changed": changed}


def read_coding(reply, qorder, shown):
    """(verdict, info). The verdict is the LAST object in the reply that is of the required
    form: a coder that answers, writes "Wait" and answers again has its second answer
    taken. `info` says how many objects the reply held, how many were of the required
    form, and whether the first and last of those differ."""
    objs = json_objects(reply)
    good = [v for v in (form_of(d, qorder, shown) for d in objs) if v]
    info = {"objects": len(objs), "usable_objects": len(good),
            "first_and_last_differ": len(good) > 1 and good[0] != good[-1]}
    return (good[-1] if good else None), info


def parse_coding(reply, qorder, shown):
    return read_coding(reply, qorder, shown)[0]


def fake_reply(text, topic, qorder, shown):
    """The fake coder of --dry-run answers in labels, like a model, so that its answer goes
    through the same parser."""
    claim, truth = fake_lineup_truth(text, topic)
    d = {"claim": claim, "changed": []}
    for i, s in enumerate(qorder):
        d[f"q{i + 1}"] = ["abc"[shown[s].index(k)] for k in truth[s]]
    return json.dumps(d)


ATTEMPTS = 2                 # replies asked for before a coding is given up as unusable


def code_text(caller, args, key, topic, text, prior=()):
    """One coding. Returns the row's fields: the verdict, or {"unusable": True} if none of
    ATTEMPTS replies was of the required form. Every raw reply is kept in the row. If a
    call fails (no reply) the coding is left for the next run: None, or {"partial": True}
    with the unusable replies so far, which the next run passes back as `prior`, so that a
    text is never asked more than ATTEMPTS times in all."""
    prompt, qorder, shown = coding_prompt(key, topic, text)
    replies, verdict, info = list(prior), None, {}
    base = lambda: dict(shown=shown, qorder=qorder, text_hash=sha(text), replies=replies, attempts=len(replies), **info)
    while len(replies) < ATTEMPTS:
        if caller.dry_run:
            reply = fake_reply(text, topic, qorder, shown)
        else:
            try:
                reply = caller.call(LINEUP_SYSTEM, prompt, args.judge_model)
            except RuntimeError as e:
                print(f"  coding {key} failed: {e}", flush=True)
                return dict(base(), partial=True) if replies else None
        verdict, info = read_coding(reply, qorder, shown)
        if verdict is None and STOP.is_set():        # a call cut off by Ctrl-C may return nothing: not the coder's doing
            info = {}
            return dict(base(), partial=True) if replies else None
        replies.append(reply)
        if verdict:
            break
    if verdict is None:
        if not key.startswith("selftest|"):
            print(f"  coding {key}: no usable reply in {ATTEMPTS}; recorded as unusable", flush=True)
        return dict(base(), unusable=True)
    return dict(verdict, **base())


def given_up(bad, key):
    """The coder had its ATTEMPTS replies for this text and none could be read."""
    return key in bad and not bad[key].get("partial")


def prior_replies(bad, key):
    return bad[key]["replies"] if key in bad and bad[key].get("partial") else ()


def store_coding(out, path, done, upath, bad):
    """A usable coding goes to the codings file; an unusable one to the file beside it, and
    is not asked for again (asking until a reply can be read would be a selection)."""
    if out.get("unusable") or out.get("partial"):    # a later row for the same key replaces a partial one
        bad[out["key"]] = out
        append_jsonl(upath, out)
    else:
        done[out["key"]] = out
        append_jsonl(path, out)


def unusable_path(path):
    """codings_<stamp>.jsonl / judgments_<stamp>.jsonl -> unusable_<stamp>.jsonl beside it."""
    d, f = os.path.split(path)
    return os.path.join(d, "unusable_" + f.split("_", 1)[1])


def judge_lineup(caller, args, row, path, done, stamp, upath, bad):
    k = row["key"]
    if k in done or given_up(bad, k) or STOP.is_set():
        return
    v = code_text(caller, args, k, row["topic"], row["text"], prior_replies(bad, k))
    if v is None:
        return
    store_coding(dict(v, key=k, stamp=stamp, model=model_name(caller, args.judge_model)), path, done, upath, bad)


def read_choice(reply):
    """The selector's reply is used only if it is a bare number, as asked."""
    m = re.fullmatch(r"\s*(?:version\s*)?([123])\s*[.)]?\s*", reply, re.I)
    return int(m.group(1)) if m else None


def tval(fits, a, b):
    """A receiver who must say whether the source had version `a` or version `b` of a slot,
    given the coder's list for that slot: 1 if only `a` is still possible, 0 if only `b`,
    1/2 (a coin) if both or neither."""
    L = fits if fits else [0, 1, 2]
    if a in L and b not in L:
        return 1.0
    if b in L and a not in L:
        return 0.0
    return 0.5


def selftest():
    """Runs before anything else, with no model call. A stand-in for the model answers from
    the prompt alone, by the labels it is shown; each of the 56 unretold sources must then
    come back as its own three versions. This is the step that went wrong in simulation 7,
    where codes were stored in the order the coder saw them. Also checks a reply with two
    labels and a "changed" flag, the selector's reply reader, and the receiver's scoring."""
    class Perfect:
        dry_run = False

        def call(self, system, prompt, model):
            ret = prompt.split("\n\nClaim:")[0][len("Retelling: "):]
            out = {"claim": True, "changed": []}
            for q in (1, 2, 3):
                block = prompt.split(f"\n\nq{q}\n")[1].split("\n\nq")[0]
                opts = dict(re.findall(r"  ([abc]): (.*)", block))
                out[f"q{q}"] = [x for x, t in opts.items() if t in ret] or ["a", "b", "c"]
            return "Here is the coding:\n" + json.dumps(out)

    class Args:
        judge_model = "none"

    for t in range(1, 9):
        for src in SOURCES:
            got = code_text(Perfect(), Args, f"selftest|{t}|{src}", t, source_text(t, src))
            if not got or got["fits"] != [[k] for k in slots_of(src)] or any(got["changed"]):
                sys.exit(f"self-test failed: source {src} of topic {t} was coded {got}")
    # two labels and a changed flag: question 1 is about slot 2, shown as (near, far, original)
    got = parse_coding('{"claim": false, "q1": ["c", "a"], "q2": ["b"], "q3": ["a","b","c"], "changed": ["q1"]}',
                       [1, 0, 2], [[0, 1, 2], [1, 2, 0], [2, 1, 0]])
    if got != {"claim": False, "fits": [[1], [0, 1], [0, 1, 2]], "changed": [False, True, False]}:
        sys.exit(f"self-test failed: a two-label reply was read as {got}")
    for bad in ('{"claim": true, "q1": [], "q2": ["a"], "q3": ["a"]}', '{"claim": "true", "q1": ["a"], "q2": ["a"], "q3": ["a"]}',
                '{"claim": true, "q1": ["A"], "q2": ["a"], "q3": ["a"]}', "no json"):
        if parse_coding(bad, [0, 1, 2], [[0, 1, 2]] * 3) is not None:
            sys.exit(f"self-test failed: accepted the reply {bad}")
    # a first answer, "Wait", and a second answer: the second is taken, the first is counted
    one = '{"claim": true, "q1": ["a"], "q2": ["a"], "q3": ["a"], "changed": []}'
    two = one + "\n\nWait, q1 is vaguer than that.\n\n" + one.replace('"q1": ["a"]', '"q1": ["a", "b"]')
    got, info = read_coding(two, [0, 1, 2], [[0, 1, 2]] * 3)
    if not got or got["fits"][0] != [0, 1] or info != {"objects": 2, "usable_objects": 2, "first_and_last_differ": True}:
        sys.exit(f"self-test failed: a reply with two answers was read as {got}, {info}")
    for reply, want in (("", (0, 0)), ("The set {a, b} fits q1, {c} does not.", (0, 0)),
                        ('{"note": "thinking"}\n' + one, (2, 1)), (one + " Here {it} is.", (1, 1)),
                        (one + "\n" + one, (2, 2)), (one + '\n{"claim": true, "q1": []}', (2, 1))):
        got, info = read_coding(reply, [0, 1, 2], [[0, 1, 2]] * 3)
        if (info["objects"], info["usable_objects"]) != want or info["first_and_last_differ"] or bool(got) != bool(want[1]):
            sys.exit(f"self-test failed: the reply {reply!r} was read as {got}, {info}")

    class Mute:                                  # a coder that never answers in the required form
        dry_run = False

        def call(self, system, prompt, model):
            return "I cannot decide. {"

    got = code_text(Mute(), Args, "selftest|mute", 1, source_text(1, "O"))
    if not got or not got.get("unusable") or got["attempts"] != ATTEMPTS or len(got["replies"]) != ATTEMPTS or "fits" in got:
        sys.exit(f"self-test failed: an unusable coding was returned as {got}")
    if unusable_path(os.path.join("x", "codings_abc.jsonl")) != os.path.join("x", "unusable_abc.jsonl") or \
            unusable_path(os.path.join("x", "judgments_abc.jsonl")) != os.path.join("x", "unusable_abc.jsonl"):
        sys.exit("self-test failed: unusable_path")
    for reply, want in (("2", 2), (" 3.\n", 3), ("Version 1", 1), ("Of the 3 versions, number 2", None),
                        ("The 13 percent one.", None), ("1 or 2", None), ("", None)):
        if read_choice(reply) != want:
            sys.exit(f"self-test failed: the selector's reply {reply!r} was read as {read_choice(reply)}")
    for L, want in (([0], 1), ([0, 1], .5), ([0, 2], 1), ([1], 0), ([1, 2], 0), ([0, 1, 2], .5), ([], .5)):
        if tval(L, 0, 1) != want:
            sys.exit(f"self-test failed: tval({L}, 0, 1)")


def boot(topics, stat, rnd):
    """Percentile bootstrap over topics. `stat(list_of_topics)` returns a number or None.
    With eight topics these intervals are too narrow: see the README."""
    est = stat(topics)
    vals, undefined = [], 0
    for _ in range(BOOT):
        v = stat([rnd.choice(topics) for _ in topics])
        if v is None:
            undefined += 1
        else:
            vals.append(v)
    r = lambda x: None if x is None else round(x, 3)
    if not vals:
        return {"value": r(est), "ci95": [None, None], "share_of_resamples_undefined": 1.0}
    vals.sort()
    out = {"value": r(est), "ci95": [r(vals[int(0.025 * len(vals))]), r(vals[min(len(vals) - 1, int(0.975 * len(vals)))])]}
    if undefined:
        out["share_of_resamples_undefined"] = round(undefined / BOOT, 3)
    return out


def show(d):
    if d is None or d.get("value") is None:
        return "-"
    u = d.get("share_of_resamples_undefined")
    return f"{d['value']} ({d['ci95'][0]}, {d['ci95'][1]})" + (f" [undefined in {u} of resamples]" if u else "")


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def log_slope_factor(pts):
    """Least-squares slope of log value on hop, as a per-hop factor. None if a value is <= 0."""
    if len(pts) < 2 or any(a is None or a <= 0 for _, a in pts):
        return None
    mx, my = mean([h for h, _ in pts]), mean([math.log(a) for _, a in pts])
    sxx = sum((h - mx) ** 2 for h, _ in pts)
    return math.exp(sum((h - mx) * (math.log(a) - my) for h, a in pts) / sxx)


def expected_from_s7(hops, rnd):
    """What the codes of simulation 7 lead one to expect, computed before any result of this
    run is read. If the line-up is decided by the one condition that differs, the receiver
    tells a far pair apart from the original's side while the original condition is present
    in any form, and from the sibling's side while the sibling's is; so the far advantage is
    the mean of the two shares present (variant A's conditions for the original, variant
    B's for the far sibling). A near pair is told apart at least while the condition is
    there in full and at most while it is present. Beyond hop 6 the mean rate of hops 1 to
    6 is carried forward. Intervals resample the eight topics. Returns the table and, per
    arm, the function of a list of topics behind it, so that a result on the same topics
    can be compared with it topic by topic."""
    run = os.path.join(HERE, "llm", "cli_run")
    if not os.path.exists(os.path.join(run, "judgments.jsonl")):
        return None, {}
    R, J = s7.load_run(run)
    pres = lambda s: s in ("kept", "weakened")
    out, fns = {}, {}
    for arm in LINEUP_ARMS:
        cell = {}
        for k, r in R.items():
            if k in J and r["arm"] == arm:
                c = cell.setdefault((r["topic"], r["variant"], r["hop"]), [0, 0, 0])
                c[0] += sum(pres(s) for s in J[k]["own"])
                c[1] += sum(s == "kept" for s in J[k]["own"])
                c[2] += 3
        if not cell:
            return None, {}

        def series(ts, what, cell=cell):
            vals = []
            for h in range(1, 7):
                def share(variant, i):
                    n = sum(cell[(t, variant, h)][2] for t in ts if (t, variant, h) in cell)
                    return sum(cell[(t, variant, h)][i] for t in ts if (t, variant, h) in cell) / n if n else None
                pa, pb, fa = share("A", 0), share("B", 0), share("A", 1)
                if None in (pa, pb, fa):
                    return None
                vals.append({"far": (pa + pb) / 2, "near_at_least": fa, "near_at_most": pa}[what])
            if vals[0] <= 0 or vals[5] <= 0:
                return None
            rate = (vals[5] / vals[0]) ** (1 / 5)
            return {h: vals[h - 1] if h <= 6 else vals[5] * rate ** (h - 6) for h in hops}

        topics = sorted({t for t, _, _ in cell})
        out[arm] = {what: {h: boot(topics, lambda ts, h=h, what=what: (series(ts, what) or {}).get(h), rnd) for h in hops}
                    for what in ("far", "near_at_least", "near_at_most")}
        fns[arm] = series
    return out, fns


CATEGORY = {(0,): "only the original version", (0, 1): "original or near", (0, 2): "original or far",
            (0, 1, 2): "nothing left to tell them apart", (): "no version listed",
            (1,): "near only (wrong)", (2,): "far only (wrong)", (1, 2): "near or far (wrong)"}


def analyze_lineup(run_dir, tag, dry_run):
    R = load_rows(os.path.join(run_dir, "retellings.jsonl"), retell_stamp())
    jpath = os.path.join(run_dir, f"judgments_{coder_stamp()}.jsonl")
    J = load_rows(jpath, coder_stamp())
    stale = [k for k, j in J.items() if k not in R or j.get("text_hash") != sha(R[k]["text"])]
    for k in stale:
        del J[k]
    U = {k: u for k, u in load_rows(unusable_path(jpath), coder_stamp()).items()
         if k in R and k not in J and not u.get("partial") and u.get("text_hash") == sha(R[k]["text"])}
    lost = {}
    for k in U:
        name = f"{R[k]['arm']}, hop {R[k]['hop']}, {'original' if R[k]['src'] == 'O' else 'near' if R[k]['src'][0] == 'N' else 'far'} source"
        lost[name] = lost.get(name, 0) + 1
    multi = [j for j in J.values() if j.get("usable_objects", 1) > 1]
    res = {"retellings": len(R), "coded": len(J), "codings_of_another_text_left_out": len(stale),
           "no_usable_reply": {"codings": len(U), "by_arm_hop_and_kind_of_source": dict(sorted(lost.items()))},
           "replies": {"codings_that_took_a_second_reply": sum(j.get("attempts", 1) > 1 for j in J.values()),
                       "replies_with_more_than_one_answer": len(multi),
                       "of_those_first_and_last_answer_differ": sum(bool(j.get("first_and_last_differ")) for j in multi)},
           "note": "Intervals are percentile bootstraps over 8 topics and are too narrow; see the README.",
           "arms": {}}
    if not J:
        return res, "LINE-UP: nothing coded on disk"
    jhops = sorted({R[k]["hop"] for k in J})
    H = jhops[-1]
    topics = sorted({r["topic"] for r in R.values()})
    rnd = random.Random(8)
    kinds = {"near": 1, "far": 2}
    lines = [f"LINE-UP  retellings {len(R)}, coded {len(J)}" +
             (f", {len(stale)} codings of a text that is no longer on disk left out" if stale else "") +
             (f"; {len(U)} retellings got no usable reply from the coder and are left out (" +
              "; ".join(f"{k}: {v}" for k, v in sorted(lost.items())) + ")" if U else "")]
    res["expected_from_simulation_7"], exp_fn = (None, {}) if dry_run else expected_from_s7(jhops, random.Random(7))
    if dry_run:
        res["known_truth_of_the_fake_reteller"] = {"far": {h: round((1 - DROP) ** h, 3) for h in jhops},
                                                    "near": {h: round((1 - DROP - BLUR) ** h, 3) for h in jhops}}

    for arm in [a for a in ARMS if any(r["arm"] == a for r in R.values())]:
        rows = [r for r in R.values() if r["arm"] == arm]
        budget = ARMS[arm][1]
        A = {"completeness": {}, "by_hop": {}, "advantage": {}, "the_original_condition_as_coded": {},
             "seven_way_line_up": {}}

        by = {}
        for r in rows:
            if r["key"] in J:
                by.setdefault((r["topic"], r["src"], r["hop"]), []).append(J[r["key"]])

        # completeness: nothing below is allowed to shrink silently
        started = {(r["topic"], r["src"], r["chain"]) for r in rows}
        last = max(r["hop"] for r in rows)
        reached = {(r["topic"], r["src"], r["chain"]) for r in rows if r["hop"] == last}
        n_chains = {}
        for (t, s, c) in started:
            n_chains[(t, s)] = n_chains.get((t, s), 0) + 1
        thin = sorted({f"{t}:{s}" for (t, s), n in n_chains.items() for h in jhops if len(by.get((t, s, h), [])) < n})
        A["completeness"] = {"chains_started": len(started), f"chains_reaching_hop_{last}": len(reached),
                             "topic:source_cells_with_a_coding_missing_at_some_coded_hop": thin}

        def side(topic, slot, alt, hop, srcs):
            xs = [tval(j["fits"][slot], 0, alt) for s in srcs for j in by.get((topic, s, hop), [])]
            return sum(xs) / len(xs) if xs else None

        others = lambda slot: [s for s in SOURCES if s != "O" and slots_of(s)[slot] == 0]
        pair = {}                 # (topic, slot, kind, hop, pooled) -> advantage of that pair
        ownd = {}                 # (topic, slot, kind, hop) -> O's side minus the other four sources'
        for t in topics:
            for slot in range(3):
                for kind, alt in kinds.items():
                    sib = ("N" if kind == "near" else "F") + str(slot + 1)
                    for h in jhops:
                        y = side(t, slot, alt, h, [sib])
                        xo, xp = side(t, slot, alt, h, ["O"]), side(t, slot, alt, h, ["O"] + others(slot))
                        xr = side(t, slot, alt, h, others(slot))
                        pair[(t, slot, kind, h, False)] = None if None in (xo, y) else xo - y
                        pair[(t, slot, kind, h, True)] = None if None in (xp, y) else xp - y
                        ownd[(t, slot, kind, h)] = None if None in (xo, xr) else xo - xr

        def adv(ts, kind, h, pooled=False, sub=None):
            """Mean over topics of the mean over the topic's pairs. With `sub` ('numeric' or
            'categorical' near versions) the mean is over pairs, since topics differ in how
            many of each they have."""
            if sub:
                return mean([pair[(t, s, kind, h, pooled)] for t in ts for s in range(3) if near_kind(t, s) == sub])
            return mean([mean([pair[(t, s, kind, h, pooled)] for s in range(3)]) for t in ts])

        early = [h for h in jhops if h <= H / 2]
        late = [h for h in jhops if h >= H / 2]
        for name, kind, pooled, sub in (("near", "near", False, None), ("far", "far", False, None),
                                        ("near, numeric", "near", False, "numeric"),
                                        ("near, categorical", "near", False, "categorical"),
                                        ("near, pooled", "near", True, None), ("far, pooled", "far", True, None)):
            a = lambda ts, h, kind=kind, pooled=pooled, sub=sub: adv(ts, kind, h, pooled, sub)
            K = {"by_hop": {h: boot(topics, lambda ts, h=h: a(ts, h), rnd) for h in jhops},
                 "per_hop_factor": boot(topics, lambda ts: log_slope_factor([(h, a(ts, h)) for h in jhops]), rnd)}
            if len(early) >= 2 and len(late) >= 2:
                def slowing(ts):
                    e = log_slope_factor([(h, a(ts, h)) for h in early])
                    l = log_slope_factor([(h, a(ts, h)) for h in late])
                    return None if e is None or l is None else l - e
                K["per_hop_factor_early"] = boot(topics, lambda ts: log_slope_factor([(h, a(ts, h)) for h in early]), rnd)
                K["per_hop_factor_late"] = boot(topics, lambda ts: log_slope_factor([(h, a(ts, h)) for h in late]), rnd)
                K["late_factor_minus_early_factor"] = boot(topics, slowing, rnd)
            A["advantage"][name] = K

        def gap(ts, h):
            a, b = adv(ts, "far", h), adv(ts, "near", h)
            return None if a is None or b is None else a - b
        A["advantage"]["far_minus_near"] = {h: boot(topics, lambda ts, h=h: gap(ts, h), rnd) for h in jhops}

        def factor_gap(ts):
            a = log_slope_factor([(h, adv(ts, "far", h)) for h in jhops])
            b = log_slope_factor([(h, adv(ts, "near", h)) for h in jhops])
            return None if a is None or b is None else a - b
        A["advantage"]["far_factor_minus_near_factor"] = boot(topics, factor_gap, rnd)
        # pooling assumes the other slots do not matter: the original's own side against the
        # other four sources that hold the same condition
        A["advantage"]["original_minus_other_sources_on_the_original_side"] = {
            kind: {h: boot(topics, lambda ts, h=h, kind=kind: mean(
                [mean([ownd[(t, s, kind, h)] for s in range(3)]) for t in ts]), rnd) for h in jhops} for kind in kinds}

        if arm in exp_fn:
            # the result against what simulation 7 led one to expect, topic by topic: the
            # same eight topics are resampled together for both
            def versus(ts, kind, what, h, arm=arm):
                a, e = adv(ts, kind, h), exp_fn[arm](ts, what)
                return None if a is None or e is None else a - e[h]
            A["observed_minus_expected"] = {
                name: {h: boot(topics, lambda ts, h=h, kind=kind, what=what: versus(ts, kind, what, h), rnd) for h in jhops}
                for name, kind, what in (("far", "far", "far"), ("near_minus_its_lower_edge", "near", "near_at_least"),
                                         ("near_minus_its_upper_edge", "near", "near_at_most"))}

        for h in jhops:
            cnt, n, ch = {v: 0 for v in CATEGORY.values()}, 0, 0
            for (t, s, hh), js in by.items():
                if hh != h:
                    continue
                for j in js:
                    for slot in range(3):
                        if slots_of(s)[slot] == 0:
                            cnt[CATEGORY[tuple(j["fits"][slot])]] += 1
                            ch += j["changed"][slot]
                            n += 1
            A["the_original_condition_as_coded"][h] = {"slots": n, **{k: round(c / n, 3) if n else None for k, c in cnt.items()},
                                                       "flagged as changed": round(ch / n, 3) if n else None}

        def seven(ts, h):
            xs = []
            for t in ts:
                for s in SOURCES:
                    for j in by.get((t, s, h), []):
                        L = [f if f else [0, 1, 2] for f in j["fits"]]
                        ok = [c for c in SOURCES if all(slots_of(c)[i] in L[i] for i in range(3))]
                        xs.append((1 / len(ok) if s in ok else 0.0) if ok else 1 / len(SOURCES))
            return mean(xs)
        for h in jhops:
            A["seven_way_line_up"][h] = {"share_right": boot(topics, lambda ts, h=h: seven(ts, h), rnd),
                                         "chance": round(1 / len(SOURCES), 3)}

        for h in jhops:
            hr = [r for r in rows if r["hop"] == h]
            js = [J[r["key"]] for r in hr if r["key"] in J]
            A["by_hop"][h] = {"retellings": len(hr), "coded": len(js),
                              "pairs_with_both_sides_of_24": {k: sum(pair[(t, s, k, h, False)] is not None
                                                                     for t in topics for s in range(3)) for k in kinds},
                              "mean_words": round(mean([nwords(r["text"]) for r in hr]), 1) if hr else None,
                              "over_the_limit": round(mean([nwords(r["text"]) > budget for r in hr]), 3) if hr else None,
                              "claim_present": round(mean([j["claim"] for j in js]), 3) if js else None}

        same_text = same_code = n_text = n_code = 0
        for t in topics:
            for s in SOURCES:
                cs = sorted({r["chain"] for r in rows if r["topic"] == t and r["src"] == s})
                for i in range(len(cs)):
                    for j in range(i + 1, len(cs)):
                        a, b = lkey(arm, t, s, cs[i], 1), lkey(arm, t, s, cs[j], 1)
                        if a in R and b in R:
                            n_text += 1
                            same_text += R[a]["text"] == R[b]["text"]
                        a, b = lkey(arm, t, s, cs[i], H), lkey(arm, t, s, cs[j], H)
                        if a in J and b in J:
                            for slot in range(3):
                                n_code += 1
                                same_code += J[a]["fits"][slot] == J[b]["fits"][slot]
        A["reruns"] = {"identical_first_retellings": [same_text, n_text],
                       "same_list_for_a_slot_at_the_last_coded_hop": [same_code, n_code]}
        res["arms"][arm] = A

        lines.append(f"\n== {arm}   advantage of a receiver choosing between the original and one sibling "
                     f"(original's chains against the sibling's; 95% over topics, too narrow)")
        c = A["completeness"]
        lines.append(f"chains started {c['chains_started']}, reaching hop {last}: {c[f'chains_reaching_hop_{last}']}" +
                     (f"; CODINGS MISSING in topic:source cells {', '.join(thin)}" if thin else "; no coding missing"))
        lines.append("hop coded pairs  words  over   far pair              near pair             far - near            7-way right")
        for h in jhops:
            b = A["by_hop"][h]
            lines.append(f"{h:>3} {b['coded']:>5} {b['pairs_with_both_sides_of_24']['near']:>2}/{b['pairs_with_both_sides_of_24']['far']:<2} "
                         f"{str(b['mean_words']):>6} {str(b['over_the_limit']):>5}  "
                         f"{show(A['advantage']['far']['by_hop'][h]):<21} {show(A['advantage']['near']['by_hop'][h]):<21} "
                         f"{show(A['advantage']['far_minus_near'][h]):<21} {show(A['seven_way_line_up'][h]['share_right'])}")
        for name in ("far", "near", "near, numeric", "near, categorical", "far, pooled", "near, pooled"):
            K = A["advantage"][name]
            extra = (f"; early {show(K['per_hop_factor_early'])}, late {show(K['per_hop_factor_late'])}, "
                     f"late - early {show(K['late_factor_minus_early_factor'])}") if "per_hop_factor_early" in K else ""
            lines.append(f"{name}: per-hop factor {show(K['per_hop_factor'])}{extra}; at hop {H}: {show(K['by_hop'][H])}")
        lines.append(f"far factor minus near factor: {show(A['advantage']['far_factor_minus_near_factor'])}")
        o = A["advantage"]["original_minus_other_sources_on_the_original_side"]
        lines.append(f"pooling check at hop {H}, original minus the other four sources on the original's side: "
                     f"near {show(o['near'][H])}, far {show(o['far'][H])}")
        lines.append(f"the original condition at hop {H}: {A['the_original_condition_as_coded'][H]}")
        lines.append(f"reruns: {A['reruns']}")
        exp = (res.get("expected_from_simulation_7") or {}).get(arm)
        if exp:
            lines.append("expected from simulation 7: " + "; ".join(
                f"hop {h}: far {show(exp['far'][h])}, near between {show(exp['near_at_least'][h])} and {show(exp['near_at_most'][h])}"
                for h in jhops if h in (1, 6, H)))
            d = A["observed_minus_expected"]
            lines.append("observed minus expected (a surprise is an interval that excludes 0): " + "; ".join(
                f"hop {h}: far {show(d['far'][h])}, near - lower edge {show(d['near_minus_its_lower_edge'][h])}, "
                f"near - upper edge {show(d['near_minus_its_upper_edge'][h])}" for h in jhops if h in (1, 6, H)))
    if dry_run:
        lines.append(f"\nknown truth of the fake reteller: {res['known_truth_of_the_fake_reteller']}")

    os.makedirs(OUT, exist_ok=True)
    json.dump(res, open(os.path.join(OUT, f"{tag}.json"), "w"), indent=1)
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        arms = list(res["arms"])
        fig, axes = plt.subplots(1, len(arms) + 1, figsize=(6.2 * (len(arms) + 1), 4.8), squeeze=False)
        for ax, arm in zip(axes[0], arms):
            for kind, col in (("far", "tab:blue"), ("near", "tab:red")):
                d = [res["arms"][arm]["advantage"][kind]["by_hop"][h] for h in jhops]
                if all(x["value"] is not None for x in d):
                    ax.plot(jhops, [x["value"] for x in d], "o-", color=col, label=f"{kind} pair")
                    if all(x["ci95"][0] is not None for x in d):
                        ax.fill_between(jhops, [x["ci95"][0] for x in d], [x["ci95"][1] for x in d], color=col, alpha=0.15)
            exp = (res.get("expected_from_simulation_7") or {}).get(arm)
            if exp:
                ax.plot(jhops, [exp["far"][h]["value"] for h in jhops], "--", color="tab:blue", lw=1,
                        label="far, expected from simulation 7")
                ax.plot(jhops, [exp["near_at_least"][h]["value"] for h in jhops], "--", color="tab:red", lw=1,
                        label="near, expected at least")
            if dry_run:
                kt = res["known_truth_of_the_fake_reteller"]
                ax.plot(jhops, [kt["far"][h] for h in jhops], ":", color="k", lw=1, label="known truth (fake reteller)")
                ax.plot(jhops, [kt["near"][h] for h in jhops], ":", color="k", lw=1)
            ax.set_title(f"{arm}: advantage between two sources that differ in one condition", fontsize=9)
            ax.set_xlabel("hops"); ax.set_ylim(-0.05, 1.05); ax.legend(fontsize=7)
        ax = axes[0][-1]
        for arm in arms:
            d = [res["arms"][arm]["seven_way_line_up"][h]["share_right"]["value"] for h in jhops]
            if all(x is not None for x in d):
                ax.plot(jhops, d, "o-", label=arm)
        ax.axhline(1 / len(SOURCES), color="grey", lw=1, ls=":")
        ax.set_title("line-up of seven sources: share right (dotted: chance)", fontsize=9)
        ax.set_xlabel("hops"); ax.set_ylim(-0.05, 1.05); ax.legend(fontsize=7)
        fig.suptitle("Simulation 8, line-up: how well a retelling still tells its source from a near-identical one")
        fig.tight_layout(); fig.savefig(os.path.join(OUT, f"{tag}.png"), dpi=110)
    except Exception as e:                               # noqa: BLE001
        print(f"(no figure: {e})")
    return res, "\n".join(lines)


# ============================================================================= part "pilot"
# The pass rule, fixed before any output of the pilot was read. The first two are about
# texts whose answer is known; the next two are agreement with the coder of simulation 7,
# which is not the truth; the last is the coder against itself.
PASS_RULE = {
    "unretold sources coded as themselves": 54 / 56,
    "hand-written probes coded as intended": 16 / 20,
    "conditions simulation 7 coded 'kept' listed here as the original alone": 0.75,
    "conditions simulation 7 coded 'dropped' listed here as nothing left": 0.75,
    "same list when the same text is coded again": 0.85,
}
# Added on 3 December 2026, after the first run failed and before the second: the coder's
# instructions were rewritten with the failed probes in view, so those twenty no longer
# test it. PROBES2 was written and checked without sight of the new instructions.
# It is a fixed set (s8_materials.check() holds it at 25) and its hash goes into
# run_info.jsonl and the pilot's output, so that a probe cannot be taken out afterwards.
# If the coder fails on it, the set has been read and is spent: a third version of the
# instructions needs a third set.
PASS_RULE_ADDED = {"held-out probes coded as intended": 20 / 25}


def probes2_hash():
    return sha(json.dumps(PROBES2, default=list))


def pilot_items(dry_run, smoke):
    """(key, kind, topic, text, extra) for every text the pilot codes. The key ends in a
    hash of the text, so a text that is edited is coded afresh."""
    items = []

    def add(key, kind, topic, text, **extra):
        items.append((f"{key}|{sha(text, 6)}", kind, topic, text, extra))

    for t in ([1] if smoke else range(1, 9)):
        for src in (SOURCES[:3] if smoke else SOURCES):
            add(f"pilot|source|{t}|{src}", "source", t, source_text(t, src), src=src)
    if dry_run:
        return items                          # the fake coder reads only texts made by the fake reteller
    for i, (t, slot, kind, txt) in enumerate(PROBES):
        if not smoke or t == 1:
            add(f"pilot|probe|{i}", "probe", t, txt, slot=slot - 1, probe=kind)
    for i, (t, slot, src, kind, lists, changed, txt) in enumerate(PROBES2):
        if not smoke:                         # never in the smoke, which is read in order to fix the instructions
            add(f"pilot|probe2|{i}", "probe2", t, txt, slot=slot - 1, probe=kind, src=src,
                lists=[list(x) for x in lists], want_changed=changed)
    run = os.path.join(HERE, "llm", "cli_run", "retellings.jsonl")
    if os.path.exists(run):
        for k, r in s7.load_jsonl(run).items():
            if r["variant"] == "A" and r["arm"] in LINEUP_ARMS:
                if not smoke or (r["topic"] == 1 and r["chain"] == 1 and r["arm"] == "careful10" and r["hop"] <= 3):
                    add(f"pilot|s7|{k}", "s7", r["topic"], r["text"], s7_key=k)
                if r["hop"] == 6 and not smoke:      # coded a second time, with another shuffle
                    add(f"pilot|again|{k}", "again", r["topic"], r["text"], s7_key=k)
    return items


def judge_pilot(caller, args, item, path, done, stamp, upath, bad):
    key, kind, topic, text, extra = item
    if key in done or given_up(bad, key) or STOP.is_set():
        return
    v = code_text(caller, args, key, topic, text, prior_replies(bad, key))
    if v is None:
        return
    store_coding(dict(v, key=key, kind=kind, topic=topic, text=text, stamp=stamp,
                      model=model_name(caller, args.judge_model), **extra), path, done, upath, bad)


def analyze_pilot(run_dir, tag, dry_run, smoke):
    items = pilot_items(dry_run, smoke)
    cpath = os.path.join(run_dir, f"codings_{coder_stamp()}.jsonl")
    C = load_rows(cpath, coder_stamp())
    U = load_rows(unusable_path(cpath), coder_stamp())
    C = {i[0]: C[i[0]] for i in items if i[0] in C}
    U = {i[0]: U[i[0]] for i in items if given_up(U, i[0]) and i[0] not in C}
    models = sorted({c["model"] for c in list(C.values()) + list(U.values())})
    res = {"texts": len(items), "coded": len(C), "no_usable_reply": len(U), "coder_stamp": coder_stamp(),
           "coder_models": models, "held_out_probes_hash": probes2_hash()}
    if not C and not U:
        return res, "PILOT: nothing on disk for the coder's present instructions"
    lines = [f"PILOT  {len(C)} of {len(items)} texts coded, {len(U)} with no usable reply in {ATTEMPTS} "
             f"(coder stamp {coder_stamp()})",
             "  a text with no usable reply counts as a failure in every score of the pass rule"]
    score = {}
    unusable = lambda kind: [u for u in U.values() if u["kind"] == kind]
    multi = [c for c in C.values() if c.get("usable_objects", 1) > 1]
    res["replies"] = {"codings_that_took_a_second_reply": sum(c.get("attempts", 1) > 1 for c in C.values()),
                      "replies_with_more_than_one_answer": len(multi),
                      "of_those_first_and_last_answer_differ": sum(bool(c.get("first_and_last_differ")) for c in multi),
                      "no_usable_reply_by_kind": {k: len(unusable(k)) for k in sorted({u["kind"] for u in U.values()})}}
    lines.append(f"  replies: {res['replies']['codings_that_took_a_second_reply']} codings took a second reply; "
                 f"{len(multi)} replies held more than one answer (the last is used), "
                 f"{res['replies']['of_those_first_and_last_answer_differ']} of them with a different first answer")
    res["replies"]["no_usable_reply"] = [{"key": k, "replies": u.get("replies")} for k, u in U.items()]
    for k, u in U.items():                       # shown in full: a transport fault would look the same as a muddled coder
        lines.append(f"  no usable reply for {k}:")
        lines += [f"    reply {n + 1}: {r[:600]!r}" for n, r in enumerate(u.get("replies") or [])]
    if len(models) > 1:
        lines.append(f"  NOTE: codings by more than one model ({', '.join(models)}); no verdict")

    src = [c for c in C.values() if c["kind"] == "source"]
    n_src = len(src) + len(unusable("source"))
    wrong = [(c["topic"], c["src"], c["fits"], c["changed"]) for c in src
             if c["fits"] != [[k] for k in slots_of(c["src"])] or any(c["changed"])]
    slots_right = sum(c["fits"][s] == [slots_of(c["src"])[s]] and not c["changed"][s] for c in src for s in range(3))
    res["unretold_sources"] = {"texts": n_src, "no_usable_reply": n_src - len(src),
                               "texts_coded_as_themselves": len(src) - len(wrong),
                               "slots": 3 * n_src, "slots_right": slots_right,
                               "slots_flagged_changed": sum(sum(c["changed"]) for c in src),
                               "claim_coded_present": sum(c["claim"] for c in src), "wrong": wrong}
    if n_src:
        score["unretold sources coded as themselves"] = (len(src) - len(wrong)) / n_src
    lines.append(f"\nunretold sources: {len(src) - len(wrong)} of {n_src} texts coded as themselves "
                 f"({slots_right} of {3 * n_src} slots; {sum(sum(c['changed']) for c in src)} slots flagged as changed); "
                 f"claim present in {sum(c['claim'] for c in src)}")
    for w in wrong:
        lines.append(f"  wrong: topic {w[0]} source {w[1]}: lists {w[2]}, changed {w[3]}")

    number = lambda c: int(c["key"].split("|")[2])
    pr = sorted([c for c in C.values() if c["kind"] == "probe"] + unusable("probe"), key=number)
    if pr:
        rows = []
        for c in pr:
            if c.get("unusable"):
                rows.append({"topic": c["topic"], "slot": c["slot"] + 1, "probe": c["probe"], "list": None,
                             "changed": None, "as_intended": False, "other_conditions_coded_as_the_original": False})
                continue
            f, ch = c["fits"][c["slot"]], c["changed"][c["slot"]]
            ok = {"blurred": f == [0, 1] and not ch, "altered": ch and set(f) <= {0, 1},
                  "dropped": f == [0, 1, 2] and not ch}[c["probe"]]
            rows.append({"topic": c["topic"], "slot": c["slot"] + 1, "probe": c["probe"], "list": f, "changed": ch,
                         "as_intended": bool(ok),
                         "other_conditions_coded_as_the_original": all(
                             c["fits"][s] == [0] and not c["changed"][s] for s in range(3) if s != c["slot"])})
        by_kind = {k: [sum(r["as_intended"] for r in rows if r["probe"] == k), sum(r["probe"] == k for r in rows)]
                   for k in ("blurred", "altered", "dropped")}
        res["hand_written_probes"] = {"probes": len(rows), "as_intended_by_kind": by_kind,
                                      "other_conditions_coded_as_the_original": sum(r["other_conditions_coded_as_the_original"] for r in rows),
                                      "rows": rows}
        score["hand-written probes coded as intended"] = sum(r["as_intended"] for r in rows) / len(rows)
        lines.append("\nhand-written probes coded as intended: " + ", ".join(f"{k} {v[0]} of {v[1]}" for k, v in by_kind.items()) +
                     f"; the two conditions not probed coded as the original in "
                     f"{res['hand_written_probes']['other_conditions_coded_as_the_original']} of {len(rows)}")
        for r in rows:
            if not r["as_intended"] or not r["other_conditions_coded_as_the_original"]:
                lines.append(f"  topic {r['topic']} slot {r['slot']} ({r['probe']}): " +
                             ("no usable reply" if r["list"] is None else f"list {r['list']}, changed {r['changed']}"
                              + ("" if r["other_conditions_coded_as_the_original"] else "; another condition not coded as the original")))

    # the held-out probes: each carries the lists that count as right and the flag it should get
    pr2 = sorted([c for c in C.values() if c["kind"] == "probe2"] + unusable("probe2"), key=number)
    if pr2:
        rows = []
        for c in pr2:
            row = {"number": number(c), "topic": c["topic"], "slot": c["slot"] + 1, "source": c["src"], "probe": c["probe"],
                   "right_lists": c["lists"], "right_flag": c["want_changed"]}
            if c.get("unusable"):
                rows.append(dict(row, list=None, changed=None, as_intended=False, list_right=False,
                                 other_conditions_coded_as_the_source=False))
                continue
            f, ch = c["fits"][c["slot"]], c["changed"][c["slot"]]
            own = slots_of(c["src"])
            rows.append(dict(row, list=f, changed=ch, list_right=f in c["lists"],
                             as_intended=f in c["lists"] and ch == c["want_changed"],
                             other_conditions_coded_as_the_source=all(
                                 c["fits"][s] == [own[s]] and not c["changed"][s] for s in range(3) if s != c["slot"])))
        kinds2 = sorted({r["probe"] for r in rows})
        by_kind = {k: [sum(r["as_intended"] for r in rows if r["probe"] == k), sum(r["probe"] == k for r in rows)] for k in kinds2}
        res["held_out_probes"] = {"probes": len(rows), "as_intended_by_kind": by_kind,
                                  "list_right_whatever_the_flag": sum(r["list_right"] for r in rows),
                                  "other_conditions_coded_as_the_source": sum(r["other_conditions_coded_as_the_source"] for r in rows),
                                  "rows": rows}
        score["held-out probes coded as intended"] = sum(r["as_intended"] for r in rows) / len(rows)
        lines.append(f"\nheld-out probes coded as intended ({sum(r['as_intended'] for r in rows)} of {len(rows)}): " +
                     ", ".join(f"{k} {v[0]} of {v[1]}" for k, v in by_kind.items()) +
                     f"; list right whatever the flag in {res['held_out_probes']['list_right_whatever_the_flag']}; "
                     f"the two conditions not probed coded as the source in "
                     f"{res['held_out_probes']['other_conditions_coded_as_the_source']} of {len(rows)}")
        for r in rows:
            if not r["as_intended"] or not r["other_conditions_coded_as_the_source"]:
                lines.append(f"  no. {r['number']}, topic {r['topic']} slot {r['slot']} from {r['source']} ({r['probe']}): " +
                             ("no usable reply" if r["list"] is None else
                              f"list {r['list']}, changed {r['changed']} (right: {r['right_lists']}, changed {r['right_flag']})"
                              + ("" if r["other_conditions_coded_as_the_source"] else "; another condition not coded as the source")))

    s7c = [c for c in C.values() if c["kind"] == "s7"]
    run = os.path.join(HERE, "llm", "cli_run")
    if s7c and os.path.exists(os.path.join(run, "judgments.jsonl")):
        R7, J7 = s7.load_run(run)
        table = {code: {} for code in s7.CODES}
        by = {}
        for c in s7c:
            k = c["s7_key"]
            if k not in J7:
                continue
            for s in range(3):
                name = CATEGORY[tuple(c["fits"][s])] + (", changed" if c["changed"][s] else "")
                d = table[J7[k]["own"][s]]
                d[name] = d.get(name, 0) + 1
            by.setdefault((R7[k]["arm"], R7[k]["hop"]), []).append((c, J7[k]))
        for u in unusable("s7"):
            if u["s7_key"] in J7:
                for s in range(3):
                    d = table[J7[u["s7_key"]]["own"][s]]
                    d["no usable reply"] = d.get("no usable reply", 0) + 1
        res["against_the_codes_of_simulation_7"] = {
            "retellings": sum(len(v) for v in by.values()),
            "simulation_7_code_by_list": {k: dict(sorted(v.items(), key=lambda x: -x[1])) for k, v in table.items()}}
        share = lambda code, pre: (sum(v for k, v in table[code].items() if k.startswith(pre)) / sum(table[code].values())
                                   if table[code] else None)
        score["conditions simulation 7 coded 'kept' listed here as the original alone"] = share("kept", "only the original version")
        score["conditions simulation 7 coded 'dropped' listed here as nothing left"] = share("dropped", "nothing left")
        flagged = {code: sum(v for k, v in d.items() if k.endswith(", changed")) for code, d in table.items()}
        res["against_the_codes_of_simulation_7"]["flagged_changed_by_simulation_7_code"] = flagged
        lines.append(f"\nsimulation 7's retellings of the originals ({sum(len(v) for v in by.values())}): its code for a "
                     f"condition, against the list of this coder")
        for code, d in table.items():
            n = sum(d.values())
            lines.append(f"  {code:<9} ({n:>3}): " + ", ".join(f"{k} {v}" for k, v in sorted(d.items(), key=lambda x: -x[1])))
        lines.append("  flagged as changed here: " + ", ".join(f"{v} of simulation 7's '{k}'" for k, v in flagged.items()))
        res["original_side"] = {}
        lines.append("\nthe original's side of the line-up on those retellings: share of conditions for which the receiver")
        lines.append("  can rule out the far version / the near version, against simulation 7's share present / in full")
        lines.append("  arm        hop    n   rules out far   present (s7)   rules out near   in full (s7)")
        for (arm, hop) in sorted(by):
            cs = by[(arm, hop)]
            n = 3 * len(cs)
            far = sum(tval(c["fits"][s], 0, 2) == 1 for c, _ in cs for s in range(3)) / n
            near = sum(tval(c["fits"][s], 0, 1) == 1 for c, _ in cs for s in range(3)) / n
            p7 = sum(j["own"][s] in ("kept", "weakened") for _, j in cs for s in range(3)) / n
            f7 = sum(j["own"][s] == "kept" for _, j in cs for s in range(3)) / n
            res["original_side"][f"{arm}|{hop}"] = {"conditions": n, "rules_out_far": round(far, 3), "s7_present": round(p7, 3),
                                                    "rules_out_near": round(near, 3), "s7_in_full": round(f7, 3)}
            lines.append(f"  {arm:<10} {hop:>3} {n:>4}   {far:>13.3f}   {p7:>12.3f}   {near:>14.3f}   {f7:>12.3f}")

    first = {c["s7_key"]: c for c in s7c}
    pairs = [(first[c["s7_key"]], c) for c in C.values() if c["kind"] == "again" and c["s7_key"] in first]
    lost_first = {u["s7_key"] for u in unusable("s7")}
    lost = sum(c["s7_key"] in lost_first for c in C.values() if c["kind"] == "again") + \
        sum(u["s7_key"] in first or u["s7_key"] in lost_first for u in unusable("again"))
    if pairs or lost:
        n = 3 * (len(pairs) + lost)                  # a pair with an unusable side: no condition counts as the same
        same = sum(a["fits"][s] == b["fits"][s] for a, b in pairs for s in range(3))
        near = sum((tval(a["fits"][s], 0, 1) == 1) == (tval(b["fits"][s], 0, 1) == 1) for a, b in pairs for s in range(3))
        far = sum((tval(a["fits"][s], 0, 2) == 1) == (tval(b["fits"][s], 0, 2) == 1) for a, b in pairs for s in range(3))
        res["coded_twice"] = {"retellings": len(pairs) + lost, "with_no_usable_reply_on_a_side": lost,
                              "conditions": n, "same_list": same,
                              "same_on_ruling_out_near": near, "same_on_ruling_out_far": far}
        score["same list when the same text is coded again"] = same / n
        lines.append(f"\ncoded twice ({len(pairs) + lost} retellings, {n} conditions): same list {same}, same on ruling out the "
                     f"near version {near}, same on ruling out the far version {far}")

    complete = len(C) + len(U) == len(items) and len(models) == 1 and not dry_run and not smoke
    res["pass_rule"] = {k: {"needed": round(v, 3), "got": None if score.get(k) is None else round(score[k], 3),
                            "met": score.get(k) is not None and score[k] >= v}
                        for k, v in {**PASS_RULE, **PASS_RULE_ADDED}.items()}
    res["passed"] = complete and all(v["met"] for v in res["pass_rule"].values())
    lines.append("\nthe pass rule (five conditions fixed before the first run; the sixth added before the second):")
    for k, v in res["pass_rule"].items():
        lines.append(f"  {'met    ' if v['met'] else 'NOT MET'}  {k}: {v['got']} (needs {v['needed']})")
    lines.append("  => " + ("the coder passes" if res["passed"] else
                            "not a full pilot, so no verdict" if not complete else
                            "the coder does NOT pass. The held-out probes are listed above and so are spent: "
                            "a revised coder needs a new held-out set before its pilot"))
    os.makedirs(OUT, exist_ok=True)
    json.dump(res, open(os.path.join(OUT, f"{tag}.json"), "w"), indent=1)
    return res, "\n".join(lines)


# ========================================================================= part "selection"
def skey(sel, topic, variant, chain, hop, label=None):
    return f"{sel}|{topic}|{variant}|{chain}|{hop}" + (f"|{label}" if label else "")


def offered_labels(spec):
    """'careful40,careful20,punchy20' -> those; a repeated arm gets '#1', '#2', '#3'."""
    arms = [a for a in spec.split(",") if a]
    if len(arms) != 3 or any(a not in ARMS for a in arms):
        sys.exit(f"--offered takes three arms from {', '.join(ARMS)}")
    return [a if arms.count(a) == 1 else f"{a}#{arms[:i].count(a) + 1}" for i, a in enumerate(arms)]


def balanced_pick(labels, chain_key, hop):
    """The uniform selector, balanced: along a chain each kind of reteller is picked equally
    often in every three hops, in an order drawn per chain. Independent picks would leave the
    96 choices of the default run lopsided by chance (46 of 96 for one kind under one seed)."""
    rnd = seeded("balanced|" + chain_key)
    seq = []
    while len(seq) < hop:
        block = list(labels)
        rnd.shuffle(block)
        seq += block
    return seq[hop - 1]


def fake_sel_retell(text, arm, rnd):
    sents = [s for s in re.split(r"(?<=[.!?])\s+", text) if s]
    kept = [s for s in sents if rnd.random() >= FAKE_SEL_DROP[arm]]
    return " ".join(kept or sents[:1])


def run_selection_chain(caller, args, store, picks, rpath, ppath, stamp, labels, sel, topic, variant, chain):
    text = s7.MATS[(topic, variant)]["text"]
    for hop in range(1, args.sel_hops + 1):
        offered = {}
        for label in labels:
            if STOP.is_set():
                return
            k = skey(sel, topic, variant, chain, hop, label)
            if k not in store:
                arm = label.split("#")[0]
                if caller.dry_run:
                    new = fake_sel_retell(text, arm, seeded("retell|" + k))
                else:
                    style, budget = ARMS[arm]
                    try:
                        new = caller.call(STYLE[style].format(w=budget) + RETELL_TAIL, text, args.reteller_model)
                    except RuntimeError as e:
                        print(f"  chain {k} stopped: {e}", flush=True)
                        return
                row = {"key": k, "sel": sel, "topic": topic, "variant": variant, "chain": chain, "hop": hop,
                       "kind": label, "text": new.strip().strip('"').strip(), "stamp": stamp,
                       "model": model_name(caller, args.reteller_model)}
                store[k] = row
                append_jsonl(rpath, row)
            offered[label] = store[k]["text"]
        pk = skey(sel, topic, variant, chain, hop)
        if pk not in picks:
            rnd = seeded("pick|" + pk)
            order = list(labels)
            rnd.shuffle(order)
            reply = None
            if sel == "random":
                choice = balanced_pick(labels, skey(sel, topic, variant, chain, 0), hop)
            elif caller.dry_run:
                by_len = sorted(order, key=lambda o: nwords(offered[o]))
                best = by_len[0] if sel == "spread" else by_len[-1]
                choice = best if rnd.random() < 0.8 else rnd.choice(order)
            else:
                prompt = "\n\n".join(f"{i + 1}. {offered[o]}" for i, o in enumerate(order))
                choice = None
                for _ in range(2):
                    try:
                        reply = caller.call(SELECT_HEAD + SELECTORS[sel] + SELECT_TAIL, prompt, args.selector_model)
                    except RuntimeError as e:
                        print(f"  choice {pk} failed: {e}", flush=True)
                        return
                    n = read_choice(reply)
                    if n:
                        choice = order[n - 1]
                        break
                if choice is None:
                    print(f"  choice {pk}: the reply was not a bare number: {reply[:80]!r}", flush=True)
                    return
            row = {"key": pk, "picked": choice, "order": order, "reply": reply, "stamp": stamp,
                   "model": "none" if sel == "random" else model_name(caller, args.selector_model)}
            picks[pk] = row
            append_jsonl(ppath, row)
        text = offered[picks[pk]["picked"]]


def judge_selection(caller, args, row, path, done, stamp):
    """The coding of simulation 7, with this run's stamp and a hash of the text coded."""
    k = row["key"]
    if k in done or STOP.is_set():
        return
    tmp = {}
    s7.judge_one(caller, args, row, os.devnull, tmp)
    if k in tmp:
        out = dict(tmp[k], text_hash=sha(row["text"]), stamp=stamp, model=model_name(caller, args.judge_model))
        done[k] = out
        append_jsonl(path, out)


def analyze_selection(run_dir, tag, labels):
    stamp = selection_stamp(labels)
    R = load_rows(os.path.join(run_dir, "retellings.jsonl"), stamp)
    J = load_rows(os.path.join(run_dir, "judgments.jsonl"), stamp)
    P = load_rows(os.path.join(run_dir, "picks.jsonl"), stamp)
    stale = [k for k, j in J.items() if k not in R or j.get("text_hash") != sha(R[k]["text"])]
    for k in stale:
        del J[k]
    for k, j in J.items():                      # conditions back in the order of the materials
        cav = s7.MATS[(R[k]["topic"], R[k]["variant"])]["caveats"]
        by_text = dict(zip(j["own_text"], j["own"]))
        j["own"] = [by_text[c] for c in cav]
    P = {k: p for k, p in P.items() if all(k + "|" + o in R for o in labels)}
    res = {"retellings": len(R), "coded": len(J), "choices": len(P), "codings_of_another_text_left_out": len(stale),
           "note": "Intervals are percentile bootstraps over 8 topics and are too narrow; see the README.",
           "selectors": {}}
    if not P:
        return res, "SELECTION: nothing on disk"
    hops = max(int(k.split("|")[4]) for k in P)
    topics = sorted({int(k.split("|")[1]) for k in P})
    rnd = random.Random(88)
    present = lambda s: s in ("kept", "weakened")
    lines = [f"SELECTION  retellings {len(R)}, coded {len(J)}, choices {len(P)}; offered: {', '.join(labels)}"]

    def coded(k):
        j = J.get(k)
        if j is None:
            return None
        return {"present": sum(present(s) for s in j["own"]), "full": sum(s == "kept" for s in j["own"]),
                "claim": int(present(j["claim"])),
                "intact": int(present(j["claim"]) and all(s == "kept" for s in j["own"]))}

    states = {}
    for sel in [s for s in SELECTORS if any(k.startswith(s + "|") for k in P)]:
        recs = []
        for pk, p in P.items():
            s, t, v, c, h = pk.split("|")
            if s != sel:
                continue
            off = {o: {"words": nwords(R[pk + "|" + o]["text"]), "code": coded(pk + "|" + o)} for o in labels}
            recs.append({"topic": int(t), "hop": int(h), "picked": p["picked"],
                         "position": p["order"].index(p["picked"]) + 1, "off": off,
                         "all_coded": all(off[o]["code"] for o in labels)})
        S = {"choices": len(recs), "choices_with_all_three_versions_coded": sum(r["all_coded"] for r in recs),
             "chains_by_hop": {h: sum(r["hop"] == h for r in recs) for h in range(1, hops + 1)}}
        of = lambda ts, recs=recs: [r for t in ts for r in recs if r["topic"] == t]

        S["share_of_choices_by_kind_of_reteller"] = {
            o: boot(topics, lambda ts, o=o: mean([r["picked"] == o for r in of(ts)]), rnd) for o in labels}
        S["share_of_choices_by_position_shown"] = {i: round(mean([r["position"] == i for r in recs]), 3) for i in (1, 2, 3)}

        def diff(ts, what):
            xs = []
            for r in of(ts):
                if what == "words":
                    vals = {o: r["off"][o]["words"] for o in labels}
                elif r["all_coded"]:
                    vals = {o: r["off"][o]["code"][what] for o in labels}
                else:
                    continue
                xs.append(vals[r["picked"]] - sum(vals.values()) / 3)
            return mean(xs)
        S["picked_minus_mean_of_the_three_offered"] = {
            "words": boot(topics, lambda ts: diff(ts, "words"), rnd),
            "conditions_present_of_3": boot(topics, lambda ts: diff(ts, "present"), rnd),
            "conditions_in_full_of_3": boot(topics, lambda ts: diff(ts, "full"), rnd)}

        def extreme(ts, which, chance=False):
            """Among choices whose three versions differ in conditions kept in full: share in
            which the version picked has the fewest (or the most), ties counted as hits; with
            `chance`, what a uniform pick among the three would score on the same choices."""
            xs = []
            for r in of(ts):
                if not r["all_coded"]:
                    continue
                vals = {o: r["off"][o]["code"]["full"] for o in labels}
                if len(set(vals.values())) > 1:
                    target = (min if which == "fewest" else max)(vals.values())
                    xs.append(sum(v == target for v in vals.values()) / 3 if chance else vals[r["picked"]] == target)
            return mean(xs)
        differ = [r for r in recs if r["all_coded"] and len({r["off"][o]["code"]["full"] for o in labels}) > 1]
        S["when_the_offered_versions_differ_in_conditions_in_full"] = {
            "choices": len(differ),
            "picked_has_the_fewest": boot(topics, lambda ts: extreme(ts, "fewest"), rnd),
            "a_uniform_pick_would_have_the_fewest": round(extreme(topics, "fewest", True), 3) if differ else None,
            "picked_has_the_most": boot(topics, lambda ts: extreme(ts, "most"), rnd),
            "a_uniform_pick_would_have_the_most": round(extreme(topics, "most", True), 3) if differ else None}

        # is a kind of reteller picked for its style or for having fewer conditions?
        S["picked_by_whether_it_has_strictly_the_fewest_conditions_in_full"] = {}
        for o in labels:
            fewest = lambda r, o=o: all(r["off"][o]["code"]["full"] < r["off"][x]["code"]["full"] for x in labels if x != o)
            yes = [r["picked"] == o for r in recs if r["all_coded"] and fewest(r)]
            no = [r["picked"] == o for r in recs if r["all_coded"] and not fewest(r)]
            S["picked_by_whether_it_has_strictly_the_fewest_conditions_in_full"][o] = {
                "when_it_has": [sum(yes), len(yes)], "when_it_has_not": [sum(no), len(no)]}

        def state(ts, h, what, recs=recs):
            xs = []
            for r in (r for t in ts for r in recs if r["topic"] == t):
                if r["hop"] != h:
                    continue
                c = r["off"][r["picked"]]["code"]
                if what == "words":
                    xs.append(r["off"][r["picked"]]["words"])
                elif c:
                    xs.append(c[what] / 3 if what in ("present", "full") else c[what])
            return mean(xs)
        S["the_version_passed_on_by_hop"] = {
            h: {w: boot(topics, lambda ts, h=h, w=w: state(ts, h, w), rnd)
                for w in ("present", "full", "intact", "claim", "words")} for h in range(1, hops + 1)}
        states[sel] = state
        res["selectors"][sel] = S

        lines.append(f"\n== selector: {sel}   ({len(recs)} choices, {S['choices_with_all_three_versions_coded']} with all "
                     f"three versions coded; chains by hop {list(S['chains_by_hop'].values())}; 95% over topics, too narrow)")
        lines.append("picked, by kind of reteller: " + ", ".join(f"{o} {show(S['share_of_choices_by_kind_of_reteller'][o])}" for o in labels))
        lines.append(f"picked, by position shown: {S['share_of_choices_by_position_shown']}")
        d = S["picked_minus_mean_of_the_three_offered"]
        lines.append(f"picked minus mean offered: words {show(d['words'])}; conditions present {show(d['conditions_present_of_3'])}; "
                     f"in full {show(d['conditions_in_full_of_3'])}")
        d = S["when_the_offered_versions_differ_in_conditions_in_full"]
        lines.append(f"when the three differ in conditions in full ({d['choices']} choices): picked has the fewest "
                     f"{show(d['picked_has_the_fewest'])} (a uniform pick: {d['a_uniform_pick_would_have_the_fewest']}), the most "
                     f"{show(d['picked_has_the_most'])} (a uniform pick: {d['a_uniform_pick_would_have_the_most']})")
        lines.append("picked when it has strictly the fewest conditions in full / when it has not: " + "; ".join(
            f"{o} {v['when_it_has'][0]} of {v['when_it_has'][1]} / {v['when_it_has_not'][0]} of {v['when_it_has_not'][1]}"
            for o, v in S["picked_by_whether_it_has_strictly_the_fewest_conditions_in_full"].items()))
        lines.append("hop  present               in full               intact                claim                 words")
        for h in range(1, hops + 1):
            st = S["the_version_passed_on_by_hop"][h]
            lines.append(f"{h:>3}  " + " ".join(f"{show(st[w]):<21}" for w in ("present", "full", "intact", "claim", "words")))

    res["contrasts_at_the_last_hop"] = {}
    for a, b in (("spread", "inform"), ("spread", "random"), ("inform", "random")):
        if a in states and b in states:
            def contrast(ts, w, a=a, b=b):
                x, y = states[a](ts, hops, w), states[b](ts, hops, w)
                return None if x is None or y is None else x - y
            res["contrasts_at_the_last_hop"][f"{a}_minus_{b}"] = {
                w: boot(topics, lambda ts, w=w: contrast(ts, w), rnd) for w in ("present", "full", "intact", "claim", "words")}
            lines.append(f"\n{a} minus {b} at hop {hops}: " +
                         "; ".join(f"{w} {show(d)}" for w, d in res["contrasts_at_the_last_hop"][f"{a}_minus_{b}"].items()))

    base = os.path.join(HERE, "llm", "cli_run")
    if os.path.exists(os.path.join(base, "judgments.jsonl")) and "dryrun" not in run_dir:
        R7, J7 = s7.load_run(base)
        res["without_selection_in_simulation_7"] = {}
        for o in sorted({x.split("#")[0] for x in labels}):
            js = [J7[k] for k, r in R7.items() if k in J7 and r["arm"] == o and r["hop"] == min(hops, 6)]
            if js:
                res["without_selection_in_simulation_7"][o] = {
                    "hop": min(hops, 6),
                    "present": round(sum(present(s) for j in js for s in j["own"]) / (3 * len(js)), 3),
                    "full": round(sum(s == "kept" for j in js for s in j["own"]) / (3 * len(js)), 3)}
        lines.append(f"without selection, simulation 7: {res['without_selection_in_simulation_7']}")

    os.makedirs(OUT, exist_ok=True)
    json.dump(res, open(os.path.join(OUT, f"{tag}.json"), "w"), indent=1)
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        sels = list(res["selectors"])
        fig, axes = plt.subplots(1, 3, figsize=(18, 4.8))
        w = 0.8 / max(len(sels), 1)
        hs = list(range(1, hops + 1))
        for i, sel in enumerate(sels):
            d = res["selectors"][sel]["share_of_choices_by_kind_of_reteller"]
            axes[0].bar([x + i * w for x in range(3)], [d[o]["value"] for o in labels], w, label=sel)
            for ax, what in ((axes[1], "present"), (axes[2], "full")):
                st = [res["selectors"][sel]["the_version_passed_on_by_hop"][h][what] for h in hs]
                if all(x["value"] is not None for x in st):
                    ax.plot([0] + hs, [1] + [x["value"] for x in st], "o-", label=sel)
        axes[0].axhline(1 / 3, color="grey", lw=1, ls=":")
        axes[0].set_xticks([x + 0.4 - w / 2 for x in range(3)]); axes[0].set_xticklabels(labels)
        axes[0].set_title("which reteller's version was picked (dotted: no preference)", fontsize=9)
        axes[1].set_title("conditions still present in the version passed on", fontsize=9)
        axes[2].set_title("conditions kept in full in the version passed on", fontsize=9)
        for ax in axes:
            ax.set_ylim(-0.05, 1.05); ax.legend(fontsize=8)
        for ax in axes[1:]:
            ax.set_xlabel("hops")
        fig.suptitle("Simulation 8, selection: three versions offered at each hop, one passed on")
        fig.tight_layout(); fig.savefig(os.path.join(OUT, f"{tag}.png"), dpi=110)
    except Exception as e:                               # noqa: BLE001
        print(f"(no figure: {e})")
    return res, "\n".join(lines)


# ====================================================================================== main
def print_smoke(ldir, sdir, pdir):
    """What the coder and the selector actually answered, for a person to read."""
    print("\n--- what came back (read these before a larger run) ---")
    R = load_rows(os.path.join(ldir, "retellings.jsonl"))
    J = load_rows(os.path.join(ldir, f"judgments_{coder_stamp()}.jsonl"))
    for k, j in J.items():
        v = versions(R[k]["topic"])
        print(f"\n[line-up] {k}\n  retelling: {R[k]['text']}\n  claim present: {j['claim']}")
        for s in range(3):
            print(f"  condition {s + 1}: fits {' | '.join(v[s][x] for x in j['fits'][s])}" + ("   (changed)" if j["changed"][s] else ""))
    for k, c in load_rows(os.path.join(pdir, f"codings_{coder_stamp()}.jsonl")).items():
        print(f"\n[pilot] {k}\n  text: {c['text']}\n  lists {c['fits']} changed {c['changed']} claim {c['claim']}")
    for d, f in ((ldir, f"judgments_{coder_stamp()}.jsonl"), (pdir, f"codings_{coder_stamp()}.jsonl")):
        for k, u in load_rows(unusable_path(os.path.join(d, f))).items():
            print(f"\n[no usable reply] {k}: {u.get('replies')}")
    SR, SP = load_rows(os.path.join(sdir, "retellings.jsonl")), load_rows(os.path.join(sdir, "picks.jsonl"))
    for k, p in SP.items():
        print(f"\n[selection] {k}: reply {p['reply']!r} -> picked {p['picked']}")
        for i, o in enumerate(p["order"]):
            print(f"  {i + 1}. ({o}) {SR[k + '|' + o]['text']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--part", default="pilot", choices=("pilot", "lineup", "selection", "all"))
    ap.add_argument("--arms", default=",".join(LINEUP_ARMS), help="line-up: arms of simulation 7, comma-separated")
    ap.add_argument("--chains", type=int, default=2, help="line-up: chains per source per arm")
    ap.add_argument("--hops", type=int, default=16, help="line-up: hops")
    ap.add_argument("--judge-hops", default=JUDGE_HOPS, help="line-up: hops to code, or 'all'")
    ap.add_argument("--no-pilot", action="store_true", help="line-up: start although the coder has not passed the pilot")
    ap.add_argument("--selectors", default="spread,inform,random", help="selection: spread, inform, random")
    ap.add_argument("--offered", default=OFFERED, help="selection: the three arms whose versions are offered")
    ap.add_argument("--sel-chains", type=int, default=2, help="selection: chains per original for spread and inform")
    ap.add_argument("--random-chains", type=int, default=1, help="selection: chains per original for random")
    ap.add_argument("--sel-hops", type=int, default=6, help="selection: hops")
    ap.add_argument("--topics", default="1,2,3,4,5,6,7,8")
    ap.add_argument("--workers", type=int, default=4, help="model calls in parallel")
    ap.add_argument("--reteller-model", default="haiku")
    ap.add_argument("--judge-model", default="sonnet")
    ap.add_argument("--selector-model", default=None, help="default: the reteller model")
    ap.add_argument("--smoke", action="store_true", help="tiny run of all parts, printed in full")
    ap.add_argument("--dry-run", action="store_true", help="no model calls")
    ap.add_argument("--analyze", action="store_true", help="only analyse what is on disk")
    ap.add_argument("--yes", action="store_true", help="do not ask before starting")
    args = ap.parse_args()
    args.selector_model = args.selector_model or args.reteller_model

    selftest()
    suffix = ""
    sources = list(SOURCES)
    if args.smoke:
        args.part, args.arms, args.chains, args.hops, args.judge_hops, args.topics = "all", "careful10", 1, 2, "all", "1"
        args.selectors, args.sel_chains, args.sel_hops = "spread", 1, 2
        sources, suffix = ["O", "N1", "F1"], "_smoke"
    if args.dry_run:
        suffix += "_dryrun"
    arms = [a for a in args.arms.split(",") if a]
    sels = [s for s in args.selectors.split(",") if s]
    for a in arms:
        if a not in ARMS:
            sys.exit(f"unknown arm {a}; choose from {', '.join(ARMS)}")
    for s in sels:
        if s not in SELECTORS:
            sys.exit(f"unknown selector {s}; choose from {', '.join(SELECTORS)}")
    labels = offered_labels(args.offered)
    topics = [int(t) for t in args.topics.split(",")]
    jhops = list(range(1, args.hops + 1)) if args.judge_hops == "all" else \
        sorted({int(h) for h in args.judge_hops.split(",") if int(h) <= args.hops})
    variants = "A" if args.smoke else "AB"
    offered_tag = "" if args.offered == OFFERED else "_" + "-".join(a for a in args.offered.split(",") if a)
    pdir, ldir, sdir = (os.path.join(HERE, "llm", n + suffix) for n in
                        ("s8_pilot", "s8_lineup", "s8_selection" + offered_tag))
    do_p, do_l, do_s = (args.part in (x, "all") for x in ("pilot", "lineup", "selection"))
    rstamp, cstamp, sstamp = retell_stamp(), coder_stamp(), selection_stamp(labels)
    quick = args.dry_run or args.smoke

    if not args.analyze:
        caller = StoppableCaller(args.dry_run)
        plan = []
        if do_p:
            os.makedirs(pdir, exist_ok=True)
            pc = os.path.join(pdir, f"codings_{cstamp}.jsonl")       # one file per version of the coder
            end_with_newline(pc)
            pu = unusable_path(pc)
            end_with_newline(pu)
            PC, PU = load_rows(pc, cstamp, strict=True), load_rows(pu, cstamp, strict=True)
            pitems = pilot_items(args.dry_run, args.smoke)
            plan.append(sum(i[0] not in PC and not given_up(PU, i[0]) for i in pitems))
            print(f"pilot: {len(pitems)} texts to code; {plan[-1]} still to do")
        if do_l:
            if not quick and not args.no_pilot and not (do_p and plan[0]):
                pres = analyze_pilot(pdir, "s8_pilot" + suffix, False, False)[0]
                if pres.get("passed") and pres.get("coder_models") != [args.judge_model]:
                    sys.exit(f"line-up: the pilot was passed by the coder model {pres.get('coder_models')}, "
                             f"not by --judge-model {args.judge_model}")
                if not pres.get("passed"):
                    sys.exit("line-up: the coder with its present instructions has not passed the pilot "
                             "(run the script with no --part, read out/s8_pilot_summary.txt). "
                             "--no-pilot starts anyway.")
            if not quick and not args.no_pilot and do_p and plan[0]:
                sys.exit("run the pilot on its own first (no --part), read it, then run the line-up")
            os.makedirs(ldir, exist_ok=True)
            lr, lj = os.path.join(ldir, "retellings.jsonl"), os.path.join(ldir, f"judgments_{cstamp}.jsonl")
            lu = unusable_path(lj)
            end_with_newline(lr), end_with_newline(lj), end_with_newline(lu)
            LR, LJ, LU = load_rows(lr, rstamp, strict=True), load_rows(lj, cstamp, strict=True), load_rows(lu, cstamp, strict=True)
            for D in (LJ, LU):
                for k in [k for k, j in D.items() if k not in LR or j.get("text_hash") != sha(LR[k]["text"])]:
                    del D[k]                                # a coding of a text that changed is done again
            ltodo = [(a, t, s, c) for a in arms for t in topics for s in sources for c in range(1, args.chains + 1)]
            lkeys = [lkey(a, t, s, c, h) for a, t, s, c in ltodo for h in range(1, args.hops + 1)]
            jkeys = [lkey(a, t, s, c, h) for a, t, s, c in ltodo for h in jhops]
            plan.append(sum(k not in LR for k in lkeys) + sum(k not in LJ and not given_up(LU, k) for k in jkeys))
            print(f"line-up: {len(lkeys)} retellings wanted, {sum(k not in LR for k in lkeys)} to make; "
                  f"{len(jkeys)} codings wanted (hops {', '.join(map(str, jhops))}), {sum(k not in LJ and not given_up(LU, k) for k in jkeys)} to do")
        if do_s:
            os.makedirs(sdir, exist_ok=True)
            sr, sj, sp = (os.path.join(sdir, n) for n in ("retellings.jsonl", "judgments.jsonl", "picks.jsonl"))
            for f in (sr, sj, sp):
                end_with_newline(f)
            SR, SJ, SP = (load_rows(f, sstamp, strict=True) for f in (sr, sj, sp))
            for k in [k for k, j in SJ.items() if k not in SR or j.get("text_hash") != sha(SR[k]["text"])]:
                del SJ[k]
            stodo = [(s, t, v, c) for s in sels for t in topics for v in variants
                     for c in range(1, (args.random_chains if s == "random" else args.sel_chains) + 1)]
            skeys = [skey(s, t, v, c, h, o) for s, t, v, c in stodo for h in range(1, args.sel_hops + 1) for o in labels]
            pkeys = [skey(s, t, v, c, h) for s, t, v, c in stodo for h in range(1, args.sel_hops + 1)]
            n_pick = sum(k not in SP and not k.startswith("random|") for k in pkeys)
            plan.append(sum(k not in SR for k in skeys) + sum(k not in SJ for k in skeys) + n_pick)
            print(f"selection: {len(skeys)} retellings wanted; {sum(k not in SR for k in skeys)} to make, "
                  f"{sum(k not in SJ for k in skeys)} to code, {n_pick} choices to ask for")
        if not args.dry_run and sum(plan):
            caller.probe(args.reteller_model)
            print("the `claude` command answers; flags used:", " ".join(repr(f) for f in caller.flags) or "(none)")
            if caller.flags != s7.FLAG_SETS[0]:
                print("  note: these are not the first set of flags tried; settings or tools of this machine may be "
                      "visible to the model. They are recorded in run_info.jsonl.")
            info = {"started": time.strftime("%Y-%m-%d %H:%M:%S"), "reteller_model": args.reteller_model,
                    "judge_model": args.judge_model, "selector_model": args.selector_model,
                    "flags": caller.flags, "calls_planned": sum(plan), "retell_stamp": rstamp, "coder_stamp": cstamp,
                    "selection_stamp": sstamp, "materials": materials_hash(), "held_out_probes": probes2_hash(),
                    "offered": labels,
                    "argv": sys.argv[1:]}
            for d, on in ((pdir, do_p), (ldir, do_l), (sdir, do_s)):
                if on:
                    with open(os.path.join(d, "run_info.jsonl"), "a") as f:
                        f.write(json.dumps(info) + "\n")
            if not args.yes and not args.smoke:
                if input(f"Start about {sum(plan)} model calls? [y/N] ").strip().lower() != "y":
                    sys.exit("stopped")
        ex = cf.ThreadPoolExecutor(args.workers)
        try:
            if do_p:
                progress("pilot codings", [ex.submit(judge_pilot, caller, args, i, pc, PC, cstamp, pu, PU) for i in pitems])
            if do_l:
                progress("line-up chains", [ex.submit(run_lineup_chain, caller, args, LR, lr, rstamp, *x) for x in ltodo])
                progress("line-up codings", [ex.submit(judge_lineup, caller, args, LR[k], lj, LJ, cstamp, lu, LU) for k in jkeys if k in LR])
            if do_s:
                progress("selection chains", [ex.submit(run_selection_chain, caller, args, SR, SP, sr, sp, sstamp, labels, *x) for x in stodo])
                progress("selection codings", [ex.submit(judge_selection, caller, args, SR[k], sj, SJ, sstamp) for k in skeys if k in SR])
        except BaseException as e:               # Ctrl-C, or anything else: stop spending calls
            STOP.set()
            print("\nstopping: waiting for the calls in flight, cancelling the rest. Run again to continue.", flush=True)
            ex.shutdown(wait=True, cancel_futures=True)
            if isinstance(e, KeyboardInterrupt):
                sys.exit(1)
            raise
        ex.shutdown(wait=True)
        if stats["failed"]:
            print(f"{stats['failed']} calls failed after retries; run the script again to fill the gaps")
        print(f"model calls: {stats['calls']}; cost reported by the CLI: ${stats['cost']:.2f}")

    out = []
    if do_p:
        out.append(analyze_pilot(pdir, "s8_pilot" + suffix, args.dry_run, args.smoke)[1])
    if do_l:
        out.append(analyze_lineup(ldir, "s8_lineup" + suffix, args.dry_run)[1])
    if do_s:
        out.append(analyze_selection(sdir, "s8_selection" + offered_tag + suffix, labels)[1])
    text = "\n\n".join(out)
    tag = "s8" + suffix + ("" if args.part == "all" else "_" + args.part)
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, f"{tag}_summary.txt"), "w").write(text + "\n")
    print("\n" + text)
    if args.smoke and not args.analyze:
        print_smoke(ldir, sdir, pdir)
    print(f"\nWritten: out/{tag}_summary.txt and out/s8_*{suffix}.json / .png; rows in llm/s8_*{suffix}/")


if __name__ == "__main__":
    main()
