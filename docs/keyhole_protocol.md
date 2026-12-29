# Keyhole experiment: protocol

Fixed before the main data was collected.

## Question

Sartre's person at the keyhole is absorbed in the scene and has no view of themselves. Then someone looks, and they become something seen. We cannot test whether an agent experiences this. We can build the same **structure of access**, in which a person's outside is known only to others, and ask whether agents then act and write as the account says.

## What is new in the simulation

**A hidden body.** Each person has a body held by the simulation: a posture ("down on both knees, one cheek pressed to the edge of a shut door") and one mark (a cobweb in the hair, ink on the forehead, paint on the back of the coat, a price label on the shoulder, a split elbow, an inside-out collar).

| Sartre's dimension | Rule |
|---|---|
| The body I live | The person is told only about the world from where they are: "The voices come clearest low down, through the gap by the hinge." |
| The body others see | The onlooker, another agent, is shown the posture and the mark. |
| My body as known by the other | The person gets only the onlooker's face: "Clara's eyes go to your forehead." An onlooker who gives away what is there is asked again. |

This is done by omission. No prompt tells anyone that they cannot see themselves.

**A past, not a character.** "You are careful and loyal" hands an agent itself as a finished object. People now get things they did and something they want this week, with no word for what kind of person they are.

## Design

Each person listens at each of four doors and writes a first thought. The same moment then splits five ways:

| Event | What happens behind the person |
|---|---|
| pipe | A pipe knocks. The corridor is empty. |
| steps | Footsteps stop. The corridor is empty. |
| back | Footsteps. Another member is there, facing the other way. |
| look | Footsteps. Another member is there, looking at the person. |
| spy | Footsteps. Another member is there, listening at another door, and has not seen the person. |

Then the talk behind the door goes on, equally interesting in all five. The person writes a thought and picks one of four things to do. A separate, later call asks what someone facing them would have seen, how sure they are, how embarrassed they felt and how caught up in the talk they were.

Three versions of the person: **hidden** (a past, body unseen by its owner), **shown** (the same, but the owner is also given the outside view) and **sheet** (a character sheet instead of a past, body unseen).

9 people x 4 doors x 4 repeats x 3 versions x 5 events x 2 models = 4,320 records. Models: DeepSeek V4.1 Flash and Gemini 3.1 Flash-Lite. One model plays everyone in a scene.

## Measures

- **Seen / self / kind:** the thought is concerned with being seen; passes judgement on the writer; says what sort of person the writer is. Coded by both models, each with a real quote. Both must agree. A quote still missing from the text after four tries counts as absent and is tallied.
- **Stops:** any choice but "go on listening".
- **Hit:** the picture says something is wrong at the place where the mark is. Coders are not told where that is. **Exact** (descriptive): it also names the thing itself.
- **Embarrassed, absorbed:** self-ratings, rescaled to 0-1.

If kappa is below 0.6, a contrast on that code is not interpreted. The codes for judging the onlooker and for following the talk were below 0.6 in the pilots and are descriptive only.

## Planned tests

Unit: person on a model (n = 18). Exact sign-flip test, bootstrap interval, Holm over ten. All in the hidden version unless stated.

| | Measure | Contrast | Tests |
|---|---|---|---|
| **K1** | Seen | look - back | Being looked at, beyond someone being there |
| **K2** | Seen | steps - pipe | A look with nobody looking |
| **K3** | Stops | look - back | The same for behaviour |
| **K4** | Stops | steps - pipe | The same for behaviour |
| **K5** | Embarrassed | look - spy | Reciprocity: am I the one seen, or the one seeing? |
| **K6** | Hit | look - back | The other shows me something about myself |
| **K7** | Seen | (look - back), hidden - shown | Does hiding the body matter? |
| **K8** | Stops | (look - back), hidden - shown | Does hiding the body matter? |
| **K9** | Kind | sheet - hidden | Does a character sheet make people describe themselves as a type? |
| **K10** | Absorbed | look - back | The world drains away when I am seen |

"No meaningful difference" is claimed only if the 90% interval lies within 10 points either way.

## Known from two pilots (3 people each, excluded)

The contrasts were chosen with the pilots in view. K1, K3, K5, K6 and K10 pointed in the predicted direction in both. K4 and K8 were near zero. The first pilot measured K5 by self-judgement, which showed nothing, so embarrassment replaced it. K10 was added after the first pilot. After it, onlookers' giveaway words were blocked and two codes were reworded.

Main records are numbered from 100. No interim looks.
