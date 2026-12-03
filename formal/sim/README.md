# Simulations of the retelling model

Eight simulations around [`Complexity/Lossy.lean`](../Complexity/Lossy.lean) and
[`Complexity/Noisy.lean`](../Complexity/Noisy.lean). The theorems there are bounds. These
runs show where the bounds are tight, where they are silent, what happens in settings that
are not formalized (trees, many routes), and whether the experiments proposed for the book
could tell the models apart. The last three use a language model as the reteller. None of
them is evidence about how people retell things.

Run any of them with `python3 s1_tightness.py` and so on (numpy, scipy, matplotlib). Numbers
land in `out/*.json`, figures in `out/*.png`. Random seeds are fixed. Simulation 5 reads the
book's own text, so its numbers change when the book does.

Vocabulary: a *hop* is one retelling; the *advantage* between two originals is how much
better than chance the best test on the outcome tells which one was sent (1 is certainty,
0 is nothing); a hop's *one-hop constant* is its worst advantage over all pairs of inputs.

## What came out, in short

| | Question | Answer |
|---|---|---|
| 1 | How loose is the proved law "advantage after n hops ≤ product of one-hop constants"? | Exact for the fading hop. Silent for hops that change ideas only locally once the space of ideas is large: there the one-hop constant is 1, yet distinguishability does decay, slowly, at a rate set by the size of the idea space |
| 2 | Do distance from the original and distinguishability move together? | No. Forgetting makes distance level off while distinguishability collapses, equally for all pairs. Drift makes distance creep up while close originals are confused within a hop or two and distant ones stay apart for a long time |
| 3 | What does redundancy buy against depth? | For one receiver, the routes needed to hold the line grow like c^(−2n) or c^(−n) with depth n. On a tree, simulation is consistent with the threshold reported in the literature for the two-idea case (branching above 1/c²), without locating it; when the fallback can never pass for the original the threshold is branching above 1/c |
| 4 | Can the proposed experiments separate the models, and how big must they be? | Noisy people and one particular mix of fixed people give the same curve; rerunning the same chain separates them. A 30-chain caveat pilot sees a retention gap of 0.2 per hop, not one of 0.1 |
| 5 | What does the budget-against-tolerance curve look like for real text? | With a lexical distance the budget rises steadily across the usable range of tolerance, about one bit per 0.05. The book's claims need fewer balls than unstructured points, provably so at tolerance 0.2 and below |
| 6 | What does a language model do as reteller? (pilot, 160 retellings) | It cuts the text at the first retelling and is noisy, not a fixed function. Conditions survived about as well as the claim. Its "erosion that stops after two hops" recurred at 20 words in the larger run and did not hold at a tighter limit or under other instructions |
| 7 | The same with 1,440 retellings, three word limits and two other instructions | With words to spare almost no condition disappears in six hops (none at 40 words, 3 of 144 at 20), though some lose their specifics. Under a tight limit or a "punchy" instruction, a condition is lost at 2.6 to 2.8% per hop after the first and was still being lost at hops 4 to 6. In those two arms messages arriving intact fall to about one in ten, while by the coding the source stays identifiable in every one of the 1,440. The claim outlasts its conditions by 11 to 15 points there, and is never stripped of them. In one coder's sample, 16 of 150 retellings say something materially different from the source, 13 of them with every item still coded present; 11 of the 16 come from two originals |
| 8 | Does the advantage decay when the candidate sources differ in one condition, and what does choosing between versions do? | It decays. Over 16 hops a receiver choosing between the original and a sibling that differs in one condition goes from an advantage of 0.94 to 0.58 under `careful10` and from 0.97 to 0.77 under `punchy20` when the sibling's condition is a different one, and from 0.73 to 0.45 and 0.91 to 0.73 when it is a near one. Near and far pairs fall by the same factor per hop (about 0.97 and 0.985 in the two arms); near pairs are lower from the first retelling and stay lower by the same proportion, which was not what simulation 7 led one to expect. A slowing after hop 8 is suggested and not shown. The condition blurs or goes; it almost never turns into the sibling's. One chain of 224 was stopped at hop 5 by the provider's usage filter. The coder that made these codes passed its pilot at the second attempt, on its last answer where it gave two; the line-up's figures barely move on first answers. A second instrument, a reader forced to name the source among four, gives the same picture on the same retellings: the same factors, the same for near and far. In the selection part, a selector asked what would spread avoided the longest careful version, showed no preference for versions with fewer conditions, and its chains kept as many conditions as chains where the version was drawn by lot (0.92 present at hop 6 in both). Asked what it would want to be told, it took the longest careful version over half the time and its chains kept 0.99. So in this instrument choosing for spread cost nothing against no choosing, and choosing to be informed protected |

## 1. How loose is the product law? (`s1_tightness.py`)

![](out/s1_tightness.png)

True advantage for the worst pair of originals, computed exactly from matrix powers, against
`c^n` with `c` the one-hop constant, and against the asymptotic rate (second eigenvalue).

| hop | one-hop constant | second eigenvalue | true advantage at 10 hops | bound at 10 hops | hops until true advantage < 1/2 |
|---|---|---|---|---|---|
| fading, c = 0.9, 20 ideas | 0.90 | 0.90 | 0.349 | 0.349 | 7 |
| lazy cycle, 3 ideas, stay 0.9 | 0.90 | 0.854 | 0.211 | 0.349 | 6 |
| lazy cycle, 10 ideas | 1 | 0.983 | 0.997 | 1 | 55 |
| lazy cycle, 50 ideas | 1 | 0.9993 | 1.000 | 1 | more than 200 |
| drift on a line, 50 ideas, stay 0.8 | 1 | 0.9996 | 1.000 | 1 | more than 200 |
| random dense, 20 ideas | 0.68 | 0.21 | 0.000 | 0.022 | 2 |
| random sparse, 20 ideas | 1 | 0.66 | 0.053 | 1 | 5 |
| half fading (0.9), half drift, 50 ideas | 0.95 | 0.95 | 0.599 | 0.599 | 14 |

The bound was never exceeded. It is attained by the fading hop, and by the one mixture
tried here in which half the hop is a fade, because the fade sets the worst pair. It is far
from attained by a random dense hop, which also forgets in the library's sense. For hops
that only move ideas to neighbours, once the space is large enough that two ideas share no
neighbour (four or more on a cycle), the one-hop constant is 1 and the law says nothing;
what then governs loss is how long it takes to mix across the whole space of ideas, which
grows with that space. On three ideas the lazy cycle still contracts with 0.9
(`Noisy.lazyCycle_contracts`). The long-run rate is the second eigenvalue, which can be far
below the one-hop constant and is not what the theorem uses. This matches
`Noisy.lazyCycle_two_hops` and `Noisy.lazyFour_two_hops`.

## 2. Distance against distinguishability (`s2_distance.py`)

![](out/s2_distance.png)

Ideas on a line of 101 points, original at 30.

| reteller | expected distance at hops 1, 10, 100, 400 | advantage against an original 1 / 10 / 40 places away, at 10 hops | smallest separation still told apart (advantage ≥ 1/2) at hops 1, 10, 100 |
|---|---|---|---|
| fading to a uniform fallback, c = 0.9 | 2.9, 19, 29, 29 | 0.35 / 0.35 / 0.35 | 1, none, none |
| fading to one prototype, c = 0.9 | 4, 26, 40, 40 | 0.35 / 0.35 / 0.35 | 1, none, none |
| unbiased drift, stay 0.5 | 0.5, 1.8, 5.6, 11 | 0.18 / 0.97 / 1.00 | 1, 4, 10 |
| drift pulled to a prototype | 0.5, 2.4, 20, 40 | 0.18 / 0.98 / 1.00 | 1, 3, 10 |
| function: one step towards the prototype | 1, 10, 40, 40 | 1 / 1 / 1 | 1, 1, none (all merged on arrival) |

Three signatures that an experiment could look for:

- **Forgetting**: how well two originals can be told apart does not depend on how different
  they were. Distance from the original levels off early.
- **Drift**: close originals are confused within a hop or two (advantage 0.5 after one hop
  for neighbours, 0.18 after ten), distant ones stay apart; the separation that survives
  grows like the square root of the depth. Distance from the original grows slowly and
  keeps growing.
- **A fixed function**: every pair is all or nothing at every depth
  (`Noisy.detHop_dichotomy`). In the one function tried here, a step towards a prototype,
  pairs merge as they arrive at it.

A claim with and without one of its conditions is a pair of *close* originals. So drift
alone predicts that whether a condition was there is the first thing a reader can no longer
tell, with no separate mechanism for "keys". (Unbiased drift adds a condition as often as it
removes one, so this is about telling the versions apart, not about conditions vanishing.)
That is a suggestion from the model, not a finding.

## 3. Trees and several routes (`s3_trees.py`)

![](out/s3_trees.png)

**A whole generation of a tree**, every edge a fading hop on two ideas with a fair-coin
fallback. Advantage of the exact Bayes test on generation n (6,000 sampled trees per point,
standard error about 0.013), against one chain of the same depth:

| branching d, depth | d·c² = 0.5–0.6 | ≈ 0.85 | 1.0 | ≈ 1.2 | ≈ 1.5–1.7 | one chain, same depth and c |
|---|---|---|---|---|---|---|
| 2, depth 12 | 0.01 | 0.18 | 0.34 | 0.50 | 0.81 | 0.001 to 0.16 |
| 3, depth 8 | 0.03 | 0.22 | 0.36 | 0.49 | 0.78 | 0.001 to 0.08 |
| 4, depth 6 | 0.06 | 0.22 | 0.38 | 0.53 | 0.76 | 0.002 to 0.08 |

The rows at `d·c²` of 1.5 to 1.7 level off; the rows at 0.5 to 0.85 keep falling. At 1.0 and
at 1.2 the curves are still falling at the last depth simulated, so these runs are
consistent with a threshold at `d·c² = 1`, as reported in the literature for this two-idea,
fair-coin case, but they do not locate it. (The attribution is in the library's README and
is known to me only from summaries. None of this is machine-checked.) A plain majority vote
over the generation does almost as well as the exact test. What is retained is one bit,
which of two originals was sent, and only by pooling the whole generation: each single
member is still under `c^n`.

**When the fallback cannot imitate the original** (everything forgotten turns into
"something else"), one surviving copy proves which original was sent, and the advantage is
the survival probability of a branching process. Exact recursion: at `d·c = 0.9` it goes to
0, at `d·c = 1.1` it levels at 0.33 (d = 2), at `d·c = 1.41` at 0.83. The threshold is
`d·c = 1`, not `d·c² = 1`. For `c = 0.6` that is the difference between needing three
listeners per teller and needing two.

**k independent chains to one receiver**, each of n fading hops with c = 0.9, exact:

| depth | one route | two routes, fair-coin fallback | three routes, fair coin | two routes, fallback never gives the original | bound proved for two routes, `1 − (1 − a)²` | routes needed for advantage 1/2: fair coin / never |
|---|---|---|---|---|---|---|
| 5 | 0.590 | 0.590 | 0.783 | 0.832 | 0.832 | 1 / 1 |
| 10 | 0.349 | 0.349 | 0.502 | 0.576 | 0.576 | 3 / 2 |
| 20 | 0.122 | 0.122 | 0.182 | 0.228 | 0.228 | 31 / 6 |
| 30 | 0.042 | 0.042 | 0.064 | 0.083 | 0.083 | 253 / 17 |
| 40 | 0.015 | 0.015 | 0.022 | 0.029 | 0.029 | 2083 / 47 |

Two routes with a fair-coin fallback give exactly what one gives
(`Noisy.two_routes_no_gain_bool`), though a third route does help; the proved bound
(`Noisy.two_routes_le`) is exactly attained when the fallback never gives the original
(`Noisy.two_routes`). The number of routes needed to hold the line grows like `c^(−2n)` in
the first case and `c^(−n)` in the second. The second is now proved as a floor: `k` routes
through contracting hops allow advantage at most `1 − (1 − cⁿ)^k ≤ k cⁿ`
(`Noisy.routes_le_pow`), and fading hops whose fallback never gives the original attain it
(`Noisy.routes_fade`); the last column's second figure is the least `k` that formula
allows. Either way, redundancy has to grow exponentially
with depth.

## 4. What the proposed experiments can separate (`s4_design.py`)

![](out/s4_design.png)

- **Noisy people against a mix of fixed people.** The mix is the one in
  `Noisy.fade_eq_mixture`: a share c of people who repeat faithfully, the rest people who
  always say their own thing. Over 40,000 chains each (c = 0.8, ten ideas), the share ending
  on the original differs by at most 0.008 at any depth, and both follow
  `c^n + (1 − c^n)·ν(x)` (`Noisy.prob_fade_self`): it falls to a floor, not to zero. Nothing
  here covers a crowd of retellers who each compress in a different way.
- **Rerunning the same chain of people on the same original** (depth 6, c = 0.8, ten
  ideas). Two reruns end the same in 16% of chains when everyone is noisy, 32%, 50%, 73%
  when a quarter, half, three quarters of people are fixed, and always when all are. So
  reruns can estimate how much of the randomness is in who the retellers are.
- **How many chains to see anything at depth n.** A power calculation, not a simulation:
  the smallest number of chains for which an exact one-sided binomial test at 5% detects,
  with 80% power, that receivers pick the original out of a two-way line-up more often than
  chance.

  | | depth 1 | 3 | 6 | 10 |
  |---|---|---|---|---|
  | c = 0.9 | 8 | 11 | 23 | 51 |
  | c = 0.7 | 13 | 53 | 448 | 7,758 |

- **The caveat-loss pilot** ([`content/experiments/caveat-loss-per-hop.md`](../../content/experiments/caveat-loss-per-hop.md),
  about 30 finding-chains, three conditions each, claims retained at 0.9 per hop). Power of
  a one-sided test at 2.5% to see that conditions are lost faster:

  | finding-chains | hops | conditions 0.8 | 0.7 | 0.6 |
  |---|---|---|---|---|
  | 10 | 2 / 3 | 0.13 / 0.19 | 0.40 / 0.57 | 0.74 / 0.86 |
  | 30 | 2 / 3 | 0.39 / 0.54 | 0.90 / 0.97 | 1.00 / 1.00 |
  | 100 | 2 / 3 | 0.91 / 0.98 | 1.00 / 1.00 | 1.00 / 1.00 |

  Loss concentrated at the first hop (0.6, then 0.85) is told from constant loss with
  power 0.98 at 30 chains, with a false-alarm rate of 5%.

  These powers assume every condition is lost independently. If conditions of one finding
  are lost together, the real power is lower.

## 5. Covering numbers of real text (`s5_covering.py`)

![](out/s5_covering.png)

`Lossy.exists_relay_iff` says the least budget that lands every idea of a set within a
tolerance is `floor(log2 N)`, with `N` the covering number at that tolerance, centres
allowed anywhere. The model does not supply `N`. Here it is bracketed for 257 claims and
2,573 sentences of this book, with a **lexical** distance (tf-idf, 50 dimensions, angle
scaled to 0–1). Two sentences that say the same thing in different words are far apart
under it, so this is a stand-in. Most pairs of claims sit between 0.37 and 0.53 apart, so
the usable range of tolerance is narrow.

The inputs are the book's current text, so these numbers move whenever the book is edited;
the table is from the text as committed with this report. The claim candidates come from
`data/claim-candidates.jsonl`, a generated file that is not in the repository (`make
harvest` creates it); without it the script uses the 43 canonical claims only.

For the 257 claims and for 257 random directions in the same 50 dimensions: a lower bound
(a packing), an upper bound with centres restricted to the texts, and an upper bound with
centres anywhere.

| tolerance | claims: at least | at most, centres among texts | at most, centres anywhere | bits between | random: at least | at most, among | at most, anywhere |
|---|---|---|---|---|---|---|---|
| 0.5 | 1 | 4 | 1 | 0 | 1 | 6 | 2 |
| 0.45 | 1 | 17 | 2 | 0 – 1 | 1 | 23 | 5 |
| 0.4 | 1 | 37 | 6 | 0 – 2 | 1 | 110 | 12 |
| 0.35 | 1 | 72 | 14 | 0 – 3 | 1 | 242 | 26 |
| 0.3 | 1 | 106 | 26 | 0 – 4 | 2 | 256 | 52 |
| 0.25 | 4 | 152 | 43 | 2 – 5 | 6 | 257 | 97 |
| 0.2 | 37 | 194 | 75 | 5 – 6 | 110 | 257 | 152 |
| 0.15 | 106 | 222 | 128 | 6 – 7 | 256 | 257 | 256 |
| 0.1 | 194 | 243 | 198 | 7 | 257 | 257 | 257 |
| exact | 257 | | | 8 | 257 | | |

For the 2,573 sentences only the first two bounds were computed: at tolerance 0.3 between 1
and 578 balls (0 to 9 bits), at 0.2 between 52 and 1,902 (5 to 10 bits), at 0.15 between
578 and 2,256 (9 to 11 bits); exact landing needs 11 bits.

The brackets are wide: the lower bound is only good to a factor of two in the tolerance.
Two things can still be said. The upper curve with centres anywhere rises by about one bit
for every 0.05 of tolerance across the whole usable range; an earlier version of this
report called the curve a cliff, which was an artefact of restricting centres to the texts.
And the real claims are more compressible than unstructured points: at tolerance 0.2 they
need at most 75 balls where random directions need at least 110, and at 0.15 at most 128
against at least 256. Above 0.2 the upper bounds differ by about a factor of two but the
brackets overlap, so nothing is proved there. A distance measured on readers could look
quite different; that measurement is what the exchange-rate theorem is waiting for.

## 6. A language model as reteller (`s6_materials.py`, `s6_prepare_judging.py`, `s6_analyze.py`)

![](out/s6_llm_chains.png)

A pilot. Eight invented findings, each in two variants that share a headline claim and
differ in three conditions (who it was shown for; how strong the evidence is, or under what
circumstances; how big or limited the effect is). Each original (26 to 43 words) went down
two chains of five retellings: 32 chains, 160 retellings.

How the calls were made matters for what the numbers mean. The chains ran in four batches
of eight (one batch per variant and replicate). At each hop, one fresh small model (Claude
Haiku) was given the eight previous versions of its batch and asked to pass each on in its
own words in at most 20 words; it saw nothing else. So the independent units are 4 batches
× 5 hops, not 32 chains, and style within a batch and hop is shared (in one batch six of
eight versions at hop 5 are verbatim copies, in another none at hop 4). A larger model
(Claude Sonnet), blind to depth and chain, judged which variant each retelling came from
and coded the claim and each condition as kept, weakened or dropped. There was one coder.
Texts and codings are in `llm/`.

| | hop 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| mean length in words (original 33) | 18.6 | 17.8 | 16.9 | 16.7 | 16.8 |
| word overlap with the previous version | 0.38 | 0.74 | 0.80 | 0.72 | 0.84 |
| copied word for word from the previous version | 0% | 13% | 19% | 13% | 31% |
| source variant identified (of 32) | 32 | 31 | 32 | 32 | 32 |
| claim coded present (of 32) | 29 | 29 | 30 | 30 | 29 |
| conditions present (of 96) | 92 | 89 | 87 | 88 | 87 |
| conditions kept in full (of 96) | 85 | 80 | 72 | 71 | 70 |
| per-hop retention of conditions that were still there | 0.96 | 0.97 | 0.97 | 1.00 | 0.99 |

- **The cut comes at the first hop; the erosion goes on for two more.** Length drops from
  33 words to 19 at the first hop, where the budget bites, and the wording changes most
  there. All three losses of a claim are at the first hop. Conditions, though, are lost at
  the same rate at hops 2 and 3 as at hop 1 (4, 3 and 3 of those still present), and then
  hardly at all; conditions kept in full fall by 11 at hop 1 and by 15 more by hop 5. The
  text then settles: between an eighth and a third of versions at hops 2 to 5 are verbatim
  copies of the one before.
- **The reteller is noisy, not a fixed function.** The two chains from the same original
  never produced the same first retelling (0 of 16 pairs), and they differ in content: one
  drops "48 people" and "3 points" where the other keeps both. By the criterion of
  simulation 4, that is noise in the reteller. What the data show is noise at the first
  pass, then something close to a stable relay (`Limits.relay_iterate_saturates` describes
  the stable part; it needs its stability hypothesis).
- **No loss of distinguishability over five hops.** 159 of 160 retellings were assigned to
  the right variant, and the one miss was the judge's (the retelling names "three
  startups"). Treating the 32 items at a depth as independent, which they are not, the
  advantage is at least 0.78 at every depth with 95% confidence (0.69 at hop 2 if the
  judge's error is counted). Two routes could add nothing to that.
- **Conditions were not stripped.** They were present about as often as the claim at every
  depth. What they lost was precision.
- **All three claim losses were in originals that stated the claim last** (3 of 16, against
  0 of 16 when the claim came first). That is two distinct originals, each original exists
  in one order only, and the difference is not statistically significant (Fisher's exact
  test, p = 0.23). In each case the retelling kept the conditions and cut the headline.
  Order made no visible difference to the conditions.
- **By kind of condition at hop 5**: who it was shown for 97%, the second kind 88%, size or
  limit of the effect 88%. The second kind is loosely labelled: it mixes strength of
  evidence with dose and circumstance.
- Two chains from the same original agreed on the fate of a condition 90% of the time;
  with 91% of conditions present, chance agreement would be 83%.

This does not show the book's predicted split (claim survives, conditions fall away), and
it should not be read as evidence against it. A model asked to retell within a word budget
has the previous version fully in view and compresses it carefully; a person retells from
memory, to an audience, with reasons to be punchy. What the pilot shows is that the
pipeline runs end to end. Its further reading, that a word budget alone produces one cut
and then a slow erosion that stops, recurred in simulation 7 at the same 20-word limit and
did not hold at a tighter limit or under other instructions. Its hint about position in
the message was not confirmed there, on too few losses to tell.

Limits. One model. Eight items per call, so chains within a batch are not independent. The
sampling temperature could not be set, so no fixed-function arm was run. One coder, no
second rating: a spot check of about sixteen codings found five wrong or doubtful (for
example a claim coded "weakened" in a version that does not mention it, and "call-centre
volunteers" coded as dropping the volunteer condition), identical texts were coded
differently in 2 of 96 unit codes, the claim-present row above goes from 29 to 30 and back
because of one such inconsistency, and "something was added" was never flagged although
some versions add "I heard". The coding needs a second coder before any number here is
leaned on. The chains were run with subagents because no API key was available and the
command-line login had expired.

## 7. The larger scripted run (`s7_llm_chains_cli.py`, `s7_more.py`)

![](out/s7_followup.png)

Run on 2026-11-25 through the `claude` command line: 1,440 retellings, each from one model
call that saw nothing but the previous version, and 1,440 blind judging calls. No call
failed and no retelling is missing. The script's defaults are Claude Haiku as reteller and
Claude Sonnet as judge; the result files of this run do not record which models answered
(later runs do, in `run_info.jsonl`).

Five arms: "pass it on in your own words" in at most 10, 20 and 40 words (`careful10`,
`careful20`, `careful40`); "short, striking and easy to repeat" in at most 20
(`punchy20`); "you remember the gist, not the details" in at most 20 (`gist20`). Each arm
has 48 chains of six retellings: the 16 originals of simulation 6, three chains each. The
judge coded the claim and the six conditions of both variants of the topic, in random
order, as kept, weakened or dropped. Below, a condition is *present* if kept or weakened,
*in full* if kept, and a retelling *arrived intact* if the claim is present and all three
conditions are in full.

The eight topics are the independent materials, so every interval below is a 95% bootstrap
interval that resamples topics (`s7_more.py`). With eight units these are rough, and
probably a little narrow.

**A correction first.** The summary the script printed at the end of the run had three
wrong lines. The judge saw the conditions in a random order, and the analysis compared
position *i* across hops and chains without undoing the shuffle, so "per-hop retention",
"conditions by kind" and "reruns" compared different conditions with each other. For
`careful10` it printed retention 0.94, 0.95, 0.92, 0.91, 0.87, 0.84 where the right figures
are 0.94, 0.99, 0.95, 0.98, 0.97, 0.97. The shares summed over the three conditions
(present, in full, advantage, claim) were not affected. The script is fixed (`load_run`)
and everything here is recomputed. The pilot of simulation 6 did not shuffle and is not
affected.

### The word limits were often exceeded

| arm | limit | words at hop 1 | at hop 6 | retellings over the limit |
|---|---|---|---|---|
| careful10 | 10 | 16.5 | 13.0 | 92% |
| careful20 | 20 | 21.4 | 19.1 | 36% |
| careful40 | 40 | 28.9 | 27.2 | 1% |
| punchy20 | 20 | 18.9 | 16.2 | 9% |
| gist20 | 20 | 22.8 | 19.5 | 44% |

The originals have 26 to 43 words, 33 on average. The arms are ordered by length as
intended, but "10 words" was really 13 to 17, and the 40-word limit did not bind: allowed
40, the model used 28.

### What survived

| arm | a condition is present: hop 1, 3, 6 | in full: hop 1, 3, 6 | arrived intact: hop 1, 3, 6 |
|---|---|---|---|
| careful10 | 94, 89, **83** (76–88) | 77, 62, **52** (42–62) | 46, 25, **8** (0–21) |
| careful20 | 99, 98, **98** (95–100) | 91, 84, **82** (72–92) | 73, 58, **52** (27–77) |
| careful40 | 100, 100, **100** | 99, 99, **95** (90–100) | 92, 98, **85** (73–96) |
| punchy20 | 99, 92, **85** (76–94) | 90, 66, **56** (46–64) | 75, 27, **12** (4–23) |
| gist20 | 100, 97, **94** (90–97) | 92, 77, **65** (51–77) | 79, 52, **35** (21–50) |

Percentages of 144 conditions, or of 48 retellings for the last column; intervals for
hop 6.

- **With words to spare, almost no condition disappeared in six hops.** In `careful40` all 144
  conditions were present at every hop, and in `careful20` 141 of 144 were present at
  hop 6, with a net loss per hop after the first of 0.3% (0 to 0.8). Specifics were still
  lost: conditions in full went from 91% to 82% in `careful20` and from 99% to 95% in
  `careful40`, and messages arriving intact from 73% to 52% and from 92% to 85%.
- **Under a tight limit or a "punchy" instruction, loss went on late into the chain.** Net loss
  of present conditions per hop: `careful10` 5.6% at the first hop (2.1 to 9.7), then 2.6%
  per hop (1.8 to 3.6); `punchy20` 1.4% (0 to 3.5), then 2.8% (1.0 to 4.9); `gist20` none
  at the first hop, then 1.1% (0.6 to 2.0). In `careful10` the loss at hops 4 to 6 is 2.4%
  per hop (1.3 to 3.5), against 3.0% at hops 2 and 3; the difference is −0.6 points (−3.0
  to 1.8). In `punchy20` it is 2.3% at hops 4 to 6 (1.0 to 4.1), with no change at hop 6
  itself (123 of 144 before and after). So in these arms conditions were still being lost
  late in the chain, and the run cannot tell a steady rate from one that is slowly falling.
  The pilot's "erodes for two more hops and then settles" recurred in the like-for-like arm:
  in `careful20` the conditions present were 143, 143, 141, 140, 141, 141 of 144. It did
  not hold at the tighter limit or under the punchy and gist instructions.
- **Specifics went faster than presence.** More conditions lost their specifics than
  disappeared. But a condition that disappeared mostly went in one step, not by way of a
  vaguer version: of 60 conditions ever coded gone, 44 had been coded in full at the hop
  before. Net loss of conditions in full per hop after the first: 7.5% (`careful10`),
  9.0% (`punchy20`), 6.6% (`gist20`), 2.0% (`careful20`), 0.8% (`careful40`). In `punchy20`
  and `gist20` this rate fell between hops 2–3 and hops 4–6 (by 8.6 and 3.2 points, both
  intervals clear of zero). The line between "in full" and "weakened" is the soft part of
  the coding; see below.
- **"Arrived intact" collapsed while "can be told apart" did not move.** By hop 6 a
  retelling had the claim and all three conditions with their specifics in 8% of chains in
  `careful10` and 12% in `punchy20` (39% over all five arms). Yet every one of the 1,440
  retellings kept at least one condition of its own variant, and the judge never coded a
  condition of the other variant as present (0 of 4,320 codes). So by the coding the source
  could be identified in every case: the advantage was 1 at every depth in every arm. No
  reader was tested; this is read off the codes. These are different quantities, and the
  theorems of `Noisy.lean` bound the second, not the first.
- **So this run does not test the chain law.** The line-up was too easy (two variants that
  share no condition) and six hops are too few. If each condition went on being lost
  independently at the rate of hops 2 to 6, half the retellings would have no condition
  left after about 59 hops in `careful10` (43 to 87 over the interval of the rate) and 55
  in `punchy20` (31 to 157). The kinds of condition are not lost at equal rates, so even
  that is rough: some tens of hops, perhaps 30 to 150. An extrapolation to plan with, not a
  result. It assumes a constant rate; published chains of 100 steps find loss front-loaded
  and then a plateau (see "Prior work" below), which would make the true figure larger or
  the loss never complete.
- **Across the arms survival rises with length, with one exception.** At hop 6: 13 words
  and 83% of conditions present (`careful10`), 16 and 85% (`punchy20`), 19 and 98%
  (`careful20`), 27 and 100% (`careful40`). "Punchy" shortened the text, and its effect
  cannot be separated from that. "Gist" can: at the same length as `careful20` (19.5 words
  against 19.1) it kept fewer conditions (94% against 98%, a difference of 3.5 points, 0.7
  to 5.6) and fewer specifics (65% against 82% in full, 17 points, 5 to 30). Nor does
  length alone fix survival: 16.5 words went with 94% at hop 1 of `careful10` and 16.2
  words with 85% at hop 6 of `punchy20`.
- **How many words the full message needs, and how much of the loss that explains.** For
  each original, the shortest version that the judge coded as claim kept and all three
  conditions kept has 10 to 27 words, median 16: about half the original. Ten of those
  sixteen shortest versions come from the two lossiest arms. `careful40` is clearly above
  that length and `careful10` at hop 6 clearly below it. Only part of the loss is a budget
  falling below what the content needs. Of the retellings that were not intact, those
  shorter than any intact version of their original were 166 of 224 in `careful10`, 86 of
  189 in `punchy20` and 24 of 140 in `gist20`: most of the loss at the tight limit, about
  half under "punchy", little under "gist". The rest happened at lengths that sufficed:
  the model could fit everything in and did not. These counts lean on a minimum taken over
  about 90 noisy codes per original, which picks up coding errors and so sets the bar low:
  one of the sixteen is "Volunteer firms, no control group, hours only fell 38 to 34:
  four-day-week burnout claims lack support", which has every item and, on my reading,
  turns the limits into a verdict against the claim (the second coder did not see it).
- **The reteller is noisy.** Two chains from the same original in the same arm produced
  the same first retelling in 6 of 240 pairs. With a single reteller, that is noise in the
  reteller by the criterion of simulation 4. How far the content decides which condition is
  lost is not pinned down. At hop 6, agreement between the three chains of an original on
  whether a given condition survived, beyond what chance would give, is 0.32 (−0.12 to
  0.65) in `careful10`, 0.33 (−0.04 to 0.56) in `punchy20` and 0.07 (−0.05 to 0.18) in
  `gist20`, where 1 would mean the content decides and 0 that each chain loses conditions
  independently. For specifics it is 0.24 to 0.39 in all five arms. So: weakly to
  moderately, and well short of a fixed function of the content.
- **The second kind of condition was lost most.** Pooled over arms at hop 6: who it was
  shown for 93%, strength of evidence or circumstance 87%, size or limit of the effect 96%;
  the second kind is 8 points below the other two (1 to 17). It is the lowest kind in four
  of the eight topics and the pooled gap leans on one of them. In `careful10` it is 71%
  against 85% and 92%, a gap whose interval includes zero (−41 to 1). The label is loose:
  this kind mixes study design with dose and setting.
- **The claim outlasted its conditions in the two lossy arms, without being stripped of
  them.** At hop 6 the claim was present more often than a condition by 11 points in
  `careful10` (94% against 83%; 2 to 21) and by 15 points in `punchy20` (100% against 85%;
  6 to 24), and by nothing measurable in the other three arms. That is the direction the
  book predicts. The strong form is absent: a claim with at most one condition left
  occurred in 1 and 2 of 48 chains in those arms and in none elsewhere.
- **A few chains went the other way, on shaky codes.** In `punchy20` the claim was coded
  present in all 288 retellings. In each other arm it was coded gone at some hop in 3 or 4
  of 48 chains, from five originals, and each time at least two conditions were still
  there: the headline cut, the small print kept ("A mouse study found eight daily coffees
  lasted about two hours"). Of 29 "gone" codes with a next hop, 10 were followed by
  "present" on the next version, usually a light rewording, and mostly where a condition
  implies the claim ("improved letter recognition but not story comprehension"). The
  second coder said "kept" for two of the first coder's four "gone" codes in its sample.
- **No detectable effect of where the claim stands, on too few losses to tell.** At hop 6
  the claim was coded gone in 3 of 120 chains that state it first and 5 of 120 that state
  it last (exact test swapping the order within topics, p = 0.88). Counting "gone" codes at
  any hop gives 9 against 28, which leans the pilot's way and is not significant either
  (p = 0.25): the 37 codes come from five originals. The pilot's hint is not confirmed and
  not refuted.

### A kind of change the coding does not see

A second coder (below) also judged, for a sample of 150 retellings, whether the retelling
still says what the source said. In 16 of 150 it judged the meaning shifted, and in 2 more
the finding was no longer stated. That judgement was made by one model and has no
reliability check of its own. The shifts were in every arm, including 3 of 30 in
`careful40`, but 11 of the 16 come from two originals (5 of the 10 sampled retellings of
one, 6 of the 8 of the other; 5 of 132 for the remaining fourteen), so the share is very
uncertain: 11%, or 4 to 20% resampling topics. They are mostly of two sorts. A limitation
becomes a verdict: "Study used volunteer firms with no control group; hours fell 4, so
burnout claim is unproven", where the source stated the finding and listed those limits.
Or a condition becomes the finding: "Cutting salt dropped office workers' blood pressure
11 points, but it's just correlation. Daily 20-minute walks help too", where the source
was about walking. In 13 of the 16, both coders coded the claim and all three conditions
as present. Counting which items survive misses this: little or nothing was dropped and
the message changed.

### How far to trust the coding

- The same text judged in two separate calls (72 pairs of retellings, 288 codes) got the
  same three-level code 94% of the time and the same present-or-absent code 99%.
- Information cannot come back, so a condition coded absent and then present at the next
  hop is a coding flip: 6 of 159 (4%). A condition coded weakened and then in full: 98 of
  575 (17%). Presence is coded steadily; "in full" is not. The net-loss figures above
  cancel flips only to the extent that they go both ways equally.
- **Second coder.** Another model (Claude Opus was requested, through a subagent), blind to the first
  coding, to arm and to hop, coded a stratified random sample of 150 retellings, five per
  arm and hop (`llm/cli_run/second_coder/`). On the 450 conditions the two agree on
  present or absent in 98% (Cohen's kappa 0.82) and on the three levels in 90% (kappa
  0.69); the first coder is the stricter about "in full" (29 codes weakened where the
  second says kept, 11 the other way). On whether a retelling arrived intact they agree in
  80% (kappa 0.60; 76 intact by the first coder, 86 by the second). On the claim they
  agree on present or absent in 98%, but with so few absences that kappa is only 0.56, and
  on the three levels in 75% (kappa 0.35). The second coder coded one condition of the
  other variant as present, in error. So the "present" columns are solid, the "in full"
  and "intact" columns are fair and somewhat strict, and nothing should be built on the
  claim's three-level code or on single "claim gone" codes. Both coders are language
  models; no person has coded any of this.
- "Something was added" was flagged in 32 of 1,440 retellings by the first coder and in
  none of 150 by the second, so that flag means little.

### What it changes

- For the model: with a generous limit no condition disappeared over six hops, and with a
  tight limit or a punchy instruction a noisy reteller kept losing conditions late in the
  chain. Recurring loss from a noisy reteller is the regime in which per-hop bounds
  compound, and the contrast between arms agrees with the correction made to the book's
  chapter: a budget alone neither forces compounding nor forbids it. Whether the advantage
  itself decays as a product is still untested here. A limit below what the content needs
  explains most of the loss at the tight limit and little of it under the gist
  instruction.
- For the pilot of simulation 6: its "one cut and then a slow erosion that stops" is what
  20 words give. It is not a general property of a word limit.
- For the book's prediction (claim survives, conditions fall away): a gap in the predicted
  direction of 11 to 15 points in the two lossy arms, and no stripping, even with a
  "punchy" instruction. A language model with the previous version in view is not a person
  retelling from memory to an audience, so this bears on the instrument, not on people.

Limits. One retelling model and one judging model, not recorded in the files. Eight
invented findings, and two of them (blood pressure with the salt condition, the four-day
week) account for most of the shifts of meaning. The reteller had the previous version in
full view. Both coders are models. Word counts here split on spaces; the script's own
summary counts "20-minute" as two words and so prints slightly higher lengths.

```
python3 s7_llm_chains_cli.py --smoke      # 8 retellings + 8 judgings, checks the login
python3 s7_llm_chains_cli.py              # the full run; safe to interrupt and rerun
python3 s7_llm_chains_cli.py --analyze    # redo the first analysis of what is on disk
python3 s7_more.py                        # the second pass: intervals, coding checks, second coder
```

## 8. A coder pilot (passed at the second attempt), a line-up that can fail, and selection: all run (`s8_materials.py`, `s8_lineup_selection_cli.py`)

Simulation 7 left two gaps. The source of a retelling stayed identifiable in all 1,440
retellings, because its two candidate sources shared no condition, so one surviving
condition was enough. And nothing chose between versions: every retelling was passed on.
This script has a part for each, and a pilot to run first. Every part has now been run with a model: the pilot, the line-up, the reader of the
line-up's retellings, and selection. What follows is the design, what simulation 7
leads one to expect, checks on fake data, and after each part that has been run, what
came out. An independent reviewer went through the script twice before any call was
spent; what that changed is in the design below.

### Part "pilot": is the coder usable? (437 calls, no retellings)

The line-up below rests on one coder's reading of specifics, the judgement on which two
model coders agreed only fairly in simulation 7 (kappa 0.69). The pilot tries that coder on
texts whose answer is known or already coded:

- the 56 unretold source texts, each of which must come back as its own three versions;
- 20 hand-written retellings: 10 with a detail blurred ("older adults", "rodents"), 8 with
  a detail altered to a specific that is in no version ("about 4 points" between 3 and 5),
  and 2 with a detail left out;
- 25 more hand-written retellings, added before the second run (below);
- the 288 retellings of simulation 7 that descend from the originals used here
  (variant A, `careful10` and `punchy20`), which already carry that run's codes; the 48 of
  them at hop 6 are coded a second time with the questions in another order.

It reports how many sources and probes are coded as intended, a table of simulation 7's
code against this coder's list, how often the coder agrees with itself, and the original's
side of the line-up at hops 1 to 6, which tests the expectations below directly.

The pass rule, fixed before any output exists:

| | Needed |
|---|---|
| Unretold sources coded as themselves | 54 of 56 |
| Hand-written probes coded as intended | 16 of 20 |
| Conditions simulation 7 coded "kept" that this coder lists as the original alone | 75% |
| Conditions simulation 7 coded "dropped" that this coder lists as nothing left | 75% |
| Same list when the same text is coded again | 85% |

The first two are about texts whose answer is known. The next two are agreement with
another model's coding, which is not the truth. The thresholds are my judgement of what a
usable coder looks like, not derived from anything. If the coder fails, revise its
instructions and run the pilot again: codings are filed under a stamp of the coder's
instructions, so the new pilot starts clean, and the line-up will not start until the
coder it would use has passed.

**First run, 2 December 2026 (coder stamp `61ed1cabc6`): not passed.** Four of the five
conditions were met and the probes were not. Nothing after the pilot has been run.

| | Needed | Got |
|---|---|---|
| Unretold sources coded as themselves | 54 of 56 | 56 of 56 |
| Hand-written probes coded as intended | 16 of 20 | 13 of 19 coded |
| "Kept" in simulation 7, the original alone here | 75% | 97.9% (567 of 579) |
| "Dropped" in simulation 7, nothing left here | 75% | 97.1% (99 of 102) |
| Same list when coded again | 85% | 93.8% (135 of 144) |

- The script prints "not a full pilot, so no verdict", because one probe never got a
  usable reply in two runs (411 of 412 texts coded). The verdict does not hang on it: with
  that probe counted as a success the probes would stand at 14 of 20.
- The failure is the altered detail. Blurred probes were coded as intended in 9 of 10 and
  dropped ones in 2 of 2, altered ones in 2 of 7. In four of the five altered failures the
  list was the intended one, the original and the near version and never the far one, and
  only the "changed" flag was missing: the coder read "about 4 points", between 3 and 5,
  as a vaguer wording and not as another number. In the fifth it set the flag and listed
  all three versions. The line-up's advantage is computed from the lists; the flag is
  only reported. Whether that makes the failure tolerable is a judgement the pass rule was
  written to keep from being made after the fact.
- The unusable replies. The script does not keep a reply it cannot read, so the probe that
  failed was asked six more times outside the pilot, with the same prompt. Two of the
  six replies gave one answer, then "Wait", an argument, and a second answer with a
  different "changed" list; the parser takes everything from the first brace to the last
  and rejects it. One reply was empty. The three usable ones listed the original and the
  near version once and all three versions twice, all with the flag. So on an
  altered detail this coder is unsure, and its first answer is not always its last.
- On simulation 7's retellings the original's side of the line-up fell as expected: the
  share of conditions for which a receiver can rule out the far version went from 0.90 to
  0.75 over six hops at 10 words and from 0.97 to 0.86 under the punchy instruction, close
  to that run's share of conditions present; for the near version from 0.79 to 0.63 and
  from 0.90 to 0.75.

The pilot was 428 model calls over two runs ($2.05 as the CLI reports it); the ten
diagnostic calls are not in its files. Its output is kept as `out/s8_pilot_61ed1cabc6.json`
and `out/s8_pilot_summary_61ed1cabc6.txt`.

**Second run, 3 December 2026 (coder stamp `838e181c22`): passed.** What was changed, all
of it committed before any call was made:

- The instructions. The versions are judged one at a time by what the retelling says,
  where the first version asked what the retelling "rules out"; a rounding ("about a
  hundred" for 97) is told apart from a different figure ("about 80"); "changed" is
  defined on its own, whatever else of a version is kept; a changed detail lying between
  two versions lists those two; what conveys the claim is not a statement about a detail.
- The reading of replies. The coder is asked for one answer. Where a reply holds more than
  one, the last that has the required form is used, and the row says so. Every raw reply
  is kept. A text with no readable reply in two is filed apart, counts as a failure in
  every score (the denominators are 56 and 20 whatever was coded), and is not asked again.
- A sixth condition. The new instructions were written with the twenty probes in view, so
  those no longer test them. `PROBES2` in `s8_materials.py` has 25 more: blurred, altered
  and dropped details as before, figures rounded in the ordinary way, details kept in
  other words, and descendants of the near and far sources as well as of the original.
  The coder must get 20 of the 25.

How far the held-out probes are held out. They were written by one language-model agent
and checked by a second, neither shown the coder's instructions, the second not told the
intended answers. It gave the intended answer on all 26 drafted; one was left out because
it named a second answer a careful reader could give. So the set is one that a model
finds clear, which favours a model coder. I wrote the instructions before the probes
existed, and then read the probes. An independent reviewer of the revision then proposed
wording on seven points; it reports having formed that wording before it saw the probes,
and I took all of it as written, so as not to choose among its points with the probes in
view. That is the weakest link in the claim that the set was unseen.

| | Needed | Got |
|---|---|---|
| Unretold sources coded as themselves | 54 of 56 | 56 of 56 |
| Hand-written probes coded as intended | 16 of 20 | 18 of 20 |
| "Kept" in simulation 7, the original alone here | 75% | 98.6% (571 of 579) |
| "Dropped" in simulation 7, nothing left here | 75% | 99.0% (101 of 102) |
| Same list when coded again | 85% | 98.6% (142 of 144) |
| Held-out probes coded as intended (added before this run) | 20 of 25 | 23 of 25 |

- The pass depends on which answer is read. In 15 of the 437 replies the coder gave an
  answer, then "Wait" and a second answer, although asked for one; in 12 the two differ.
  Reading the last was fixed before the run, because the first run's coder had done the
  same. Read on first answers, the twenty probes stand at 15 of 20, which fails, and the
  held-out ones at 21 of 25, which passes; the other four conditions hold either way.
  Second answers came on 7 of the 45 probes and on 8 of the 336 codings of simulation 7's
  retellings, so about one line-up coding in forty should carry one. The line-up's summary
  counts them, and the rows allow it to be scored again on first answers.
- The four probes missed. "About 4 points", between 3 and 5, was listed as the near
  version alone with no flag: a wrong list, the kind that counts against the original in
  the line-up. "Hours fell only slightly" and "wore off again within hours" were listed
  as all three, where the far version says another kind of thing. "Over 70", between 65
  and 75, was listed as those two with no flag.
- No text was left without a readable reply; one needed a second reply (the first gave an
  empty list). No slot of the 56 sources was flagged as changed, none of the 579
  conditions simulation 7 coded "kept", 3 of its 183 "weakened" and 1 of its 102
  "dropped".
- The original's side of the line-up on simulation 7's retellings reads as in the first
  run: the far version can be ruled out for 0.92 of conditions at hop 1 and 0.79 at hop 6
  at 10 words (0.97 and 0.85 under the punchy instruction), the near version for 0.78 and
  0.64 (0.90 and 0.76).
- The held-out probes are printed in the pilot's output and so are spent. A third version
  of the coder would need a third set.

This run was 439 model calls ($2.30 as the CLI reports it).

### Part "lineup": two sources that differ in one condition

For each topic there are seven source texts: the original (variant A of simulation 6) and
six siblings that each replace one of its three conditions.

- Three siblings are *near*. Twelve of the 24 near versions are *numeric*: the same
  condition with another number or amount ("adults over 75" for "adults over 65", "ten
  weeks" for "four weeks"), so that a vaguer wording ("older adults", "a matter of
  weeks") covers both. The other twelve are *categorical*: another member of the same category
  ("rats" for "mice", "east side" for "north side", "picked by their managers" for
  "volunteered"), where a covering wording may not exist. The two are reported apart.
- Three are *far*: a different condition of the same kind ("office workers under 40"). It
  is the condition of variant B, except in three places where variant B's condition
  contradicted the rest of the text (a word-list test for mice, English counties for
  laboratory colonies) or differed from the original only in a number.

Chains run under `careful10` and `punchy20`, the two arms of simulation 7 that lost most,
with the same instructions, 2 chains per source, for 16 hops. They are coded at hops 1, 2,
3, 4, 6, 8, 12 and 16. Sixteen hops because published chains are reported to find loss
front-loaded and then a plateau (see "Prior work", which I have at second hand), and six
or eight hops cannot tell that from a steady rate.

The coder sees a retelling and, for each of the three conditions, its three versions, and
lists the versions the retelling still fits: one, two, or all three (nothing left to tell
them apart). If the retelling states the detail with a specific that is in no version, the
coder lists the closest and flags the detail as changed; the flag is reported and does not
enter the scoring. The coder is told not to guess.
The order of the questions and of the versions is shuffled for every coding.

From those lists the script works out a receiver who is told "the source was the original
or this sibling" and must say which. The receiver is right when only the true version is
still possible, wrong when only the other one is, and flips a coin otherwise. The
*advantage* reported is the difference between how often that receiver says "original"
when the original was sent and when the sibling was sent, from the original's own chains
and the sibling's. It is 1 when the two are always told apart and 0 when the retelling
says nothing about which it was.

How this relates to `Noisy.lean`. For one pair it is the difference in the mean of a test
with values 0, ½ and 1, which is the left side of `Noisy.spread_chain_le_of_contracts`
(and of `Noisy.spread_chain_le` for forgetting hops; `Noisy.guess_le` is the same for a
test that is a set). But it is the advantage of one cautious test, averaged over 24 pairs.
That is a lower bound on what the best test could do, and its rate of decay need not be
the best test's.

A second estimate pools the original's side over the five sources that hold the original
condition (the original and the four siblings that changed another condition). It is more
precise, and it is an advantage between two originals only if what the other conditions
are makes no difference to this one. The script reports that difference; the headline
figures do not pool.

What the part can show:

- **How fast the advantage falls with depth**, as a factor per hop, for near and for far
  pairs.
- **Forgetting or drift** (recommendation 2 below). If near and far pairs lose advantage
  at the same rate, the reteller forgets: what it falls back on does not depend on what it
  was told. If near pairs go first, it drifts: details blur before they vanish. The
  numeric near versions carry this test; a categorical near version may behave like a far
  one.
- **Whether the decay slows**, by the factor fitted over hops 8 to 16 against the factor
  fitted over hops 1 to 8. One constant per hop gives the same factor in both.
- **What became of the condition**: kept, blurred so that only the far version is ruled
  out, gone, changed to another specific, or turned into another version.

What it cannot show: that the chain law is true or false of this reteller. The constant in
`Noisy.advantage_le_of_contracts` is a worst case over every pair of versions a hop might
be given. Simulation 7 found two sources that stayed perfectly distinguishable after six
hops, so by the coding that worst case is 1 for this reteller and the bound says nothing
about it. What the run tests is a model in which each condition fades on its own with one
constant, through two of its consequences: the same factor early and late, and the same
factor for near and far pairs. (The fading hop of `Noisy.lean` acts on whole ideas and
gives the same `cⁿ` for every pair of originals; simulation 7 already rules that out for
whole texts.)

**Expected from simulation 7, written before the run.** If the line-up is decided by the
one condition that differs, the receiver tells a far pair apart from the original's side
while the original's condition is present in any form, and from the sibling's side while
the sibling's is. So the far advantage is the mean of the two shares present, taken here
from variants A and B of simulation 7. A near pair is told apart at least while the
condition is there in full and at most while it is present. Intervals resample the eight
topics; hop 16 carries the mean rate of hops 1 to 6 forward.

| Arm | Pair | Hop 1 | Hop 6 | Hop 16, at a constant rate |
|---|---|---|---|---|
| careful10 | far | 0.94 (0.90 to 0.98) | 0.83 (0.77 to 0.88) | 0.63 (0.53 to 0.72) |
| careful10 | near, at least | 0.72 (0.61 to 0.86) | 0.54 (0.46 to 0.62) | 0.30 (0.18 to 0.52) |
| careful10 | near, at most | 0.92 (0.83 to 0.99) | 0.78 (0.71 to 0.83) | 0.56 (0.44 to 0.69) |
| punchy20 | far | 0.99 (0.96 to 1.00) | 0.85 (0.76 to 0.93) | 0.64 (0.46 to 0.84) |
| punchy20 | near, at least | 0.83 (0.69 to 0.94) | 0.60 (0.47 to 0.72) | 0.31 (0.21 to 0.44) |
| punchy20 | near, at most | 0.97 (0.93 to 1.00) | 0.86 (0.78 to 0.93) | 0.68 (0.54 to 0.84) |

The factors these imply are about 0.97 per hop for far pairs and about 0.94 for near pairs
at their lower edge. So most of what the line-up will show at hops 1 to 6 is forecast, and
the pilot checks the original's side of it. The script computes the expectations from the
data of simulation 7, draws them next to the result, and reports the result minus the
expectation with an interval that resamples the same eight topics for both. A surprise is
such an interval excluding zero: for far pairs, for near pairs against their lower edge
from below, or against their upper edge from above. With intervals that hold the truth
nine times in ten and eight coded hops, one exclusion at one hop is weak; a run of them is
not. The other surprises would be near and far pairs falling at the same rate, and
whatever hops 8 to 16 show, where the constant rate and the plateau of prior work part
company. These are expectations from one coding scheme about another, both applied by a
model.

**Checks on fake data** (`--dry-run`). A fake reteller drops each condition with a set
probability per hop and blurs it with another, so the true advantage is known: `0.94ⁿ`
for far pairs and `0.84ⁿ` for near ones, or `0.97ⁿ` and `0.94ⁿ` as simulation 7 leads one
to expect. Over about 320 fake runs of one arm at each setting (`s8_check_intervals.py`
repeats this):

- The estimates are unbiased: mean fitted factors 0.939 and 0.836, and 0.970 and 0.940
  (400 resamples per interval in these runs, 2,000 in the script).
- **The intervals are too narrow.** With eight topics, the nominal 95% bootstrap interval
  held the true value in 86 to 94% of runs, about 90% on average. Read every interval in
  the output as roughly a 90% interval. Real topic differences can only make this worse.
- The difference between the far and the near factor was detected (interval excluding
  zero) in every run at 0.94 against 0.84 and in 97% of runs at 0.97 against 0.94.
- The check for slowing decay cried wolf: with no slowing in the fake data, its interval
  excluded zero in 10 to 14% of runs. A slowing has to be clear to count. In the
  reviewer's runs it caught a loss that stops dead after hop 8 every time, and a loss
  rate that halves after hop 8 in 40% of runs for far pairs and 59% for near ones.

These are upper bounds on what a real run can resolve: the fake reteller has no
differences between topics and the fake coder makes no errors.

Safeguards. Before any run the script tests itself with no model call: a stand-in coder
that answers from the prompt alone must return each of the 56 sources as its own three
versions, and replies with two labels, malformed replies and selector replies that are not
a bare number must be read correctly. Codes are stored as version numbers in the order of
the materials, not in the order the coder saw, which is the step that went wrong in
simulation 7. Every row records the model asked for and a stamp of what it depends on:
retellings the retelling instructions and the sources, codings the coder's instructions and
the versions, plus a hash of the text coded. A coding whose text has changed is done
again. The summary prints how many chains reached the last hop and names any cell with a
coding missing. Ctrl-C, or any error, stops after the calls in flight.

**Run, 3 December 2026** (reteller haiku, coder sonnet, coder stamp `838e181c22`): 3,573 of
3,584 retellings and 1,788 of 1,792 codings, 5,363 model calls, $10.64 as reported by the
CLI, about 85 minutes. Figure: `out/s8_lineup.png`; every number: `out/s8_lineup_summary.txt`.

One chain stopped. Under `punchy20`, the second chain from the original of topic 7 (a
pesticide and bees) ends at hop 5: the provider refused the next retelling under its usage
policy, with the refusal tagged "bio". The sentence refused was "Lab bees fed tenfold field
doses foraged less, yet their colonies still survived." A second run was refused the same
way, and I did not reword the request to get round the filter. So `punchy20` has 111
chains from hop 6 on, and at those hops the original of topic 7 has one chain where every
other source has two. The summary names the cell. (`run_info.jsonl` has three lines: a
start that stopped at the prompt before any call, the run, and the second run for this
chain.)

Advantage of the receiver who chooses between the original and one sibling, with
intervals that resample the eight topics (read them as roughly 90% intervals, see above):

| Arm | Pair | Hop 1 | Hop 4 | Hop 8 | Hop 16 | Factor per hop, all hops |
|---|---|---|---|---|---|---|
| careful10 | far | 0.94 (0.89 to 0.98) | 0.76 (0.64 to 0.88) | 0.70 (0.53 to 0.84) | 0.58 (0.44 to 0.72) | 0.971 (0.956 to 0.984) |
| careful10 | near | 0.73 (0.59 to 0.85) | 0.60 (0.47 to 0.75) | 0.54 (0.44 to 0.67) | 0.45 (0.34 to 0.56) | 0.968 (0.955 to 0.978) |
| punchy20 | far | 0.97 (0.93 to 1.00) | 0.89 (0.80 to 0.96) | 0.83 (0.71 to 0.94) | 0.77 (0.68 to 0.89) | 0.985 (0.978 to 0.993) |
| punchy20 | near | 0.91 (0.82 to 0.98) | 0.83 (0.73 to 0.93) | 0.81 (0.72 to 0.90) | 0.73 (0.65 to 0.82) | 0.987 (0.980 to 0.993) |

In plain terms: an advantage of 0.58 is a receiver who names the right one of the two
sources 79 times in 100, where a coin gives 50. After sixteen retellings under
`careful10` that receiver is right 79 times in 100 for a far pair and 72 for a near one;
under `punchy20`, 89 and 86. With all seven sources to choose from, the share right falls
from 0.86 to 0.59 and from 0.95 to 0.77 (chance is 0.14).

- **The advantage falls, as it could not in simulation 7.** There the two candidate
  sources shared no condition and stayed apart in every retelling. Here they share two of
  three, and the one that differs is lost at about 3% per hop under `careful10` and 1.5%
  under `punchy20`.
- **Near and far pairs fall by the same factor.** The far factor minus the near factor is
  0.003 (−0.008 to 0.014) under `careful10` and −0.002 (−0.006 to 0.002) under
  `punchy20`. Simulation 7 led one to expect about 0.97 against 0.94, a gap of 0.03 that
  the analysis found in 97% of fake runs; 0.03 is outside both intervals. Near pairs are
  lower from the first retelling (0.73 against 0.94, and 0.91 against 0.97) and stay lower
  in the same proportion: under `careful10` the near advantage is 0.78 of the far one at
  hop 1 and 0.77 of it at hop 16. So most of the blurring that confuses near siblings
  happens at the first retelling. After it, a condition goes at a rate that does not
  depend on how close the sibling is. By the reading set out above that is forgetting
  after one step of drift, and it is the outcome listed there as a surprise.
- **The numeric near versions do not settle it.** They are the ones a vaguer wording can
  cover, twelve pairs of the 24. Under `careful10` they fall faster (0.63 to 0.31, factor
  0.955, 0.915 to 0.975) than the categorical ones (0.83 to 0.58, factor 0.977) and than
  far pairs; under `punchy20` it is the other way round (numeric 0.83 to 0.73, factor
  0.993; categorical 0.98 to 0.73, factor 0.982). The script gives no interval for those
  differences and I read nothing into them.
- **A slowing is suggested and not shown.** The factor fitted over hops 8 to 16 minus the
  factor over hops 1 to 8 is positive in all four rows and its interval holds zero in all
  four: `careful10` far 0.017 (−0.011 to 0.049), near 0.014 (−0.006 to 0.039); `punchy20`
  far 0.011 (−0.009 to 0.035), near 0.003 (−0.008 to 0.014). The pooled estimate for
  `careful10` far pairs excludes zero (0.023, 0.001 to 0.046), and this check excluded
  zero in 10 to 14% of fake runs that had no slowing. There is no plateau: the advantage
  is lower at hop 16 than at hop 8 in every row. One constant per hop is not rejected.
- **Against the expectation written before the run.** Under `careful10`, far pairs are
  below the expected value at all eight hops and outside the interval at hops 2 and 4
  (−0.09, −0.17 to −0.01; −0.12, −0.21 to −0.04). Near pairs sit on their lower edge at
  every hop: they are told apart about as often as the condition is there in full, and no
  more. Under `punchy20`, far pairs are as expected up to hop 8 and above the constant-rate
  forecast after it (+0.13 at hop 16, −0.02 to 0.26); near pairs are above their lower
  edge at every hop, by 0.07 at hop 1 and by 0.42 (0.31 to 0.51) at hop 16, and reach
  their upper edge from hop 8. The hop-16 forecast carried the loss rate of hops 1 to 6
  forward; under `punchy20` that overstates the loss.
- **What became of the original's condition** in the original's own chains (240 slots per
  hop; 237 under `punchy20` from hop 6):

  | | careful10, hop 1 | hop 16 | punchy20, hop 1 | hop 16 |
  |---|---|---|---|---|
  | only the original version still fits | 0.81 | 0.53 | 0.92 | 0.72 |
  | the original or the near one | 0.10 | 0.17 | 0.04 | 0.09 |
  | nothing left to tell them apart | 0.09 | 0.30 | 0.04 | 0.19 |
  | the original or the far one | 0 | 1 slot | 0 | 0 |
  | only a sibling's version (wrong) | 0 | 0 | 0 | 1 slot |
  | flagged as changed | 0 | 0 | 0 | 3 slots |

  The condition blurs or goes. As far as this coder sees it almost never becomes the
  sibling's version or another specific; the pilot's coder missed some altered details,
  so "almost never" is the coder's count.
- **Pooling would have been wrong for near pairs under `careful10`.** The original's own
  chains score 0.03 to 0.10 lower than the other four sources that hold the same
  condition, with an interval excluding zero at five of the eight hops. The headline
  figures do not pool, and the pooled ones should not be used for that row. For far pairs
  and under `punchy20` the two agree, except far pairs under `careful10` at hop 12 (−0.04).
- **The word limits were exceeded again.** Under `careful10`, 97% of first retellings
  were over 10 words (mean 17.6) and 80% of sixteenth ones (12.7). Under `punchy20`, 51%
  were over 20 words at hop 1 and 15% at hop 16. The "10-word" arm is a 13 to 18 word arm.
- **The reteller is noisy.** Two chains from the same source began with the same
  retelling in 2 of 56 cases in each arm, and at hop 16 their codings agree for a slot in
  112 of 168 cases (`careful10`) and 116 of 165 (`punchy20`).
- **The coder.** No coding was unusable and none needed a second reply. 36 of 1,788
  replies held two answers, 21 of them with a different first answer. The analysis repeated
  on first answers moves no advantage by more than about 0.02 and no all-hops factor by more
  than 0.002. So the caveat on the pilot (it passed on last answers) matters little here.

What this does not show. It is one model retelling and another model coding, in the two
arms chosen because they lost most, on eight topics. The advantage is that of one cautious
test and so a lower bound on what a receiver could do. And, as said above, no outcome
bears on the chain law itself: the result is about a model in which each condition fades
on its own at a constant rate, which the same factor early and late does not reject, and
in which near and far pairs fade alike, which is what was found after the first hop.

### Part "selection": three versions offered, one passed on

At each hop the current version is retold three times, once each under `careful40`,
`careful20` and `punchy20`. In simulation 7 those three, each on its own, kept 100%, 98%
and 85% of conditions present at hop 6, and 95%, 82% and 56% in full. A selector sees the
three in random order and picks one, which becomes the next hop's input. Three selectors:

- **spread**: "Which one is most likely to spread by word of mouth?"
- **inform**: "Which one would you most want to be told, if you had to decide something on
  the basis of it?"
- **random**: no question; each kind of reteller is picked equally often along a chain.

The 16 originals of simulation 7, 2 chains each for spread and inform and 1 for random,
6 hops. Every offered version is coded with the scheme of simulation 7. A selector's reply
is used only if it is a bare number, and it is stored.

What is reported: which reteller's version is picked, against one in three; the picked
version against the mean of the three offered, in words, conditions present and conditions
in full; where the three differ in conditions in full, how often the one picked has the
fewest and the most, against what a uniform pick would score on the same choices; how
often each kind is picked when it has strictly the fewest conditions and when it has not;
the state of the version passed on at each hop; and the differences between the three
selectors at hop 6.

The book's prediction is directional: asked what would spread, the selector picks the
short punchy version more than one time in three, and the chain ends with fewer conditions
than under "inform" or "random". The human evidence on whether caveats cost spread is
mixed (see "Prior work"), so this is not a foregone result. If "spread" shows no
preference for the version with fewer conditions, selection for shareability does not cost
conditions in this instrument. If the selectors pick alike, the selector is not responding
to the question.

Limits, before any result. The selector is a language model answering a hypothetical; it
measures what a model says would spread, not what spreads. The punchy version differs from
the others in wording as well as in conditions, so a preference for it cannot be put down
to either; the split by whether it has the fewest conditions helps a little, and
`--offered punchy20,punchy20,punchy20` offers three versions from one instruction. Three
versions and one selector per hop is not an audience. With 32 chains for spread, 32 for
inform and 16 for random, the run can see a large difference at hop 6 (the three retellers alone differ by 15 points in
conditions present and 39 in full) and not a small one. On fake data this part has no
known truth to recover; the dry run only shows that the pipeline runs and that a selector
built to prefer the shortest version comes out as one. As in simulation 7, the reteller
and the coder are models.

**Run, 3 December 2026** (reteller haiku, selector haiku, coder sonnet with the scheme
of simulation 7, stamp `e445d973bb`): 1,440 retellings, 1,440 codings, 384 choices by a
model and 96 by lot; 3,270 model calls, $9.79 as reported by the CLI, about 55 minutes.
No call failed and nothing is missing. Figure: `out/s8_selection.png`; every number:
`out/s8_selection_summary.txt`. The coder here is simulation 7's, not the one the pilot
tested; how far it can be trusted is in section 7.

Which reteller's version was picked (one in three is no preference):

| Selector | careful40 | careful20 | punchy20 |
|---|---|---|---|
| spread | 0.26 (0.21 to 0.30) | 0.37 (0.30 to 0.42) | 0.38 (0.33 to 0.43) |
| inform | 0.55 (0.46 to 0.63) | 0.22 (0.16 to 0.28) | 0.23 (0.19 to 0.27) |
| random | one third each, by construction | | |

The version passed on at hop 6:

| Selector | Conditions present | In full | Message intact | Claim | Words |
|---|---|---|---|---|---|
| spread | 0.92 (0.82 to 0.98) | 0.78 (0.63 to 0.92) | 0.56 (0.41 to 0.72) | 0.94 | 19.9 |
| inform | 0.99 (0.97 to 1.00) | 0.83 (0.72 to 0.93) | 0.59 (0.41 to 0.78) | 1.00 | 22.4 |
| random | 0.92 (0.83 to 0.98) | 0.77 (0.67 to 0.88) | 0.50 (0.31 to 0.69) | 1.00 | 20.6 |

In plain terms: asked which version would spread, the model shied away from the longest,
most careful one and split about evenly between the two short ones, and chains run that
way lost conditions no faster than chains where the version was drawn by lot. Asked which
version it would want to be told, it took the long careful one over half the time, and
those chains still had nearly every condition at hop 6.

- **The selector responds to the question.** The two questions give opposite preferences
  for the 40-word version (0.26 against 0.55), and neither selector leans on the position
  a version was shown in (0.30 to 0.35 for each of the three places).
- **The first half of the prediction is not shown.** "Spread" picks the punchy version
  0.38 of the time, with an interval that reaches one in three, and the careful 20-word
  version as often (0.37). What it does is avoid the 40-word one. The version it picks is
  not reliably shorter than the mean of the three offered (−0.26 words, −0.68 to 0.13).
- **"Spread" shows no preference for fewer conditions.** In the 64 choices where the
  three versions differ in conditions in full, its pick has the fewest 0.44 of the time,
  where a uniform pick on the same choices would 0.46, and the most 0.56 against 0.52.
  When the punchy version has strictly the fewest it is picked 6 times of 23, and 67 of
  169 when it has not. By the reading written above before the run, selection for
  shareability does not cost conditions in this instrument.
- **The second half is half met.** At hop 6 the "spread" chains have fewer conditions
  present than the "inform" chains (−0.07, −0.16 to −0.02) and the same as the random
  ones (0.00, −0.04 to 0.05). In full the differences are −0.05 (−0.20 to 0.08) and 0.01
  (−0.07 to 0.10). So choosing for spread costs nothing against not choosing; what
  differs is that choosing to be informed protects: "inform" against random is +0.07
  present (0.00 to 0.17) and +0.06 in full (−0.02 to 0.17). One interval of these six
  excludes zero, and the intervals are too narrow, so this is a direction and not a size.
- **Why "inform" protects.** It prefers the 40-word version, which on its own kept every
  condition in simulation 7, and among versions that differ it picks the one with the
  most conditions in full 0.65 of the time (a uniform pick: 0.54) and the one with the
  fewest 0.35 (0.44). Its pick is 1.2 words longer than the mean offered (0.6 to 1.8).
- **The claim.** Two of the 32 "spread" chains are coded without the claim at hop 6, and
  none under the other two selectors. The state of the claim was the least reliable part
  of this coding scheme in simulation 7 (kappa 0.35 on its three levels), and two chains
  is two chains.
- **Against no selection.** The three retellers alone, in simulation 7, had 1.00, 0.98
  and 0.85 of conditions present at hop 6, and 0.95, 0.82 and 0.56 in full. All three
  selection chains fall between the careful 20-word arm and the punchy one, as a mixture
  would.

What this does not show is in "Limits" above, and it stands: a model's answer to "which
would spread" is not spreading, three versions and one selector are not an audience, and
with 32, 32 and 16 chains only a large difference could have been seen. What the run adds
is narrower than the book's prediction: in this instrument the loss of conditions comes
from how the retellings are made, and a selector asked for shareability neither adds to
it nor removes it, while one asked for usefulness removes some.

### A second measure on the line-up's chains: a forced-choice reader (`s8_reader.py`)

Written in a second session, and run after the line-up (the result is at the end of this
part). The line-up measures the advantage through the coder: which versions of each condition a retelling
still fits. `s8_reader.py` asks the other question of the same retellings. A blind reader
sees one retelling and four candidate sources, the original with its three near siblings
or with its three far ones, and must name the one it descends from. It makes no
retellings and reads only `llm/s8_lineup/`, so it cannot run before the line-up, and so
not before the coder has passed the pilot.

- **The measure** is the reader's edge over chance, `(4 · share correct − 1) / 3`. When
  each of the four candidates is the source of equally many readings, that is the average,
  over the twelve ordered pairs of candidates, of the advantage of the test "the reader
  says x". In expectation it is therefore at most the largest advantage among those pairs.
  It is not a lower bound for any one pair, and the figure from a sample is an estimate.
  Six of the twelve pairs are between two siblings, which differ in two conditions; the
  output gives the pairs with the original and the pairs between siblings apart.
- **Why have it beside the coder.** The coder's advantage is computed from item codes by a
  rule. The reader is a receiver who actually has to choose, so it also registers a
  retelling that has moved onto a neighbouring source, and it has its own failings: a
  model reader that leans on the original, or on a label. The output shows both leanings.
  If coder and reader disagree about where the advantage goes, that is a finding about the
  instrument.
- **Safeguards**, from an independent review made before any call. The true source sits
  under each of the four labels exactly four times in every cell of 16 readings, so a
  reader that falls back on one label scores zero and not chance plus noise. Every reply
  is kept; after two replies that are not a bare letter the reading is recorded without a
  choice and counted as a quarter correct, so readings do not drop out where the reader
  balks. Readings go to a file named after a stamp of the prompt, the layout of the
  message, the labels, the ordering rule, the reader model and the materials, and each row
  carries a hash of the text read, the time and the CLI flags. The script refuses to read
  if the CLI would give the reader tools or the user's settings files. A fake reader can
  write only into a dry-run folder.
- **The fit** is `share correct = 1/4 + 3/4 · a · cʰ` by binomial likelihood over all hops
  read. A first version fitted a line to the logarithm of the edge and left out hops at or
  below chance; on simulated readers with a true factor of 0.5 to 0.7 it reported about
  0.8 to 0.86. The present fit recovered 0.9 and 0.7 on simulated readers and returned
  about 0.69 for a true 0.5: fast decay leaves one informative hop and is not pinned
  down. The fitted `c` describes how one reader's average edge falls. It is not the
  one-hop constant of `Noisy.lean`, which is a worst case over pairs and tests.
- **Not done.** The row records the model asked for, not the model that answered. There is
  no repeat reading of the same retelling, so noise in the reader is not separated from
  noise in the chain. Near and far share the original's retellings; the output compares
  them topic by topic for that reason.

On fake data from the line-up's dry run the script reads 2,048 retelling-and-line-up
pairs, resumes without repeating any, and gives the same rows whether run in one go or
after `--limit 24`. That checks the plumbing and nothing else.

**Run, 3 December 2026** (reader sonnet, stamp `639baff8c4`): 2,040 readings, eight fewer
than planned because of the chain that stopped; 2,069 model calls, $11.31 as reported by
the CLI, about 33 minutes. A first 24 were read and looked at before the rest. 27 readings
needed a second reply. 10 ended without a choice, all in the far line-up; in the ones I
read, the reader says that two or three candidates fit equally and will not pick. They
count as a quarter correct. Figure: `out/s8_reader.png`.

The reader's edge over chance among four candidates (0 is chance, 1 always right), with
intervals over the eight topics:

| Arm | Line-up | Hop 1 | Hop 4 | Hop 8 | Hop 16 | Fitted `c` per hop |
|---|---|---|---|---|---|---|
| careful10 | far | 0.96 (0.90 to 1.00) | 0.82 (0.75 to 0.90) | 0.68 (0.54 to 0.81) | 0.74 (0.62 to 0.87) | 0.976 (0.958 to 0.990) |
| careful10 | near | 0.73 (0.52 to 0.88) | 0.63 (0.44 to 0.79) | 0.56 (0.40 to 0.73) | 0.50 (0.38 to 0.60) | 0.975 (0.954 to 0.988) |
| punchy20 | far | 1.00 | 0.94 (0.85 to 1.00) | 0.87 (0.75 to 0.98) | 0.83 (0.67 to 0.96) | 0.984 (0.968 to 0.996) |
| punchy20 | near | 0.94 (0.83 to 1.00) | 0.92 (0.81 to 0.98) | 0.87 (0.77 to 0.98) | 0.81 (0.68 to 0.93) | 0.989 (0.976 to 0.998) |

- **The reader and the coder give the same picture.** The edge falls with depth at the
  factors the coder gave (coder 0.971 and 0.968 under `careful10`, 0.985 and 0.987 under
  `punchy20`), by the same factor for near and far line-ups, with near lower from the
  first retelling under `careful10` and hardly lower at all under `punchy20`. So the
  finding that near and far pairs fade alike does not come from how the coder's lists are
  turned into a receiver. The closest like-for-like figure is the reader's average
  advantage over the pairs that include the original, against the coder's advantage:

  | | Hop 1, reader | coder | Hop 16, reader | coder |
  |---|---|---|---|---|
  | careful10, far | 0.94 | 0.94 | 0.75 | 0.58 |
  | careful10, near | 0.71 | 0.73 | 0.47 | 0.45 |
  | punchy20, far | 1.00 | 0.97 | 0.83 | 0.77 |
  | punchy20, near | 0.94 | 0.91 | 0.81 | 0.73 |

- **Where they part.** The reader is somewhat higher at late hops, most for far pairs
  under `careful10`, where its edge turns up after hop 8 (0.68, 0.72, 0.74) and the
  coder's advantage keeps falling (0.70, 0.64, 0.58). The coder's receiver flips a coin
  whenever two versions still fit, so its figure is a lower bound, and a reader who has
  anything else to go on will sit above it. There is no interval for the difference
  between the two instruments, and the reader's own intervals at those hops are about
  ±0.12. I would not build on the upturn.
- **The reader falls back on the original.** Under `careful10`, a retelling that
  descends from a near sibling is read as the original in 25% of cases at hop 1 and 44% at
  hop 16, and as another sibling in 2% at most; the original's own retellings are read
  right 88 to 100% of the time. When the condition that marks a sibling is gone, the
  reader's answer is "the original". Because each candidate is the source equally often,
  that fallback earns no edge, but it means the share right for the original alone says
  nothing.
- **No lean on a label.** The first label shown was chosen 17 to 33% of the time across
  the 32 cells, around the 25% it should be.
- **Numeric near siblings are harder than categorical ones** for the reader in both arms:
  0.57 against 0.69 correct over all hops under `careful10`, 0.83 against 0.94 under
  `punchy20`. That is a difference in level. The reader gives no rate for the two kinds.
- **Repeat chains.** At hop 16 the two chains from one source get the same choice in 78
  to 90% of cases.
- **Unbalanced cells.** Under `punchy20` from hop 6 a cell has 63 readings, not 64, and
  the original is the source of one fewer than each sibling; the edge there is close to
  the average advantage and not equal to it.

Two cautions. The reader and the coder are built differently but are the same model
(sonnet), reading retellings made by one other model; their agreement is agreement
between two procedures, not between two independent judges. And nothing here was read
twice, so the reader's own noise is inside every figure.

### Size and commands

| Part | Retellings | Codings | Choices | Model calls |
|---|---|---|---|---|
| pilot | | 437 | | 437 |
| lineup | 3,584 | 1,792 | | 5,376 |
| reader, on the line-up's retellings | | | 2,048 | 2,048 |
| selection: spread and inform | 1,152 | 1,152 | 384 | 2,688 |
| selection: random | 288 | 288 | | 576 |
| all, without the reader (`--part all`) | | | | 9,077 |
| all, with the reader | | | | 11,125 |

As run, the line-up made 3,573 retellings and 1,788 codings: one chain was stopped at hop 5
(see the run above), which also took 8 readings from the reader, leaving 2,040.
Simulation 7 was 2,880 calls. Run the pilot first and read it before the rest; the
line-up refuses to start otherwise. The parts run separately, and the script asks before
starting. `--hops 8 --judge-hops all` gives the
line-up at 3,584 calls; `--chains`, `--arms`, `--sel-chains`, `--random-chains`,
`--sel-hops` and `--selectors` make either part smaller.

```
python3 s8_materials.py --texts                          # the versions and the 56 source texts
python3 s8_lineup_selection_cli.py --dry-run --part all  # no model calls; checks the analysis
python3 s8_lineup_selection_cli.py --smoke               # 35 calls; prints every answer in full
python3 s8_lineup_selection_cli.py                       # the pilot, 437 calls
python3 s8_lineup_selection_cli.py --part lineup         # 5,376 calls
python3 s8_reader.py --limit 24                          # a first 24 readings of the line-up, to look at
python3 s8_reader.py                                     # the rest of the 2,048 readings
python3 s8_lineup_selection_cli.py --part selection      # 3,264 calls
python3 s8_lineup_selection_cli.py --analyze --part all  # redo the analysis of what is on disk
python3 s8_check_intervals.py --runs 100                 # how far the intervals can be trusted
```

## Prior work, checked after simulation 7

Simulations 6 and 7 were designed without a literature search, which the rule this library
follows elsewhere forbids. One was done before simulation 8 is run: a research subagent
made about 37 searches and read the papers below, in full text unless marked. I did not
read them myself. A second pass confirmed that the first and the last of them exist with
the titles and abstracts given; the figures were not checked a second time. Citations are
at the end of the section.

**Language models in chains.**

- *Ghafouri and Ferrara (2026, preprint)* is the closest. Chains of 100 steps, 100
  replications, agents told to share the important parts of a 195-word news item with 26
  annotated elements. About 9 of 26 survive at step 100, two-thirds of the loss falls in
  the first 20 steps, and then there is a plateau. Hedges have a half-life of about one
  step. Across ten texts on one topic, from hedged to assertive, the spread in
  assertiveness collapses toward a moderate default: hedged texts become firmer and
  assertive ones milder. (Body read through a summarising fetch.)
- *Acerbi and Stubbersfield (2023)*: three-step chains with a "summarise, shorter" prompt;
  most change at the first step, then stable. *Mohamed et al. (2025)*: 100-step
  translation and rephrasing chains; near-zero temperature and tighter prompts largely
  stop the decay after two steps. *Perez et al. (2024)*: 50 generations, six models; every
  measured property (toxicity, sentiment, difficulty, length) converges to an attractor,
  and how strongly the seed still matters is measured by a regression slope.
- Single-pass work on what summaries do to qualified claims: *Peters and Chin-Yee (2025)*
  find model summaries of research nearly five times as likely as expert ones to
  generalise beyond the source; *Belem et al. (2026)* find rewriting raises expressed
  certainty more often than it lowers it; *Nnamdi et al. (2026)* find that the commonest
  distortion is omitting a qualified claim, with "scope shift" a separate, rarer category;
  *Isch and Jennings (2026)* find summaries that stay technically correct while inflating
  causal reach. (The last three: abstract and parts.)

**People in chains.**

- *Kreiss, Franke and Degen (2019)*: crime stories with hedged evidence, five generations.
  The share of hedges falls each generation, and length falls from about 159 words to
  about 25.
- *Moussaïd, Brighton and Gaissmaier (2015)*: spoken chains of up to ten people about a
  health risk, 61 coded units. The chance that a unit disappears at a step is high for the
  first two people and then levels at about 0.2.
- *Graeber, Noy and Roth (2025, discussion paper)*: one hop, over 5,000 people, spoken
  relay of a forecast with incentives for accuracy. Listeners lose 34% of their
  sensitivity to the claim's direction and 91% of their sensitivity to its reliability;
  nearly every relayed message states the claim and about a third mention reliability.
  (Introduction read.)
- *Sumner et al. (2014, 2016)*, which the book's experiment note already builds on:
  caveats appear in about one press release in seven, and a news story carries one about
  half the time when the release did and about one time in ten when it did not.

**Selection.** *Stavrova et al. (2024)*: in 2.16 million tweets about scientific findings,
more uncertain messages are shared less, by about 4% per standard deviation within a user;
in an experiment with model-written certain and uncertain versions of one message, people
are less willing to share the uncertain one (d = 0.22). Against that, Sumner et al. (2016)
find caveats do not reduce news uptake, *Berger and Milkman (2012)* find longer articles
more often make the most-emailed list, and *Heath, Bell and Sternberg (2001)* find
plausibility raises willingness to pass a story on while complex plots lower it.

**What this does to the results above.**

- *The claim outlasting its conditions* is the best supported of the findings here, and
  far stronger in people after one hop (34% against 91%) than the 11 to 15 points seen in
  simulation 7 after six.
- *The shape of the loss.* Simulation 7 reports a condition still being lost at hops 4
  to 6, and an extrapolation at a constant rate. Prior chains, in models and in people,
  find loss front-loaded and then a plateau; six hops cannot tell a steady rate from the
  early part of such a curve. The extrapolation to "some tens of hops" assumes the shape
  prior work argues against, and should be read as an upper end of how fast, not as an
  estimate.
- *How fast.* A half-life of one step for hedges under an open instruction, and about 0.2
  per step for units in spoken human chains, are both far above the 3% per hop seen here.
  People in these studies also shorten much more (159 words to 25) than the model did
  under "at most 10 words" (33 to 13). The model with the text in front of it is a much
  more faithful reteller than a person, which is one more reason none of this is evidence
  about people.
- *Kept every item and changed the message* (16 of 150 in the second coder's sample) has
  single-pass analogues in the work on generalisation and inflated causal reach. The
  shift need not inflate the claim. In one example of section 7 a limitation became a
  verdict against the claim, which weakens it, and Ghafouri and Ferrara find hedged and
  assertive texts both moving toward a moderate default.
- *What simulation 8 would add.* The search found no test of which of two near-identical
  sources a retelling came from as a function of depth, no estimate of how fast that
  distinguishability contracts per hop for text, no chain in which a selector chooses
  among whole retellings at each hop, and no multi-hop tracking of scope conditions as
  their own category. Simulation 8 would give the first, a lower bound on the second for
  chosen pairs and one test, and the third. That is three targeted searches for each of
  the first three, in a literature that moved fast in 2026; it is "not found", not "new".
  On selection the human evidence is mixed, so the book's directional prediction is not a
  foregone result.

Sources, as given by the subagent:
Acerbi and Stubbersfield, *PNAS* 120(44), 2023 ·
Belem et al., arXiv:2606.07951, 2026 ·
Berger and Milkman, *J. Marketing Research* 49(2), 2012 ·
Ghafouri and Ferrara, arXiv:2602.17674, 2026 ·
Graeber, Noy and Roth, ECONtribute Discussion Paper 371, 2025 ·
Heath, Bell and Sternberg, *JPSP* 81(6), 2001 (working-paper version read) ·
Isch and Jennings, ACL 2026 ·
Kreiss, Franke and Degen, *Proc. CogSci* 41, 2019 ·
Mohamed et al., arXiv:2502.20258, 2025 ·
Moussaïd, Brighton and Gaissmaier, *PNAS* 112(18), 2015 ·
Nnamdi et al., AACL 2026 ·
Perez et al., arXiv:2407.04503, 2024 ·
Peters and Chin-Yee, *R. Soc. Open Sci.*, 2025, doi 10.1098/rsos.241776 ·
Stavrova et al., *PNAS Nexus* 3(10), 2024 ·
Sumner et al., *BMJ* 349:g7015, 2014, and *PLoS ONE* 11(12), 2016.

## What this changes for the book's experiments

1. **Measure advantage, in a line-up.** Ask receivers to pick the original out of a fixed
   set, and look at the excess over chance. The share who "got it" has a floor and does not
   go to zero even when the model holds exactly.
2. **Vary how different the candidates are.** If close and distant candidates are confused
   at the same rate, retellers forget; if close ones go first, they drift. This is the
   cheapest way to tell the two apart, and it bears directly on whether conditions are lost
   because they are "keys" or simply because they are fine distinctions.
3. **Rerun the same chains.** It is the only design here that separates noise in a person
   from differences between people.
4. **Redundancy.** How much repeated exposure helps depends on whether what people fall
   back on can pass for the original: with two routes the gain runs from nothing to
   a(1 − a), and on a tree the threshold reported for the two-idea case is 1/c² against 1/c
   when the fallback cannot pass for the original. That is measurable.
5. **Size.** About 30 finding-chains are enough for a per-hop retention gap of 0.2 and too
   few for 0.1; depth-10 effects need tens of chains at c = 0.9 and thousands at c = 0.7.
6. **Pressure and coding.** Neither a word limit nor an instruction to be punchy or to
   remember only the gist reproduced the stripping of conditions in a language model; the
   claim outlasted its conditions by 11 to 15 points in the two lossy arms. Memory, delay,
   audience and selection between versions were not tried. Two model coders agree well on
   whether a condition is present (kappa 0.82), fairly on whether it kept its specifics
   (0.69) and poorly on the three-level state of the claim (0.35). Whether human coders
   show the same pattern is untested; it argues for making presence the primary code.
7. **Make the line-up hard, and the chain long or the budget tight.** With two variants
   that share no condition, the source stayed identifiable through six hops in every arm,
   so nothing was learned about how the advantage decays. Variants that differ in one
   condition, or a line-up of several, would put the measure where it can move. Simulation 8
   is written to do this with a language model.
8. **Code what the message says, not only which items survive.** In one coder's sample,
   16 of 150 retellings said something materially different from the source, 13 of them
   with the claim and every condition still coded present: a limitation turned into a
   verdict, or a condition turned into the finding. Most came from two originals, so the
   rate is uncertain (4 to 20%), but item counts miss it at any rate.
