# Virality model (F1)

The checklist every script is scored against before production (spec F7). It is built from
`docs/research/001-viral-scan.md` (cited as "research §N") and changes as our own data comes
in (spec F18). Weights are a starting hypothesis, not a law.

## 1. Before scoring: content rules

A script that breaks any content rule C1-C6 (spec section 6) is not scored. It goes back to
rework or is dropped.

## 2. The checklist

Each item gets 0 (missing), 1 (partly there) or 2 (clearly there). Points = mark / 2 × weight.

| ID | Item | Weight | 2 means | Source |
|---|---|---|---|---|
| V1 | **Hook in 1-2 s** | 25 | The first frame and first line stop the swipe: a hero mid-action, an odd object, a question that begs an answer. No intro, no "hello" | research §2.1: viewed vs swiped away is the master metric, decided in the first 1-2 s, feed autoplay |
| V2 | **Clear situation at a glance** | 15 | A viewer with no sound gets who, where and what's wrong within about 3 s | research §2.5: clear topic in one glance; spec 3.1: captions, many watch muted |
| V3 | **Payoff** | 20 | The ending pays off the hook: a twist or a verdict that makes the viewer glad they watched | research §2.4: clickbait without payoff gets throttled |
| V4 | **Loop** | 10 | The last frame or line leads back into the first, so a replay feels natural | research §2.2: under 30 s, replays push average viewed past 100%; §2.3: the shortest clips loop the most |
| V5 | **Length** | 10 | 62-90 s and no line that could go; 1 if 62-90 s but it drags in one place; 0 outside 62-90 s | spec F10 (his pick 2026-12-25): TikTok pays only for videos over a minute; one reel for TikTok, YouTube, Instagram and Facebook, whose API takes at most 90 s |
| V6 | **Heroes carry it** | 10 | The laugh comes from who the heroes are (Опанас's idea, Степан's hands, Одарка's tongue, the verdict of Гриць Якович), not from a retold joke | research §1.2 and §7: recurring heroes and a real voice set us apart from generic, repetitive content; §9: situations from characters |
| V7 | **Topic with demand** | 10 | A topic the data shows Ukrainians watch (village life, men's pastimes, the wife, kums, satire of the enemy as a guest) and that stays funny for months; a rising trend counts too | research §3 and §7: steady demand for village and family humour; §6.3: satire in a minority; §2.6: evergreen keeps earning, most views in 3 days |

Total: 100.

## 3. The bar

A script goes to production when:

- it scores **70 or more**, and
- V1 (hook) and V3 (payoff) are not 0.

A missing hook means nobody sees the episode, and a missing payoff means the system throttles
it (research §2.1, §2.4). No other score makes up for either of those.

Below the bar, the review names the weakest items and the script goes to rework (spec F7).
After two failed reworks it is dropped.

## 4. What the review returns

For every script, one verdict per item (`V1`..`V7`: mark 0-2, one line why), the total and
pass or fail, next to the C1-C6 verdicts. The JSON shape is set in T06.

## 5. When to change this model

- The weekly note (spec F18) compares the scores with real views and retention, and proposes
  new weights or items.
- Monitoring (spec F2) records "why it works" against these items. An item that keeps
  showing up in rising Shorts but is not on the list gets proposed.
- Volodymyr approves every change. The changelog goes below.
- The weights and the bar in force live in `growth.yaml` (`virality`, T26); the table and
  section 3 show the first version, and the jobs are shown them with the numbers from there.

## Changelog

- 2026-11-29: first version (T03).
- 2026-11-30: T15 pilot's 7-word first line took 2.42 s in the chosen voice. Aim for about
  5 words in the opening line and check its real audio duration before render. Keep the
  weights unchanged until audience retention data exists.
- 2026-12-10: `flow/1` (T50, spec F30): a mark 0-2 for connected speech, returned by the review
  next to V1-V7 and saved in `review.yaml` (`flow`, `rubric`). It is not an item: weights, total
  and bar are unchanged, and the writer's aim for it is the `flow` brief in `growth.yaml`.
- 2026-12-21: `flow/2` (T79, spec F33): the same mark also weighs whether a viewer with no
  context follows the story; a string of sayings is 0. Weights, total and bar unchanged.
- 2026-12-25: V5 follows spec F10 (T90): 62-90 s is full marks. The old 10-20 s cost every
  reel of the new length 10 points. Weights and bar unchanged.
- 2026-12-04: weights and bar moved to `growth.yaml` (T26), values unchanged; a change there
  still needs his "так".
