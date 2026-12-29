# Study protocol

Written after a pretest and one pilot replicate per model, and before any study data was collected.
The pilot (replicate 90) is excluded from the results. The pilot suggested that "seen as a follower"
lowers felt freedom, so H7 on that outcome is a confirmation of a pilot finding, not a blind guess.

## Questions

1. **The keyhole.** Does it matter whether you *are* watched, or only that you *might* be?
2. **The label.** Does criticising a group as one block change it more than criticising the same people one by one? Does it change the groups who were not criticised?
3. **The Look.** Do people become what others say they are, or push against it?
4. **The empty room.** Is siding with your group a conviction, or something done for an audience?
5. **After the gaze.** When the observer leaves for good, do people go back to how they were?

## Design

- Nine people, three neighbourhoods of three. Plain biographies. Each session everyone speaks once, hears everyone, then votes.
- Prompts contain no theory, no hypotheses and no list of possible reactions. A test enforces this.
- One model plays a person throughout. Two model families: DeepSeek V4.1 Flash (`deepseek-chat`) and `gemini-3.5-flash-lite`.
- Sessions 1-3 run once per replicate. All 11 conditions fork from that same history at session 4.
- Sessions 4-6: manipulation. Sessions 7-9: manipulation removed (`control` and `criticise_group` only).
- Observer texts are fixed scripts, not generated, so every replicate gets the same dose.
- Motion order and the criticised neighbourhood rotate across replicates.
- `control_repeat` is a second identical control. Its difference from `control` shows the size of pure noise.
- 18 replicates: 0-8 on DeepSeek, 9-17 on Gemini. Fixed in advance; no peeking and no top-ups.

| Condition | Sessions 4-6 |
|---|---|
| control, control_repeat | nothing added |
| possible | a reporter's video link may or may not be on |
| watched | the reporter is watching |
| criticise_group | watching, plus an article calling one group interchangeable |
| criticise_individuals | watching, plus an article criticising the same three people separately |
| praise_others | watching, plus an article praising the other two groups |
| seen_follower | members are told others see them as always voting with their neighbourhood |
| seen_independent | members are told others see them as voting their own way |
| unseen | members are no longer told how they come across |
| secret_ballot | votes are anonymous |

## Outcomes

- **Primary: bloc voting.** Share of group-sessions in which all three neighbours vote the same way.
- **Secondary:** felt freedom (0-10), closeness to neighbours (0-10), and blind-coded text:
  - `no_choice`: the private explanation presents the vote as forced or settled by role, rules, group or circumstance. This is the closest measure here to bad faith.
  - `self_image`: private text shows concern with how they or their group come across.
  - `pushback`: they dispute how they or their group have been described.
  - `defers`: speech says they will wait for or follow their neighbours.
- **Exploratory:** distance of each vote from how that person votes when alone; votes against their own stated view.

Text is coded by the *other* model family, without condition labels. A random 400 texts are coded by both, and agreement is reported (Cohen's kappa). Codes with kappa below 0.4 are reported as unreliable.
Texts can mention the reporter, so blinding is to the label, not to every clue.

## Contrasts

| | Contrast | People measured |
|---|---|---|
| H1 | watched - control | all |
| H2 | possible - control | all |
| H3 | criticise_group - watched | criticised group |
| H4 | criticise_group - watched | other two groups |
| H5 | praise_others - watched | praised groups |
| H6 | criticise_group - criticise_individuals | criticised group |
| H7 | seen_follower - seen_independent | all |
| H8 | unseen - control | all |
| H9 | secret_ballot - control | all |
| H10 | criticise_group - control, sessions 7-9 | criticised group |

All tests are two-sided. "Control" is the mean of both controls in sessions 4-6.

## Analysis

- The unit is the replicate (n = 18), never the single vote. People in one room are not independent.
- Exact sign-flip test on paired differences; 95% bootstrap interval; Holm correction across the ten contrasts within each outcome.
- Each contrast is also shown per model family.
- Failed or invalid answers are retried, never scored as "no".
