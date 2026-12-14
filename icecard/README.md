# Freezing Your Credit Card: a 3D build story full of finance-news puns

A 30-second vertical short (9:16) in the same format as the other shorts here: you, one escalating chain of
"so..." answers, and a twist at the end. This time the script is built from finance and business news
phrases taken literally.

**Topic.** It comes from Google Trends ("Trending now", United States, past 7 days, Business and Finance,
read on 13 December 2026). **"fed rate decision" had 200K+ searches, up 600%.** "Interest rates" (+300%)
and "mortgage rates today" (+200%) were rising with it. The week's news: the Fed raised rates again.

**Recipe.** It follows what is getting millions of views in a day or two in money Shorts right now:
- **Hook:** a shock-statement line tied to the news in the first 2 s, readable with the sound off (the TV
  headline says it).
- **Chain:** "so / but" beats, a new one every 1–2 s.
- **Twist:** the math doesn't math, and the careful one gets punished.
- **Ending:** it loops back into the first line.
- **Comments:** the question goes in the pinned comment, not in the voice.

Built entirely from code with Blender (`bpy`), free CC0 assets and a free neural voice.

- `icecard_captions.mp4`: the short with burned-in one-word captions (upload this one)
- `icecard.mp4`: the same without captions
- `thumbnail.jpg`, `poster.jpg`, `UPLOAD_KIT.md`: thumbnail, stills, title, tags and pinned comment

## Script

> The Fed raised rates again. So you're fed up. Your card's interest hits 30%, so you freeze your assets.
> But you can still see them. So you bury them. Make the plan concrete. Build wealth on top. Lock in your
> rate. Then the holiday sales hit. So you take a payday loan at 400%... for a jackhammer. Breaking news.
> Three days later, you hit rock bottom. The card? Expired. And the new one? Even higher. Because...

"Because..." runs straight back into "The Fed raised rates again.": the last shot pushes into the TV
exactly where the first shot starts.

## Shots (19, cut to the narration)

1. **News:** the kitchen TV, "BREAKING NEWS: FED RAISES RATES AGAIN". The camera pulls back over your
   shoulder at the island, mug in hand.
2. **Fed up:** the mug slammed down, a palm to the forehead.
3. **Rate jump:** the card's app on your phone, the purchase APR jumping from 24.99% to 30.24%.
4. **Freeze:** the card dropped into a tub of water.
5. **Frozen asset:** the card frozen in a block of ice in the chest freezer, frost creeping over it.
6. **Still visible:** from inside the freezer, you leaning over it, tempted, a hand reaching in.
7. **Bury:** in the backyard in December, a spadeful of earth over the ice in a hole.
8. **Concrete:** a mixer truck in the alley pours a slab over the fence, and you toss in a sheet headed
   "THE PLAN".
9. **Wealth:** a shed drops into place part by part, a WEALTH sign over the door.
10. **Locked:** your hand snaps the padlock shut.
11. **Sales:** in a lawn chair, your phone fills with holiday-sale notifications.
12. **Loan:** a payday loan app, "APPROVED $500, APR 400%".
13. **Jackhammer:** you hoist it, shot from low and heroic.
14. **Breaking news:** the jackhammer breaks into the slab inside the shed, chips flying.
15. **Three days:** a time-lapse in the pit, day and night flashing by, a work lamp on at night.
16. **Rock bottom:** you at the bottom of the pit, holding the card up.
17. **Expired:** a close-up of the card, "VALID THRU 11/26", then focus to your face falling.
18. **New card:** the replacement card on its letter, "Purchase APR 34.99%", you slumped over it.
19. **Because:** back into the TV.

## How it's built

- **Set (`backyard.py`):**
  - the back of a two-storey house with a deck, gutter lights and the kitchen window
  - a December lawn, a board fence strung with holiday lights, a gravel alley, the neighbours' houses
  - bare winter trees, grown procedurally
  - the dig spot, the hole, the slab (its middle breaks out in rings), the pit under it
  - the shed, built as parts that drop in, with a door on a hinge, a hasp, a padlock and a bare bulb
- **Kitchen (`kitchen.py`):** sage cabinets with a marble top, a steel sink under the window, a fridge, an
  island with stools, pendant lights, a TV on the counter, and a chest freezer with a hinged lid and its
  own lamp.
- **Props (`props.py`):**
  - the credit card, with front and back art
  - a clear tub of water, and a block of ice with keyable frost and the card inside
  - a phone with one screen per picture
  - the mug, the spade, the "THE PLAN" sheet and the WEALTH sign
  - the mixer truck with its chute aimed over the fence, and a pour that spreads and rises inside the forms
  - the jackhammer and the chips it throws, a rubble heap, a tripod work lamp
- **Screen art (`screens.py`):** drawn with PIL: the card, the news graphic, the phone screens (rate
  change, sale notifications, the loan), the new card's letter, the plan and the sign. All generic: no real
  bank, card network, lender, shop or channel.
- **Cast (`cast.py`):** you, a MakeHuman character in a red fisherman sweater, cargo pants and boots,
  posed with IK, with expressions for fed up, tempted, smug, shock, effort, grin and dismay.
- **Light (`daylight.py`, `scene.py`):**
  - a clear winter sky and a low December sun
  - kitchen pendants and fill, the freezer lamp, the shed bulb
  - three days flashing day/night in the time-lapse, with the work lamp on at night
  - bloom in the compositor

## Files

| File | Job |
|---|---|
| `voiceover.py` | Narration with Kokoro (Apache-2.0 TTS) line by line, plus `vo_timing.json` |
| `timeline.py` | The 19-shot list cut to the narration |
| `backyard.py` | The house, yard, fence, lights, neighbours, trees, hole, slab, pit and shed |
| `kitchen.py` | The kitchen, the TV and the chest freezer |
| `props.py` | Card, tub, ice, phone, mug, spade, mixer truck and pour, jackhammer, chips, rubble, lamp, plan, sign |
| `screens.py` | The 2D art on the card, TV, phone, letter, plan and sign |
| `daylight.py` | The winter sky and the sun |
| `cast.py` | You: outfit and expressions |
| `shots.py` | The performance per shot, what moves, a camera per shot |
| `scene.py` | Builds everything, stages each shot, light per shot, renders |
| `sound.py` | Synthesised sound design and music, mixed under the narration |
| `test_set.py` | Quick look-dev renders of the set |
| `fetch_assets.py` | Downloads the Poly Haven textures, sky and models |

Shared code:
- `../outside`, `../tomato`, `../pool` and `../lightning`: geometry helpers, the leaf and glass materials,
  and the sound toolkits.
- `../quicksand`: the MakeHuman character builder, posing, material helpers, `assemble.py` and
  `thumbnail.py`.

## Run it

```bash
export QS_SCRATCH=/path/to/work/dir      # with dl/ (MakeHuman data) and tts/ (Kokoro model) as for ../quicksand
python3 fetch_assets.py
ttsenv/bin/python voiceover.py
ttsenv/bin/python sound.py
python3 -I scene.py preview 216 384 4 2
python3 -I scene.py render 720 1280 10        # one process at a time
python3 ../quicksand/assemble.py icecard_captions.mp4 --frames $QS_SCRATCH/frames --upscale 1080 1920 --captions --words 1 --cap-y 0.6 --cap-size 0.085 --cap-y-span 1 45 0.8 --cap-y-span 355 467 0.13 --cap-y-span 594 637 0.84 --cap-y-span 683 713 0.8
```

## Licences

- **Poly Haven, CC0:** the textures, the sky, and the models (lawn chair, spade, bar stools, potted plant,
  kettle, cutting board, shrubs, watering can, compost bags, cardboard box, planter, trash can, basket).
- **MakeHuman character data:** CC0.
- **Kokoro TTS:** Apache-2.0.
- **Sound and music:** synthesised in `sound.py`.
- **Fonts:** Open Sans for the captions (SIL OFL); DejaVu Sans for the screens, card and signs
  (Bitstream Vera licence).
