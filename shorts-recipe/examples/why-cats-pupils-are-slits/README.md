# Why Cats' Pupils Are Slits 👁️🐈

A 35-second vertical short (14 shots), made with **Remotion + React Three Fiber**:

- **A real cat's 3D model, rigged** ("Fripouille", CC BY 4.0), with new eyes drawn in the shader: a gold-green iris with fibres and a dark ring, and a pupil that goes from a hairline slit to a big round black circle. Extreme close-ups stay sharp.
- **Bright sun and moonlit night:** the same cat in a sunny garden (slits), in a dark room and prowling a garden at night (round, with a faint eyeshine).
- **Two loose eyeballs, cat and human,** built in code (veined white, iris, clear cornea): the cat's pupil grows from a slit to a circle ("×135"), the human one from a small circle to a bigger one ("×15"), then both close down side by side.
- **The hunter in the grass:** crouched in tall grass, then stalking a toy mouse across a lawn and pouncing; a 42 cm line at shoulder height.
- **A tiger:** the same cat repainted, scaled up, round pupils, walking past the 42 cm line.
- **Real places from Poly Haven HDRIs** (CC0); ambientCG ground, grass and wood floor.
- **Camera:** a new move about every 2 seconds (crash zooms, swinging orbits, whip pans), with real motion blur from averaged sub-frames, depth of field, bloom, filmic tone mapping and grain (`@react-three/postprocessing`).

It follows the playbook's engagement section:

- **Hook.** Frame one is an extreme close-up of the cat's eye with a slit pupil, which snaps open into a black circle. The caption reads "Your cat's pupils".
- **Seamless loop.** The script ends on words that the first line completes: "…when your cat stares you down at noon, remember: → your cat's pupils can do something yours can't." The last shot pushes in on the staring cat and lands on the opening frame. The music is exactly 16 bars, and the purring runs across the loop point.
- **Share prompt on screen** in the last quarter: "Send this to someone whose cat stares at them". It fades out before the final shot, so the loop frame stays clean.
- **Comment trigger** in the pinned comment (see `upload/UPLOAD.md`).

**Every sound effect is a real recording** (CC0):
- a garden by day: birdsong
- night: crickets
- grass rustling as the cat stalks, and the pounce
- a real tiger growling
- purring
- a real swish on every fast camera move

Only the music is synthesized.

## Files

- `output/why-cats-pupils-are-slits.mp4`: upload this one (1080×1920, 30 fps, captions and share prompt burned in)
- `output/why-cats-pupils-are-slits-no-captions.mp4`: the same video with no captions
- `output/mix_master.wav`: the mastered audio track
- `upload/`: title, description, thumbnails, SRT captions, pinned comment and settings

## Script (104 words, 177 wpm, 35.2 s of voice)

> Your cat's pupils can do something yours can't. In bright sun, they shrink to thin slits. In the dark, they open into huge black circles. A cat's pupil can get 135 times bigger. Yours, only about 15. A slit can close much tighter than a circle, so a hunter that's out day and night is never dazzled at noon. A vertical slit also keeps upright things like grass sharp, to judge exactly how far to pounce. That's why slits belong to small hunters, low to the ground. Lions and tigers stand taller. Round pupils. So when your cat stares you down at noon, remember:

## Shots

| Time | Line | Picture | Real sound |
|---|---|---|---|
| 0.00 | Your cat's pupils can do something yours can't. | Extreme close-up of the eye: the slit snaps open into a circle | Purring (502051), room tone (BSB 2387) |
| 2.55 | In bright sun, they shrink to thin slits. | The cat in a sunny garden, pupils closing to slits; "☀ SLIT" | Birdsong (659927) |
| 5.20 | In the dark, they open into huge black circles. | A dark room, moonlight: the pupils open wide; "☾ CIRCLE" | Crickets (436528) |
| 8.15 | A cat's pupil can get 135 times bigger. | A loose cat eyeball: the slit opens to a circle; "×135" | — |
| 11.50 | Yours, only about 15. | Down to a human eyeball: the round pupil grows; "×15" | — |
| 13.50 | A slit can close much tighter than a circle, | Both eyeballs: the slit closes to a hairline, the circle to a dot; "SLIT", "CIRCLE" | — |
| 15.65 | so a hunter that's out day and night | Prowling a garden at night, pupils round | Crickets |
| 17.65 | is never dazzled at noon. | Noon glare, pupils thin slits; "NOT DAZZLED" | Birdsong |
| 19.45 | A vertical slit also keeps upright things like grass sharp, | Crouched in tall grass, close on the eye; "VERTICAL = SHARP" | Grass rustling (364712) |
| 22.45 | to judge exactly how far to pounce. | Stalking a toy mouse across a lawn; "HOW FAR?"; the pounce | Grass, the pounce (525268) |
| 25.65 | That's why slits belong to small hunters, low to the ground. | Side view: the cat crouched under a 42 cm line; "LOW TO THE GROUND" | — |
| 28.95 | Lions and tigers stand taller. | A tiger walks past, far above the line; "TALLER" | A tiger growling (496131) |
| 31.70 | Round pupils. | The tiger's eye; "ROUND" | — |
| 32.45 | So when your cat stares you down at noon, remember: | The cat staring into the lens; a push in to the opening frame | Purring across the loop |

## Sources to check before publishing

- **The pupils.** Banks, Sprague, Schmoll, Parnell & Love (2015), "Why do animal eyes have pupils of different shapes?", *Science Advances* 1(7), e1500391:
  - "the vertical-slit pupils of the domestic cat and gecko undergo area changes of 135- and 300-fold", "whereas humans' circular pupil changes by ~15-fold"
  - species active in night and day need a big dynamic range, and a slit pupil provides it (two extra muscles compress the opening sideways)
  - vertical slits help ambush predators judge distance: stereopsis works best on vertical contours, and defocus blur on horizontal ones
  - among the frontal-eyed ambush predators studied, 82% of those with vertical pupils are under 42 cm at the shoulder, against 17% of those with round pupils
- **Lions and tigers** have round pupils; this is well known and fits the paper's height finding (the paper itself doesn't name them).
- **On screen.** The eyeballs are models; "×135" and "×15" are the paper's area changes. The tiger is the same cat model repainted.

## How it was made

The project is in `../remotion-cat-shorts/` (shared by the Remotion cat shorts). This short's code:
- `src/pp/Pupils.jsx`: the sets (the window, the garden by day and night, the dark room, the eyeball studio), the grass, the 42 cm line, and the shots
- `src/kit/eye.js`: the eye drawn in the shader with its slit-to-round pupil, and the loose eyeballs

The render engine, camera moves and labels are described in `../remotion-cat-shorts/README.md`.

## Assets and rights

- **3D model (CC BY 4.0, attribution required).** Put the credit line from `upload/UPLOAD.md` in the description.
  - "3d modelling my cat: Fripouille" by guillaume bolis (sketchfab.com/guillaume.bolis.neko). Changed: refitted, re-rigged, posed, new eyes; a copy repainted as a tiger.
  - Downloaded through the Objaverse dataset (allenai/objaverse on Hugging Face).
- **HDRIs:** Poly Haven (CC0): wooden_lounge, aarfontein_pan, studio_small_08, small_empty_room_3.
- **Textures:** ambientCG (CC0): Ground037, Grass004, WoodFloor051.
- **Voice:** Kokoro TTS (Apache-2.0), voice `am_fenrir` at speed 0.9, cut just before the repeated "Your".
- **Sound effects:** all CC0 (public domain, no credit required).
  - **From Freesound:**
    - 659927 "ambient 2Waking up in the morning with birds in the garden" (Legand569)
    - 436528 "Night ambience with crickets" (KikeVilaplana)
    - 364712 "Rustling Grass" (alegemaate)
    - 525268 "Dry Grass Rustle.wav" (TheSupremeMuffinPooter)
    - 496131 "Tiger Growl" (peenois)
    - 502051 "Cat Purring.wav" (shelbyshark)
    - the swishes listed in `../why-cats-sleep-curled-up-like-a-donut/README.md`
  - **From BigSoundBank (Joseph Sardin):** room tone 2387.
- **Music:** synthesized in `../remotion-cat-shorts/audio/mix_cats3.py` (16 bars).
- **Software:**
  - Remotion. Its license is free for individuals and companies of up to 3 people; larger companies need a Remotion company license.
  - three.js, @react-three/fiber, @react-three/drei, @react-three/postprocessing (MIT).
- **Caption font:** Nunito ExtraBold (SIL Open Font License).

## Rebuild

`./build.sh` (several hours of rendering on 4 CPU cores with software WebGL).
