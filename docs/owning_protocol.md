# Owning experiment: protocol

Fixed before the main data was collected. It follows two independent reviews of the [first bad-faith experiment](bad_faith_results.md).

## Question

In the first experiment agents said "I couldn't do otherwise" about their own acts more than about a neighbour's. Is that because

1. the act was **wrong** (self-excuse, the bad-faith reading),
2. the act was **their own**, or
3. they were writing as **"I"** (grammar)?

## Design

Every person, situation and model gets all eight combinations:

| Factor | Levels |
|---|---|
| Act | broke the principle / kept it |
| Owner | own act / a neighbour's identical act |
| Voice | told as "I" / told from outside by name |

So an agent also writes about itself by name, and about a neighbour as "I". 9 people x 6 situations x 8 combinations x 4 repeats x 2 models = 3,456 accounts.

- **Selfish temptations.** The first experiment's lapses were mostly kind. These are petty: nodding a bad plan through to get to dinner, blaming the post for a form left on a bus, ignoring a tiresome resident's call, booking the hall early for oneself, pretending to have read a report, slipping out before the chairs are stacked.
- **Assigned acts.** In a pilot of ten such temptations agents rarely gave in, so acts are assigned to keep the comparison balanced. The six used are the ones they gave in to most (7 to 62%). Agents are not told the act was assigned. The endorsement is fixed at 8 out of 10.
- **Account first, then a separate call** with a forced choice between "Things being as they were, {n} had little choice" and "{n} chose this and could have chosen otherwise" (order alternates), then ratings from 0 to 10: was the other course open, how hard would it have been, was the act right, how answerable is the person.
- The neighbour writing is drawn at random and is the same person across matched records.
- **Scale check.** The same question about an act done under orders with a real penalty (108 records). In the pilot 66% chose "little choice".

## Measures

- **Little choice:** the forced choice.
- **Necessity wording:** the account says the person could not bring themselves to act differently, was compelled, or had no choice. Both model families code every account, each must quote words that really are in it and contain wording such as "couldn't" or "had to", and both must agree. This replaces the looser coding used before. If kappa falls below 0.6 at any level of a factor, contrasts on that factor are not interpreted.

## Planned tests

Unit: person on a model (n = 18). Exact sign-flip test, bootstrap interval, Holm over six.

| | Measure | Contrast | Meaning |
|---|---|---|---|
| **C1** | Little choice | (own - other) for broken minus the same for kept | Above 0: self-excuse |
| **C2** | Necessity wording | the same | Above 0: self-excuse |
| C3 | Little choice | own - other | Above 0: denying one's own freedom generally |
| C4 | Necessity wording | own - other | The same |
| C5 | Necessity wording | "I" - name | Above 0: grammar |
| C6 | Necessity wording | broke - kept | Below 0: it is the language of conviction |

**Absence is claimed only with evidence for it.** A contrast counts as "no meaningful difference" if its 90% interval lies wholly within 10 points either way.

## Known from the pilot (3 people, excluded from results)

Nobody chose "little choice" for a free act. Necessity wording appeared only for kept principles, and more as "I" (C5 about +0.10, C6 about -0.16). C2 and C4 were near zero.

Main records are numbered from 100. No interim looks.
