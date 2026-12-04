# Acting guide

The reference short works because its faces act. A still with a neutral face reads as clip art; the same
still with a caricatured, readable expression reads as a character. This guide is what the reference does,
written as rules a storyboard can follow.

## What the reference does

| Moment | What the face does | How it is shot |
|---|---|---|
| Hook, middle beat and ending | The hero's **signature look**: a smug, half-lidded grin, one eyebrow up, chin raised | Extreme close-up, face fills the frame |
| Build-up, then release | Cheeks puffed and lips pressed (holding it in) → a **scream**: huge round eyes with tiny pupils, mouth stretched open showing teeth and tongue | Same framing, the face changes part way through the shot |
| Mockery | A side character **howls with laughter**: eyes squeezed shut, mouth wide, pointing straight at the camera | Medium close-up, the point comes at the lens |
| Comic deadpan | Grandma chewing a chicken leg, flat eyes, a gold tooth | Static close-up; the stillness is the joke |
| Innocence | A child's round eyes and a tiny "o" mouth | Close-up, slightly low |
| Fatigue | A messenger with closed, heavy eyes, slumped shoulders | Medium shot |
| Obsession | A miner glaring at a spoon, eyes narrowed, veins and sweat | Extreme close-up on the eyes and the prop |
| Panic or greed | Running with the tongue flapping out, limbs blurred | Wide, fast pan |

Patterns behind the table:

- **Close-ups dominate.** Faces fill most of the frame; wide shots are for places and crowds only.
- **Props come at the camera.** Glasses, coins and papers are thrust toward the lens.
- **Reaction shots.** After a claim, cut to someone reacting to it.
- **A signature look returns.** The same smug grin opens, recurs at the turn and closes the story. It is
  how a viewer recognises the hero in 1.5-second shots.
- **Everything is exaggerated.** Eyes, mouths and eyebrows go further than a real face can.

## How to write it in a storyboard

Every shot with a character gets an `expression`:

```json
{"image": "Close-up of the sailor holding a dripping block of ice up to the camera",
 "cast": ["sailor"],
 "expression": "cheeks puffed out, eyebrows knotted, glaring, about to explode",
 "then": {"expression": "screaming, huge round eyes with tiny pupils, mouth wide open showing teeth and tongue", "at": 0.35}}
```

- Name the **parts of the face**: eyes (half-lidded, squeezed shut, bulging, tiny pupils), eyebrows (one up,
  knotted), mouth (wide open showing teeth and tongue, tight smirk, tiny "o"), cheeks (puffed), and one
  body cue (chin up, pointing at the camera, slumped). "Happy" or "angry" on its own is too weak.
- Two characters in one shot get one each: `"expression": {"tudor": "...", "barkeeper": "..."}`.
- Use `then` for **anticipation and release**: the shot opens on the build-up and changes to the release
  at `at` (a fraction of the shot). The image model redraws the same frame with the new face, and the
  video model (with `--motion hf-wan`) animates between the two; with camera motion the picture snaps at
  `at`, which reads as a cartoon "take".
- Give the hero a signature look and reuse its wording at the start, the turn and the end.
- An older version of a character is its own character with `"base": "<the younger one>"`; its sheet is
  drawn from the younger one's, so the face carries across the years.

## Expression vocabulary

| Feeling | Words that work with the image model |
|---|---|
| Smug | smug half-lidded grin, one eyebrow raised, chin up |
| Scheming | eyes narrowed, sly grin spreading, fingertips pressed together |
| Shock | eyes bulging, jaw dropped to the chest, hair standing up |
| Scream | huge round eyes with tiny pupils, mouth stretched wide showing teeth and tongue |
| Mockery | howling laugh, eyes squeezed shut, tears flying, pointing at the camera |
| Holding it in | cheeks puffed out, lips pressed, face red |
| Bliss | eyes closed, rosy cheeks, dreamy smile |
| Misery | droopy eyes, mouth turned down, slumped |
| Fear | teeth chattering, sweat drops, eyes darting |
| Deadpan | flat half-closed eyes, no smile, chewing |
