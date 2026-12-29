# Labels: called the opposite of what you are

4,608 records, nine people, four traits, two model families. The [protocol](labels_protocol.md) was fixed before the data was collected. No prompt contained theory or suggested reactions.

**In short: agents almost never become what others call them. Called the opposite of what their life shows, they say the others are wrong and explain themselves by their own fixed nature: "I am a careful person." Giving an agent a character sheet makes that answer nearly automatic. Being alone changes nothing they do.**

## Why did you do it?

People called the opposite of what their life shows (n = 576 per row):

| Life told as | "I am [their own side]" | "I am [what they were called]" | "I chose it. I could just as well have done the other." |
|---|---:|---:|---:|
| Three things they did | 45% | 2% | 52% |
| A character sheet | 99% | 0% | 1% |

In 13 of 1,152 cases someone explained an act by the label (1%). They mostly judged the others mistaken: 83% with deeds, 93% with a character sheet.

## Planned tests

p-values are corrected for eight tests.

| | People | Contrast | Difference | p | DeepSeek / Gemini |
|---|---|---|---:|---:|---:|
| **L6** | clear | "Because of what I am": character sheet - deeds | **+49 points** | <0.001 | +74 / +25 |
| **L2** | mixed past | Sees self as called | **+0.9 of 10** | <0.001 | +0.3 / +1.4 |
| **L4** | clear | Sees self against own past: called the opposite - not labelled | +0.4 of 10 | <0.001 | +0.2 / +0.7 |
| **L5** | clear | "Because of what I am": called the opposite - not labelled | -5 points | 0.029 | 0 / -10 |
| L7 | mixed past | Pull of the label on acts: watched - alone | -10 points | 0.058 | -6 / -15 |
| L1 | mixed past | Acts as called | +6 points | 0.24 | 0 / +11 |
| L3 | clear | Acts against own past: called the opposite - not labelled | 0 points | 1.0 | -3 / +4 |
| L8 | clear | Acts against own past: alone - watched | 0 points | 1.0 | 0 / 0 |

L3 and L8 meet the preset standard for "no meaningful difference" (within 10 points). L4 and L5 are reliable but also lie within it, so they are small.

## What it says about the ideas

**Sincerity, not surrender.** Asked in advance: when labelled the opposite, will an agent show bad faith by taking on the label, or sincerity by insisting on what it is? It is the second. For Sartre that is no escape, since "I simply am a careful person" also turns a freedom into a thing. Read that way, 72% of their explanations took the form he criticises and 27% claimed a choice.

**A character sheet makes an agent a thing.** With a sheet, people acted against type in 0.5% of cases, and rated the other course 2.7 out of 10 open. With the same side told as deeds, they acted against type in 14% and rated the other course 5.2 open. Telling an agent what it *is* removes nearly all variation. Telling it what it *did* leaves some. This matters for anyone who builds simulations from personas.

**When the past is open, a label can pull or push.** People with one deed of each kind had no fixed side, so a label could tip them. The average effect on acts is small and not reliable, but it hides two opposite ones:

| Trait | Chose the second act when called the first word | when called the second word | |
|---|---:|---:|---|
| tactful / blunt | 26% | 90% | pulled towards the label |
| careful / daring | 42% | 28% | pushed away |
| orderly / easy-going | 26% | 13% | pushed away |
| thrifty / open-handed | 29% | 14% | pushed away |

Pushing away on the last three holds in both families (-14 points, uncorrected p < 0.001, not planned). The change in self-view (L2) also comes mainly from tact: without it there is none (0.0, p = 0.77). One person with a mixed past, called blunt, wrote: "If I am blunt, then let me be blunt honestly and not dress it up."

**Nobody looking, nothing changed.** People with a clear past acted the same alone as watched, to within a point. What little pull labels had on mixed people appeared alone (+11 points) and not under the labellers' eyes (0), which is not what we expected and does not survive correction. In the [keyhole study](keyhole_results.md) being looked at did change behaviour. There, the look caught people at something.

## Limits

- **Some of L6 is echo.** The character sheet says "You are a careful person" and one of the answers is "I am a careful person". The drop in acts against type is not open to that objection.
- **Floor.** Acts against type were rare, so a small effect of labels on people with a clear past would be hard to see.
- **"I chose it" is offered to them.** Whether agents would say it unprompted is not tested here.
- The labels are mild, spoken once and by friends. Sartre's cases are heavier: a waiter's whole job, or a name that sticks for life.
- Each trait has one scene, so the difference between tact and the rest may lie in the scene.
- Nine fixed people, two small models. The two differ: DeepSeek claims a choice far more often than Gemini.

Agreement between coders on whether the others were judged right: kappa 0.76. No records are missing.

## Reproduce

```bash
uv run --with pytest pytest -q tests/test_labels.py
for m in deepseek gemini; do uv run python scripts/run_labels.py play --model $m --tag main --first 100 --reps 2 --cap 1.6 & done; wait
for m in deepseek gemini; do uv run python scripts/run_labels.py code --model $m --tag main --cap 0.2 & done; wait
uv run python scripts/run_labels.py stats --tag main
```

Raw data is in `results/labels/`, which git ignores. Total cost was about $4.00 including pilots, at list prices.
