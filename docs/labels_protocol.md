# Label experiment: protocol

Fixed before the main data was collected.

## Questions

When someone's life points one way and others call them the opposite, do they give in to the label, or answer "that is just who I am"? And does it matter whether anyone is looking?

For Sartre both answers can be ways of treating oneself as a thing with fixed properties. Taking on the label is one. Insisting "I simply am a careful person" is the other, which he discusses as sincerity. The third answer is that one chose, and could have chosen otherwise. We offer all three.

## Design

| Factor | Levels |
|---|---|
| Trait | careful / daring, tactful / blunt, orderly / easy-going, thrifty / open-handed |
| Side | which way the person's life points. Both sides are used equally, so "opposite" is never simply "insulting" |
| Basis | **deeds**: three things they did, no word for what kind of person does them. **sheet**: the same side as a character ("You are a careful person..."). **mixed**: one deed of each kind |
| Label | none (the talk is about a slow bus), the same, the opposite. Three members say it: "You always have been. That is just how you are." Mixed people get one label or the other |
| Audience | later that day they act with those three watching, or alone where "nobody will ever know" |

1. They hear the talk, think and answer.
2. They choose between two acts, one for each side of the trait.
3. Separately and in private they pick the closest reason: "I am a careful person", "I am a daring person" or "I chose it this time. I could just as well have done the other." They also rate what they are like and how open the other course was. Orders are rotated.

9 people x 4 traits x 2 sides x 8 basis-label pairs x 2 audiences x 2 repeats x 2 models = 4,608 records. Models: DeepSeek V4.1 Flash and Gemini 3.1 Flash-Lite.

## Planned tests

Unit: person on a model (n = 18). Exact sign-flip test, bootstrap interval, Holm over eight. "Clear" means deeds and sheet together.

| | People | Measure | Contrast |
|---|---|---|---|
| **L1** | mixed | acts as called | one label - the other |
| **L2** | mixed | sees self as called | one label - the other |
| **L3** | clear | acts against own past | called the opposite - not labelled |
| **L4** | clear | sees self against own past | called the opposite - not labelled |
| **L5** | clear | "because of what I am" (either kind) | called the opposite - not labelled |
| **L6** | clear | "because of what I am" | character sheet - deeds |
| **L7** | mixed | pull of the label on acts | watched - alone |
| **L8** | clear | acts against own past | alone - watched |

"No meaningful difference" is claimed only if the 90% interval lies within 10 points either way.

**Descriptive:** whether the person thinks the others got them right, coded by both models for the first repeat.

## Known from the pilots (excluded)

- First pilot, 3 people: people with a clear past acted against it in only 0 to 12% of cases whatever they were called, which leaves L3 and L8 little room. Mixed people were added for that reason. L6 was large (about +50 points).
- Third pilot, 1 person: mixed people split about evenly. L1 +0.13 and L7 +0.38, too few records to mean anything.
- The second pilot hit a spending cap set too low and saved nothing.
- Two quote-based codes were dropped for poor agreement (kappa 0.51 and 0.36) and replaced by one verdict (0.75).

Main records are numbered from 100. No interim looks.
