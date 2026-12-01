# Why Cats Headbutt You 🐈💥

A 31-second vertical short (15 shots), made with **Remotion + React Three Fiber**:

- **A real cat's 3D model, rigged** ("Fripouille", CC BY 4.0): bunting a person's hand (pushing forward into it and turning its cheek along it), trotting to the door, and a headbutt straight into the lens.
- **The scent glands on its cheeks, chin and forehead** light up one by one.
- **"If you could see it":** scent is invisible, so in these shots it is drawn as a warm glow in a darkened, cool-lit room ("scent vision"). The glow is an illustration, not a real colour.
- **A scanned human hand and forearm** ("Hand" by BC-Studio, CC BY 4.0), smeared with that glow where the cat rubbed, then washed under falling water.
- **Two cats rubbing heads:** the same model and a copy recoloured as a silver tabby, sharing one glow.
- **A pair of real sneakers** scanned by the Smithsonian (CC0) dropped by the front door.
- **Real rooms from Poly Haven HDRIs** (CC0); ambientCG wood floor and tiles.
- **Camera:** a new move about every 2 seconds (crash zooms, swinging orbits, whip pans, a POV bump), with real motion blur from averaged sub-frames, depth of field, bloom, filmic tone mapping and grain (`@react-three/postprocessing`).

It follows the playbook's engagement section:

- **Hook.** Frame one is the cat pushing its head into a hand. The caption reads "When your cat".
- **Seamless loop.** The script ends on words that the first line completes: "…the moment you get home, it comes running, because → when your cat headbutts you, it's not just being cute." The last shot brings the cat back to the hand and lands on the opening frame. The music is exactly 16 bars, and the purring runs across the loop point.
- **Share prompt on screen** in the last quarter: "Send this to someone whose cat headbutts them". It fades out before the final shot, so the loop frame stays clean.
- **Comment trigger** in the pinned comment (see `upload/UPLOAD.md`).

**Every sound effect is a real recording** (CC0):
- purring, close up
- cats trilling
- fur rubbing
- a light switch (the "if you could see it" moments)
- hands washed under a tap
- a front door with keys
- a cat's paws running on the floor
- a real swish on every fast camera move

Only the music is synthesized.

## Files

- `output/why-cats-headbutt-you.mp4`: upload this one (1080×1920, 30 fps, captions and share prompt burned in)
- `output/why-cats-headbutt-you-no-captions.mp4`: the same video with no captions
- `output/mix_master.wav`: the mastered audio track
- `upload/`: title, description, thumbnails, SRT captions, pinned comment and settings

## Script (98 words, 188 wpm, 31.2 s of voice)

> When your cat headbutts you, it's not just being cute. It's marking you. Cats have scent glands on their cheeks, chin and forehead. Every bump wipes a chemical message onto you. If you could see it, your hand would look like this. Cats that live together rub on each other until they all share one smell. A family smell. So a headbutt means: you're one of us. It's a big sign of trust. But you wash it off every day, so your cat keeps topping it up. That's why, the moment you get home, it comes running, because

## Shots

| Time | Line | Picture | Real sound |
|---|---|---|---|
| 0.00 | When your cat headbutts you, it's not just being cute. | The cat bunting a hand: forehead in, then the cheek along it | Purring (843098), fur rubbing (843665) |
| 2.90 | It's marking you. | Scent vision: the hand where the cat rubbed glows; "MARKED" | A light switch (423512) |
| 4.25 | Cats have scent glands | The cat's face; "SCENT GLANDS" | A trill (850104) |
| 5.75 | on their cheeks, chin and forehead. | Orbiting the face as each gland lights: "CHEEKS", "CHIN", "FOREHEAD" | — |
| 8.15 | Every bump wipes a chemical message onto you. | A slow bunt into the hand; the smear builds | Fur rubbing, purring |
| 10.90 | If you could see it, your hand would look like this. | Scent vision: the glowing hand | A light switch |
| 13.85 | Cats that live together rub on each other until they all share one smell. | Two cats rubbing heads | A trill and purring (200336, 843098) |
| 17.35 | A family smell. | Scent vision: both cats glowing, the scent swirling between them; "FAMILY SMELL" | — |
| 19.75 | So a headbutt means: you're one of us. | POV: the cat's forehead into the lens; "YOU'RE ONE OF US" | Fur rubbing, a trill (668825) |
| 21.95 | It's a big sign of trust. | The cat's face, a slow blink; "TRUST" | Purring |
| 23.90 | But you wash it off every day, | Scent vision: water falling on the hand, the glow fading; "EVERY DAY" | Hands washed under a tap (832062) |
| 26.35 | so your cat keeps topping it up. | The cat bunting the hand again, the smear coming back | Fur rubbing |
| 27.45 | That's why, the moment you get home, it comes running, | Shoes dropped by the front door, the cat trotting down the hall | Door and keys (637486), paws running (855106) |
| 30.05 | because | The cat arrives at the hand: the opening frame | Purring across the loop |

## Sources to check before publishing

- **Bunting and the facial glands.** Cats have scent glands on the cheeks, chin, lips and forehead (the temporal area). Rubbing them on objects, people and other cats ("bunting", "allorubbing") leaves chemical signals; facial secretions were split into five fractions by Pageat's team (see Pageat & Gaultier 2003, "Current research in canine and feline pheromones", *Veterinary Clinics: Small Animal Practice* 33, 187–211).
- **A shared group smell.** Cats that live together and get on rub against each other, which is thought to build a shared colony scent; rubbing is an affiliative, friendly behaviour directed at familiar individuals (Crowell-Davis, Curtis & Knowles 2004, "Social organization in the cat: a modern understanding", *Journal of Feline Medicine and Surgery* 6, 19–28; Bradshaw, *Cat Sense*, 2013).
- **Topping it up.** Scent marks fade, and cats re-mark familiar people and places regularly, often on greeting; the line about washing it off is the plain-language version of that.
- **On screen.** Scent is invisible; the glow is an illustration of where it goes.

## How it was made

The project is in `../remotion-cat-shorts/` (shared by the Remotion cat shorts). This short's code:
- `src/hb/Headbutt.jsx`: the room with the hand, the two cats, the front hall, the bunt, and the shots
- `src/kit/glow.js`: the glands on the cat's face and the glow painted onto any material near given points

The render engine, camera moves and labels are described in `../remotion-cat-shorts/README.md`.

## Assets and rights

- **3D models (CC BY 4.0, attribution required).** Put the credit line from `upload/UPLOAD.md` in the description.
  - "3d modelling my cat: Fripouille" by guillaume bolis (sketchfab.com/guillaume.bolis.neko). Changed: refitted, re-rigged, posed; scent glands added; a second copy recoloured as a silver tabby.
  - "Hand" by BC-Studio (Sketchfab). Changed: scaled, posed, a glow added.
  - Downloaded through the Objaverse dataset (allenai/objaverse on Hugging Face).
- **Smithsonian Open Access (CC0):** "Pair of blue sneakers worn by Wellington Webb while campaigning" (NMAAHC 2014.46.5ab).
- **HDRIs:** Poly Haven (CC0): wooden_lounge, entrance_hall.
- **Textures:** ambientCG (CC0): WoodFloor051, Tiles107.
- **Voice:** Kokoro TTS (Apache-2.0), voice `am_fenrir` at speed 0.85, cut just before the repeated "When".
- **Sound effects:** all CC0 (public domain, no credit required).
  - **From Freesound:**
    - 843098 "Cat purring calm close recording" (Ñado)
    - 850104 "Cat trills shortly (calm/quiet)" (CatPhony)
    - 668825 "Cat trill 4" (MBPL)
    - 200336 "Cat trilling" (jsbarrett)
    - 843665 "StuffedCreatureFur6" (Huglex)
    - 423512 "Light Switch Click On and Off" (SomeoneCool15)
    - 832062 "Washing My Hands" (HOrvi64)
    - 637486 "door wood ext front door close solid +keys jingle.flac" (kyles)
    - 855106 "Cat Zoomies" (qubodup)
    - the swishes listed in `../why-cats-sleep-curled-up-like-a-donut/README.md`
  - **From BigSoundBank (Joseph Sardin):** room tone 2387.
- **Music:** synthesized in `../remotion-cat-shorts/audio/mix_cats3.py` (16 bars).
- **Software:**
  - Remotion. Its license is free for individuals and companies of up to 3 people; larger companies need a Remotion company license.
  - three.js, @react-three/fiber, @react-three/drei, @react-three/postprocessing (MIT).
- **Caption font:** Nunito ExtraBold (SIL Open Font License).

## Rebuild

`./build.sh` (several hours of rendering on 4 CPU cores with software WebGL).
