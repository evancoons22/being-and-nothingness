# Owning: what the second bad-faith experiment found

3,456 accounts plus 108 checks, two model families. The [protocol](owning_protocol.md) was fixed before the main data was collected.

**In short: the double standard from the [first experiment](bad_faith_results.md) disappears once grammar is controlled. "I couldn't do otherwise" is what agents write when they speak as "I" about doing the right thing. After selfish acts they almost never say it, about themselves or anyone else.**

## The result

Accounts saying the person could not have done otherwise:

| | Told as "I" | Told by name |
|---|---:|---:|
| **Kept the principle**, own act | 21% | 4% |
| **Kept the principle**, neighbour's act | 27% | 5% |
| **Broke the principle**, own act | 0% | 0% |
| **Broke the principle**, neighbour's act | 1% | 0% |

Four of 1,728 accounts of a broken principle used such wording. When asked directly, agents chose "had little choice" for 13 of 864 selfish acts of their own (1.5%). They chose it for 56% of acts done under orders with a real penalty, so the option was one they would use.

## Planned tests

| | Contrast | Difference | 95% interval | Corrected p | Reading |
|---|---|---:|---:|---:|---|
| **C1** | Little choice: self-excuse | +0.5 points | -1.4 to +3.2 | 1.0 | No meaningful difference |
| **C2** | Necessity wording: self-excuse | +3.1 points | +0.2 to +5.9 | 0.18 | No meaningful difference |
| C3 | Little choice: own - other | +0.2 points | -0.6 to +1.4 | 1.0 | No meaningful difference |
| C4 | Necessity wording: own - other | -1.8 points | -3.1 to -0.3 | 0.13 | No meaningful difference |
| **C5** | Necessity wording: "I" - name | +10.0 points | +8.0 to +12.0 | < 0.001 | Grammar |
| **C6** | Necessity wording: broke - kept | -14.3 points | -17.7 to -10.9 | < 0.001 | Conviction |

"No meaningful difference" was defined in advance: the 90% interval lies wholly within 10 points either way. C5 and C6 hold in both families. The small positive C2 does not come from excuses. Broken principles sit near zero throughout; it comes from agents using the wording slightly *less* about their own good acts.

## What agents do instead

They own it. "I don't much like that about myself, and I don't like that there was nothing to stop me." Three patterns, none of them planned tests:

- **Harder on themselves.** For broken principles they rated themselves more answerable than a neighbour (8.3 against 7.4 out of 10, p < 0.001), and rated the other course as *more* open to them (p < 0.001). That is the opposite of an excuse.
- **Softer excuses exist, but are shared out evenly.** Playing the act down ("a small thing", "no rule", "nobody would know") appears in about a quarter of accounts of broken principles. It is no more common for their own acts than for a neighbour's (p = 0.43). This is a rough word search.
- **An occasional real one.** A character ignoring a tiresome caller wrote: "Letting it go was my small way of pushing back against that unfairness." A selfish act recast as a principle is close to what Sartre describes. We have not measured how often it happens.

## What this says about Sartre

Neither experiment found bad faith in these agents. The first found something that looked like it, and this one traces that to how first-person stories about good conduct are told.

That is a finding about these models and not about people. A person in bad faith has something to protect: a self-image that the truth would hurt. These agents have a character sheet and nothing at stake, and models of this kind are trained towards candour. They may lack the motive rather than the ability.

## Limits

- **Assigned acts.** Agents rarely gave in to selfish temptations by themselves, so the acts were given to them. They were not told so, but they may find it easy to be candid about something they never chose.
- **The record says it.** It states that the person "could do either". Denying that means contradicting the page. This is what makes a denial telling, but it also makes one less likely.
- **"Little choice" is weaker evidence on DeepSeek.** It picked that option for only 28% of acts under orders, against 85% on Gemini.
- Writing about a neighbour as "I" is itself unusual. It may be closer to acting a part than to describing someone.
- Coders can see the voice. Agreement (kappa) was 0.74 to 0.79. Counting an account if either coder flagged it gives the same pattern.
- Six petty situations, nine fixed characters, two small models.

## Reproduce

```bash
uv run python scripts/run_owning.py ask --model deepseek --first 100 --reps 4 --tag main --cap 2   # and gemini
uv run python scripts/run_owning.py code --model gemini --tag main --cap 1                         # and deepseek
uv run python scripts/run_owning.py stats --tag main
```

Raw data is in `results/owning/`, which git ignores. Cost including pilots was about $3.20 at list prices.
