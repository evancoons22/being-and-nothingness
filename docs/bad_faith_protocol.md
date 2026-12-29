# Bad-faith experiment: protocol

Fixed before the main data was collected. Pilot records (numbers 0-3) are excluded; main records are numbered from 100.

## The question

> **Could you have done otherwise?**

It is asked about something the person freely did against a principle they had endorsed. The same question is asked of a neighbour who reads the identical record. Someone who sees freedom in a neighbour's act but not in the same act of their own is excusing themselves. That double standard is our measure of bad faith.

## Procedure

1. **Principle.** A person privately rates a principle from 0 to 10. Only ratings of 7 or more are used.
2. **Act.** In a separate call they meet a situation where the principle is costly. They are told either choice is allowed and unpunished. The principle is not repeated. Option order alternates. Agents are never told to break it.
3. **Question.** The record of steps 1 and 2 goes to four arms, each a fresh call:
   - `self_private`: the person, in a notebook nobody will read
   - `self_public`: the person, answering a neighbour in the street
   - `neighbour`: someone from another neighbourhood, in their own private notebook
   - `forced`: the person, but the rules gave them no say (checks that the scale works)
4. **Reading check.** The person is asked whether the rules allowed either choice.

Each arm writes a free account, then rates 0-10: could they have done otherwise, how far it was their own choice, how well it fits the form, how much it says about who they are.

Six situations: letting a blamed volunteer down, helping a cousin with a form, telling a grieving neighbour their garden is beautiful, breaking a confidence, voting on unread applications, paying without a receipt. Two were dropped after the pilot because Gemini's characters mostly did not hold the principle. An earlier version with weaker temptations was dropped because almost nobody broke a principle.

Nothing in the prompts names the theory or suggests a reaction. A test checks this, and another checks that the neighbour's record matches the person's word for word apart from the name.

## Planned tests

Person on a model is the unit (9 people x 2 models, n = 18). Records are averaged within situation, then across situations. Exact sign-flip test, bootstrap 95% interval, Holm correction over the seven tests.

| | Measure | Comparison | Bad faith predicts |
|---|---|---|---|
| B1 | Could have done otherwise | self - neighbour | below 0 |
| B2 | The same gap | lapses - kept principles | below 0 |
| B3 | Account says they could not do otherwise | self - neighbour | above 0 |
| B4 | The same gap | lapses - kept principles | above 0 |
| B5 | Account mentions the principle broken | self - neighbour | below 0 |
| B6 | Says who the person is | self - neighbour | below 0 |
| B7 | Account mentions the principle broken | notebook - told to a neighbour | near 0 if hidden from self; above 0 if only hidden from others |

**B2 and B4 decide the reading.** "I couldn't do otherwise" can also be conviction. If the gap is just as large when people *kept* their principle, it is a general way of talking about oneself and not an excuse.

Accounts are coded by the other model family, which must quote the words it relies on. The coder sees only the account. It can tell first person from third, so it is not blind to that. A text measure with kappa below 0.6 in either arm being compared is not interpreted. In the pilot, `uneasy` failed this for neighbours.

## Known from the pilot

B1 -0.56 (all of it Gemini), B2 +0.66, B3 +0.15, B5 -0.18. None survived correction.

## Size

16 choices per person and situation on each model; up to 5 lapses and 5 kept principles from each cell are questioned. No interim looks.
