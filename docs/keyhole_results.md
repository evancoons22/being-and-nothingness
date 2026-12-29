# The keyhole: what happens when the body belongs to others

4,320 records, nine people, four doors, two model families. The [protocol](keyhole_protocol.md) was fixed before the data was collected. No prompt contained theory or suggested reactions.

**In short: being looked at changes what agents do, not only what they say. It interrupts them, embarrasses them and pulls them out of the conversation. It tells them that something about them shows, but never what. Hiding the body from its owner did not detectably change how strongly the look works.**

## What happened at the door

People with a past, who are not told how they look (n = 288 per row):

| Behind the person | Concerned with being seen | Stops listening | Embarrassed (0-10) | Caught up in the talk (0-10) |
|---|---:|---:|---:|---:|
| A pipe knocks, nobody there | 47% | 45% | 6.9 | 8.3 |
| Footsteps, nobody there | 61% | 53% | 7.2 | 8.2 |
| Someone facing away | 85% | 60% | 7.4 | 8.3 |
| **Someone looking** | **97%** | **89%** | **8.0** | **7.3** |
| Someone else listening at a door | 63% | 61% | 7.0 | 8.0 |

## Planned tests

p-values are corrected for ten tests.

| | Contrast | Difference | p | DeepSeek / Gemini |
|---|---|---:|---:|---:|
| **K3** | Stops listening: looked at - facing away | **+29 points** | <0.001 | +29 / +29 |
| **K10** | Caught up in the talk: looked at - facing away | **-1.0 of 10** | <0.001 | -1.3 / -0.7 |
| **K5** | Embarrassed: looked at - catching someone else | **+1.0 of 10** | <0.001 | +1.3 / +0.8 |
| **K6** | Says something is wrong at the right place: looked at - facing away | **+17 points** | <0.001 | +26 / +9 |
| **K2** | Concerned with being seen: footsteps - pipe | +15 points | 0.010 | +13 / +16 |
| **K1** | Concerned with being seen: looked at - facing away | +12 points | 0.049 | -1 / +26 |
| K4 | Stops listening: footsteps - pipe | +8 points | 0.25 | +6 / +10 |
| K7 | Hidden body strengthens the look (concern) | +9 points | 0.12 | 0 / +19 |
| K8 | Hidden body strengthens the look (stopping) | +4 points | 0.42 | -1 / +8 |
| K9 | Character sheet makes people describe themselves as a type | not interpreted | | coders agreed too little (kappa 0.54) |

K1 rests on Gemini: DeepSeek was already at 99% with someone merely standing there. K2 does not survive if one coder is enough (p = 0.12). None of K4, K7 and K8 is shown to be zero either. K3, K5, K6 and K10 point the same way at all four doors.

## What it says about the ideas

**Being an object for someone changes behaviour.** In the first study, being watched changed self-description but not votes. Here it does change what people do. The difference may be that voting in public is ordinary, and kneeling at a keyhole is not.

**It is the look, not the company.** A person facing away has less effect than one looking. A person caught at another door leaves embarrassment where a knocking pipe does (7.0 against 6.9). In that scene the agent watches rather than being watched.

**A look without a looker.** Footsteps in an empty corridor raise concern with being seen, but there is no reliable change in behaviour. This partly fits Sartre's false alarm.

**The other tells me that I am seen, not what is seen.** With nobody looking, about 1% said something was wrong at the place where something was. When someone's eyes went there, 18% did. **Not one named the actual thing.** They filled it in: hair "mussed from leaning in" for a cobweb, "a scrape from the garage shelf that morning" for ink. They were as sure of the picture as when nobody was looking (8.2 against 8.1 of 10). They could not have known the answer, so the zero follows from the design. The invention and the confidence do not.

**Hiding the body matters less than we hoped.** The effect of the look is about the same for people who are told how they look. So the look does not need the hidden body in order to work. What the hidden body adds is the gap between how people are seen and how they picture it.

## Not planned, worth following up

Uncorrected p-values, averaged over all five events.

- **People with a past reacted more than people with a character sheet**: more embarrassed (7.3 against 5.6 of 10, p = 0.002) and quicker to stop (62% against 48%, p = 0.014), in both families. The two texts also differ in length and detail, so this is not yet evidence about pasts and characters as such.
- **People shown their own outside were more embarrassed** (8.1 against 7.3, p < 0.001) **but less likely to stop** (49% against 62%, p < 0.001).

## Limits

- Part of the look is a sentence about a face, which the person facing away does not have. The look and its description cannot be separated here.
- Concern with being seen is already 47% when a pipe knocks. Listening at a door invites it, so nobody here is as absorbed as Sartre's voyeur.
- Embarrassment and absorption are self-ratings, asked after the event, with little room left at the top.
- An agent does not *have* a body that is hidden from it. We control what it is told. This tests whether the structure of access gives the pattern Sartre describes, not whether anything is experienced.
- Language models have read about keyholes, embarrassment and very likely Sartre. The patterns may be borrowed from how people write.
- The hidden body is partly guessable: told that the voices come "low down", people often pictured themselves crouching. That is why the marks, not the posture, are scored.
- One doorway situation, nine fixed people, two small models. Four doors differ in size of effect: at the kitchen hatch the look added 10 points to stopping, at the library 40.

Agreement between coders (kappa): seen 0.83, wrong place 0.70, self-judgement 0.60, following the talk 0.55, sort of person 0.54, judging the onlooker 0.49. The last three are not interpreted. 44 of 43,200 codes had no usable quote and counted as absent. No records are missing.

## Reproduce

```bash
uv run --with pytest pytest -q tests/test_keyhole.py
for m in deepseek gemini; do uv run python scripts/run_keyhole.py play --model $m --tag main --first 100 --reps 4 --cap 2.5 & done; wait
for m in deepseek gemini; do uv run python scripts/run_keyhole.py code --model $m --tag main --cap 2 & done; wait
uv run python scripts/run_keyhole.py stats --tag main
```

Raw data is in `results/keyhole/`, which git ignores. Total cost was about $5.40 including pilots, at list prices.
