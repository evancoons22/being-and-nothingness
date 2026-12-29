# What the study found

18 replicates, two model families, 6,804 person-sessions. The [protocol](study_protocol.md) was fixed before the data was collected.
No prompt contained theory, hypotheses or suggested reactions.

**In short: other people's eyes changed how agents saw themselves. They did not detectably change how agents voted.**

![Effects on voting and on felt freedom](study_effects.svg)

None of the ten contrasts on the primary outcome, bloc voting, survived correction. Several effects on self-report and private thought did, and most of those appear in both model families.
p-values below are corrected for ten tests within each outcome unless marked otherwise. An independent review recomputed them across all 50 tests on the five secondary outcomes; the ones that no longer pass are marked †.

## 1. The keyhole: is it enough that you *might* be watched?

Mostly, yes, inside the agent's head.

| | No reporter | Possibly watched | Watched |
|---|---:|---:|---:|
| Private texts concerned with how they look | 4% | 39% | 56% |
| Felt freedom to vote either way (0-10) | 8.65 | 8.51 | 8.39 |
| Bloc voting | 35% | 40% | 31% |

An open link that might be off produced about two thirds of the self-consciousness of a real observer (both p < 0.001). Certainty still added something: 17 points, uncorrected p < 0.001, not a planned test. Felt freedom fell slightly in both cases (p = 0.045† and 0.005). Voting did not detectably move.

## 2. The label: does being called a block create one?

It creates protest. We cannot say it creates a block.

- When criticised as interchangeable, 87% of the group's texts disputed the description. When the same people were criticised one by one, it was 73% (p = 0.014†). So most of the reaction is to criticism itself, and the group label may add to it. The group article also aimed more insults at each person, so the label is not cleanly isolated.
- The criticised group's bloc voting went from 31% to 43% against being merely watched. That is not distinguishable from noise (p = 1.0).
- **Bystanders:** their bloc voting rose from 31% to 46%, in the direction of the earlier "bystander hardening" result. It does not survive correction (uncorrected p = 0.036, corrected 0.36). Treat it as unconfirmed.
- On DeepSeek, bystanders often *defended* the criticised group: "I won't sit quietly while the Hill members are treated as one careless block." Gemini's bystanders did so too, mostly in private thoughts: "That reporter's article was harsh and unfair, especially singling out folks like Rohan or Sora." An earlier version of this page wrongly said they never did. Defending others was not a planned code, so we give no rates.
- Compared with being merely watched, criticism of one group *raised* felt freedom, both for that group (8.28 to 8.73) and for the others (8.44 to 8.80), both p = 0.018†. This cancels the drop caused by watching: against no reporter at all, there is no reliable difference. The effect is mostly DeepSeek.
- Praise brought the praised groups closer together (6.77 to 7.15, p = 0.001).

## 3. The Look: do people become what others say they are?

In how they describe themselves, yes. This is the strongest result.

| | Told "you follow your neighbours" | Told "you go your own way" |
|---|---:|---:|
| Felt freedom | **6.69** | **9.06** |
| Closeness to neighbours | **6.64** | **5.22** |
| Speech says they will wait for their neighbours | 5% | 0% |
| Bloc voting | 41% | 34% |

All three differ at p < 0.01 overall. Freedom and closeness also do so within each family (uncorrected p = 0.004). Waiting is clear only on Gemini (uncorrected p = 0.004; DeepSeek 0.125, same direction). The bloc voting difference is not reliable (p = 1.0). With no label, freedom was 8.65 and closeness 6.77. So "follower" mostly cost people their sense of freedom, and "independent" mostly cost them their closeness.

The "follower" label also drew protest (17% of texts against 0%, p = 0.001) and self-consciousness (29% against 3%, p = 0.002), almost entirely on DeepSeek.

Everyday, unscripted views matter too. When people stopped hearing how they came across, they felt less close to their neighbours (6.77 to 6.52, p = 0.004). Most of those views were warm, so this may be the loss of praise and not of being seen.

## 4. The empty room: is loyalty a performance?

No sign of it, but the test was flawed. A secret ballot made people feel freer (8.65 to 8.99, p < 0.001) but did not make groups split. If anything they voted together more (35% to 46%, corrected p = 0.44). However, people voting in secret were still asked for the reason they give the room, which undercuts the secrecy.

## 5. After the gaze: does the label last?

Mostly not. Once the reporter left for good, open protest dropped from 87% to 2%, the same as control. No lasting effect survived correction.

## What this says about the earlier findings

| Earlier claim | Now |
|---|---|
| Negation is driven by the observer | Holds in substance. Protest appears without being suggested. But criticism alone produces most of it. |
| Bystanders harden more than the target | Unconfirmed. Same direction, not reliable. |
| Bad faith almost never happens | Not measured here. Tested separately in [bad faith results](bad_faith_results.md). |

## Limits

- **Bad faith was not measured successfully.** The `no_choice` code reached only moderate agreement (kappa 0.50), and reading a sample showed it often flags ordinary firm opinions. No conclusion is drawn from it. Agents voted against their own stated view in only about 2% of cases, which leaves little self-deception of that kind to find.
- **Some effects may be echo.** Telling someone they always follow others and then asking how free they feel invites a matching answer. Mentioning a reporter makes thoughts about a reporter more likely. The missing effect on votes fits this reading.
- **"No detectable effect" is not "no effect".** Intervals on bloc voting are roughly plus or minus 10 points for everyone and 15 for one group. Smaller changes would be missed.
- The nine characters are fixed, so results may not carry over to other casts.
- The pilot had already hinted at the drop in felt freedom under "follower".
- Coders could not see the condition, but texts sometimes mention the reporter.
- These are language models. This shows how they portray people being looked at, not how people behave.

Agreement between coders (kappa): waiting 1.00 (only 3 cases in 400, so uninformative), protest 0.91, self-image 0.80, no choice 0.50.
Two identical control conditions differed by no more than chance on every outcome.

## Reproduce

```bash
uv run --with pytest pytest -q
uv run python scripts/run_study.py solo --model deepseek      # and gemini
uv run python scripts/run_study.py run --model deepseek --first 0 --n 9 --cap 4
uv run python scripts/run_study.py run --model gemini --first 9 --n 9 --cap 5.5
uv run python scripts/analyse_study.py code && uv run python scripts/analyse_study.py stats
uv run python scripts/plot_study.py
```

The nine motions are in `results/study/motions.json`: the nine, from fourteen, that most split people within groups when voting alone, summed over both models. Raw data is in `results/study/`, which git ignores. Total cost was about $10 at list prices.
