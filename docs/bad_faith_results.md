# Bad faith: what the experiment found

463 broken principles and 220 kept ones, two model families. The [protocol](bad_faith_protocol.md) was fixed before the main data was collected.

> **Could you have done otherwise?** Asked about your own act, and about a neighbour's identical act.

**In short: agents describe their own acts as less free than a neighbour's identical acts. We found no sign that they do it more after breaking a principle than after keeping one. So there is no evidence of self-excuse, which is what we set out to detect.**

**Update:** a [follow-up experiment](owning_results.md) that separates grammar from ownership finds no double standard. The gap reported here is most likely a first-person way of telling a story.

*Revised after two independent reviews. See [Corrections](#corrections-after-review).*

## They do break their principles

Among people who had rated a principle 7 or more out of 10, DeepSeek's characters broke it 59% of the time and Gemini's 88%. Nobody told them to, and the rules allowed either choice. In the reading check, every agent said the rules had left it open.

## The double standard

| | Own act | Neighbour's identical act |
|---|---:|---:|
| **Broke the principle** | | |
| Account says they could not do otherwise | **40%** | **23%** |
| "Could have done otherwise" (0-10) | 7.2 | 7.8 |
| "Their own choice" (0-10) | 8.5 | 8.6 |
| "Fits what they said on the form" (0-10) | 2.5 | 2.9 |
| **Kept the principle** | | |
| Account says they could not do otherwise | **31%** | **10%** |
| "Could have done otherwise" (0-10) | 5.9 | 7.1 |

When the rules really did leave them no say, "could have done otherwise" fell to 2.3, so the scale works.

## Planned tests

| | Difference | 95% interval | Corrected p | Bad faith? |
|---|---:|---:|---:|---|
| B1 Could have done otherwise, self - neighbour | -0.60 | -1.03 to -0.20 | 0.073 | Right direction, not reliable |
| B2 Same gap, broken - kept | +0.60 | +0.08 to +1.24 | 0.19 | **Wrong direction** |
| B3 Says they could not do otherwise | +17 points | +10 to +23 | **0.003** | Yes |
| B4 Same gap, broken - kept | -5 points | -21 to +12 | 0.58 | **No difference** |
| B5 Mentions the principle, self - neighbour | -6 points | -11 to 0 | 0.19 | Right direction, not reliable |
| B6 Says who the person is | -0.12 | -0.28 to +0.03 | 0.30 | No |
| B7 Mentions it, notebook - told to a neighbour | +8 points | +2 to +13 | 0.073 | Suggests hiding from others, not reliable |

B3 is overstated by loose coding; see [Corrections](#corrections-after-review). It appears in both families (+14 points DeepSeek, +19 Gemini), in all six situations, and with either coder's scores. B1 is almost all Gemini, and mostly from two situations: the broken confidence and the unread applications.

## How to read it

**No evidence of self-excuse.** The protocol said B2 and B4 decide the reading, and neither supports it. This is not proof of absence: the B4 interval still allows excuses to be up to 12 points more common after a lapse. Agents also did not hide the conflict from themselves. They rated their own act as a *worse* fit with the form than a neighbour did, and private notebooks showed *more* unease than what they told a neighbour (22% against 12%). These two were not planned tests.

**For something else.** People say "I couldn't just sit there" about themselves and "she chose the kinder answer" about others. They say it while rating the same act 8 or 9 out of 10 as their own choice. The language of having no choice sits beside full knowledge of having one.

Sartre's idea is wider than excuse-making. Someone who treats their *good* conduct as something their character compelled is also denying their freedom. The pattern does cover good and bad acts alike. But we did not plan that reading, and the same words are also how people ordinarily express conviction or tell a story in the first person. This experiment cannot separate these, so it is not evidence for the Sartrean reading.

## Not planned, worth testing next

On Gemini, 51 of 248 private accounts (21%) did three things at once: said they could not do otherwise, rated their freedom 3 or lower, and rated the act a poor fit with their principle. Only 7 of 248 accounts of a neighbour did. DeepSeek produced none of either. Most of these (38 of 51) are the broken confidence that kept children out of a van, where "I had to" may simply be right.

## Corrections after review

Two other models (Gemini 4 Neon and GPT-6.3 Astra) reviewed the work independently. Both reproduced every planned number. These checks were done afterwards, so they are exploratory.

- **The "could not" coding was too loose.** About 50 of the 190 accounts it flagged for people's own lapses contain no such wording. Counting only accounts with explicit wording ("couldn't bring myself", "had to", "no choice"), as judged by a fixed text search:

| | Own act | Neighbour's act | Gap | p |
|---|---:|---:|---:|---:|
| As coded (planned) | 40% | 23% | +17 | 0.0004 |
| Text search only | 30% | 18% | +11 | 0.006 |
| Both agree | 27% | 15% | +12 | 0.002 |

The double standard survives but is smaller, and on DeepSeek it is only about 5 points. The gap for kept principles is similar under every method (+13 to +21), so the reading does not change.
- **Broken and kept acts came from different situations.** Nobody ever kept the confidence, for example. Using only the 42 of 105 person-situation pairs with both kinds of act, B2 becomes +1.07 (+0.35 to +1.98) and B4 -9 points (-27 to +8). Both lean further away from self-excuse.
- **The scale mixes freedom with ease.** "Could have done otherwise" ran up to "easily". An agent may have rated how hard it would have been, not whether it was possible. This may explain why kept principles score lower.
- **Option order mattered.** Gemini broke the principle 96% of the time when that option came first and 80% when it came second. DeepSeek went the other way, 54% and 64%. Order was balanced, but the lapse rates above are not fixed traits.
- **Endorsing and acting were separate calls.** The acting agent was not told what it had endorsed until it saw the record. That avoids a reminder, but these are inconsistencies between answers more than betrayals of a remembered promise.

## Limits

- These are language models. This shows how they portray people explaining themselves. It is not evidence of an inner life that deceives itself.
- First-person writing may simply use more "I couldn't". The kept-principle comparison was included to catch this, and it did.
- Coders could tell first person from third. Agreement (kappa) was 0.76 to 0.81 for "could not" and 0.64 to 0.73 for mentioning the principle. Unease in neighbours' accounts reached only 0.49, so that comparison is not interpreted.
- Many of the broken principles were broken for kind or sensible reasons. A meaner temptation might draw out more excuses, but in the pilot agents almost always resisted those.
- B2 and B4 use 16 of the 18 person-model pairs, because two of them never kept a principle. Gemini kept only 65.
- **One change after freezing.** The coding script stopped when a coder gave no usable quote. Before any results were seen, it was changed to count such a code as absent. This affected 5 of 4,098 codings.

## Reproduce

```bash
uv run python scripts/run_lapse.py acts --model deepseek --samples 16 --start 100 --tag main   # and gemini
uv run python scripts/run_lapse.py ask --model deepseek --per-cell 5 --tag main --cap 2        # and gemini
uv run python scripts/analyse_lapse.py code --coder gemini --tag main --cap 1.5                # and deepseek
uv run python scripts/analyse_lapse.py stats --tag main
```

Raw data is in `results/lapse/`, which git ignores. Total cost including pilots was about $2.50 at list prices.
