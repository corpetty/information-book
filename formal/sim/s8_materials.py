"""Simulation 8, materials for the hard line-up.

Simulation 7 asked which of two variants a retelling came from, and the two shared no
condition, so one surviving condition was enough and the answer was always right. Here the
candidates differ in ONE condition.

For each of the eight topics the base text is variant A of simulation 6 (same claim, same
three conditions, same order). Each condition slot has three versions:

  0  the original condition of variant A
  1  a NEAR version, written below. Either "numeric": the same condition with another
     number or amount ("over 75" for "over 65"), so that a vaguer wording ("older adults")
     covers both. Or "categorical": another member of the same category ("rats" for
     "mice", "east side" for "north side"), where a vaguer wording may or may not exist.
     NEAR_KIND says which; the analysis reports the two apart.
  2  a FAR version: a different condition of the same kind. It is the condition of the
     same slot in variant B, except in three places (FAR_OVERRIDE) where variant B's
     condition contradicted the rest of the text or differed from the original only in a
     number.

There are seven source texts per topic: the original O, and N1, N2, N3, F1, F2, F3, each of
which replaces one slot by its near or far version. Everything is invented.
"""
import hashlib

from s6_materials import TOPICS

NEAR = [
    ["The study only included adults over 75.",
     "It was a small trial of 84 people that ran for six months.",
     "The drop was about 5 points, and only in people not taking medication."],
    ["So far this has only been tested in rats.",
     "The dose was the equivalent of twelve cups a day.",
     "The effect wore off after about six hours."],
    ["The evidence comes from one call-centre company in India.",
     "Only staff picked by their managers to work from home were included.",
     "The gain was 30 percent and came mostly from taking fewer breaks."],
    ["This holds only for drivers coming from the east side.",
     "The measurements were taken during a bank-holiday week.",
     "The saving averages six minutes."],
    ["The benefit was found only in people who were underweight to begin with.",
     "It comes from pooling 9 small trials of mixed quality.",
     "It amounts to one fewer cold a year for every 12 people."],
    ["The children in the study already went to an after-school reading club.",
     "The app was tested for ten weeks.",
     "It improved spelling but not understanding of stories."],
    ["This was observed in greenhouse colonies.",
     "The doses were three times what bees meet in fields.",
     "It reduced honey stores but did not kill colonies."],
    ["The firms in the trial had all been chosen by the organisers.",
     "The comparison group was a single firm.",
     "Weekly hours only fell from 38 to 36."],
]

# n: the near version differs in a number or amount; c: it is another member of a category
NEAR_KIND = ["nnn", "cnn", "ccn", "ccn", "cnn", "cnc", "cnc", "ccn"]

# (topic, slot), both 1-based: a far version that replaces variant B's
FAR_OVERRIDE = {
    # B has "2 percent on a single word-list test", which mice do not take
    (2, 3): "The improvement showed up in only one of the five mazes used.",
    # B has "twenty minutes", the original condition with another number
    (4, 3): "The saving shows up only on weekday mornings.",
    # B has "one season in two English counties", which laboratory colonies are not in
    (7, 2): "The colonies were followed for only three weeks.",
}

SOURCES = ("O", "N1", "N2", "N3", "F1", "F2", "F3")


def slots_of(src):
    """Which version (0, 1 or 2) each of the three slots holds in source `src`."""
    s = [0, 0, 0]
    if src != "O":
        s[int(src[1]) - 1] = 1 if src[0] == "N" else 2
    return tuple(s)


def versions(topic):
    """topic is 1-based. Returns [[orig, near, far] for each of the three slots]."""
    _, a, b = TOPICS[topic - 1]
    return [[a[s], NEAR[topic - 1][s], FAR_OVERRIDE.get((topic, s + 1), b[s])] for s in range(3)]


def near_kind(topic, slot):
    """'numeric' or 'categorical'; topic 1-based, slot 0-based."""
    return {"n": "numeric", "c": "categorical"}[NEAR_KIND[topic - 1][slot]]


def claim_of(topic):
    return TOPICS[topic - 1][0]


def source_text(topic, src):
    claim = claim_of(topic)
    v = versions(topic)
    conds = [v[s][k] for s, k in enumerate(slots_of(src))]
    claim_first = (topic - 1) % 2 == 0          # as for variant A in simulation 6
    return " ".join([claim] + conds if claim_first else conds + [claim])


def materials_hash():
    """Changes whenever any source text or version changes; stored with every row."""
    blob = "\n".join(source_text(t, s) for t in range(1, len(TOPICS) + 1) for s in SOURCES)
    return hashlib.sha256(blob.encode()).hexdigest()[:10]


# Hand-written retellings for the coder pilot, each probing one slot (1-based) of one topic.
#   "blurred": the detail is vaguer and covers the original and the near version, not the
#              far one; the coder should list exactly those two
#   "altered": the detail is stated with a specific that is in none of the three versions
#              and lies between the original and the near one; the coder should flag it as
#              changed and list the original, the near version or both, never the far one
#   "dropped": the detail is not there at all; the coder should list all three
# In every probe the other two conditions are stated as in the original.
PROBES = [
    (1, 1, "blurred", "A daily twenty-minute walk lowers blood pressure, though only older adults were studied, in a small trial of 48 people over six weeks, and the drop was about 3 points in people not taking medication."),
    (1, 3, "altered", "A daily twenty-minute walk lowers blood pressure. Only adults over 65 were studied, in a small six-week trial of 48 people, and the drop was about 4 points, only in people not taking medication."),
    (2, 2, "blurred", "Coffee improves memory, but so far only in mice, at a very high dose, and the effect wore off after about two hours."),
    (2, 3, "altered", "Coffee improves memory, but it has only been tested in mice at the equivalent of eight cups a day, and the effect wore off after about four hours."),
    (3, 3, "blurred", "Working from home raises productivity, according to one call-centre company in China where only volunteers were included; there was a gain, mostly from taking fewer breaks."),
    (3, 1, "altered", "Working from home raises productivity by 13 percent, mostly through fewer breaks, at one call-centre company in Vietnam where only volunteers took part."),
    (4, 3, "blurred", "The new bridge has cut commuting times by a few minutes, but only for drivers from the north side, and it was measured during the school holidays."),
    (4, 1, "altered", "The new bridge has cut commuting times by four minutes on average, measured in the school holidays, and only for drivers coming from the south side."),
    (5, 2, "blurred", "Vitamin D supplements prevent colds, but only in people who were deficient to begin with; the evidence pools a number of small trials of mixed quality, and it amounts to one fewer cold a year for every 30 people."),
    (5, 3, "altered", "Vitamin D supplements prevent colds in people who were deficient to begin with, by one fewer cold a year for every 20 people, according to 25 small pooled trials of mixed quality."),
    (6, 2, "blurred", "The reading app helps children learn to read, but the children already had a private tutor, it was tested for a matter of weeks, and it improved letter recognition, not understanding of stories."),
    (6, 2, "altered", "The reading app helps children learn to read. The children already had a private tutor, the test ran for six weeks, and it improved letter recognition but not understanding of stories."),
    (7, 2, "blurred", "The pesticide harms bees, but this was in laboratory colonies at doses well above what bees meet in fields, and it shortened foraging trips without killing colonies."),
    (7, 2, "altered", "The pesticide harms bees: in laboratory colonies, at doses five times what bees meet in fields, it shortened foraging trips but did not kill colonies."),
    (8, 3, "blurred", "A four-day week reduces burnout, but the firms had all volunteered, there was no comparison group, and weekly hours fell only slightly."),
    (8, 3, "altered", "A four-day week reduces burnout, though the firms had all volunteered, there was no comparison group, and weekly hours only fell from 38 to 35."),
    (2, 1, "blurred", "Coffee improves memory, but this has only been shown in rodents, at the equivalent of eight cups a day, and the effect wore off after about two hours."),
    (3, 1, "blurred", "Working from home raises productivity by 13 percent, mostly through fewer breaks, at one Asian call-centre company where only volunteers took part."),
    (5, 3, "dropped", "Vitamin D supplements prevent colds, but only in people who were deficient to begin with, according to 25 small pooled trials of mixed quality."),
    (8, 2, "dropped", "A four-day week reduces burnout, though the firms had all volunteered and weekly hours only fell from 38 to 34."),
]


def check():
    """The seven sources of a topic are distinct texts, the three versions of a slot are
    distinct sentences, and the original is exactly variant A of simulation 6."""
    from s6_materials import text
    assert len(NEAR) == len(NEAR_KIND) == len(TOPICS)
    for t in range(1, len(TOPICS) + 1):
        for vs in versions(t):
            assert len(set(vs)) == 3, (t, vs)
        texts = [source_text(t, s) for s in SOURCES]
        assert len(set(texts)) == len(SOURCES), t
        assert source_text(t, "O") == text(t - 1, "A")[0], t
    for t, s, kind, txt in PROBES:
        assert 1 <= t <= len(TOPICS) and 1 <= s <= 3 and kind in ("blurred", "altered", "dropped")
        assert not any(v in txt for v in versions(t)[s - 1]), (t, s)


check()

if __name__ == "__main__":
    import sys
    for t in range(1, len(TOPICS) + 1):
        print(f"\n== topic {t}: {claim_of(t)}")
        for s, vs in enumerate(versions(t)):
            print(f"  slot {s + 1} (near is {near_kind(t, s)})\n    original: {vs[0]}\n    near:     {vs[1]}\n    far:      {vs[2]}")
        if "--texts" in sys.argv:
            for src in SOURCES:
                print(f"  {src}: {source_text(t, src)}")
    n = [len(source_text(t, s).split()) for t in range(1, 9) for s in SOURCES]
    kinds = [near_kind(t, s) for t in range(1, 9) for s in range(3)]
    print(f"\n{len(n)} source texts; words min/mean/max: {min(n)} / {sum(n) / len(n):.1f} / {max(n)}")
    print(f"near versions: {kinds.count('numeric')} numeric, {kinds.count('categorical')} categorical; "
          f"materials hash {materials_hash()}")
