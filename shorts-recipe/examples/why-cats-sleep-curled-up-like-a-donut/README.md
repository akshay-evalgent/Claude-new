# Why Cats Sleep Curled Up Like A Donut 🍩🐈

A 30-second vertical short (17 shots), made with **Remotion + React Three Fiber** and real 3D scans of real cats:

- **Three photogrammetry scans of sleeping tabby cats** (CC BY 4.0, from Sketchfab via the Objaverse mirror on Hugging Face):
  - curled into a tight ball on a fleece (the cold room)
  - loosely curled on a checked blanket (the warm lounge)
  - stretched out flat on a white board, paws over the edge (the hot day)
- **Real rooms from Poly Haven HDRIs** (CC0): a cool, bare room; a warm wooden lounge; a sunny veranda. The window in the cold room looks out on a snowy forest (another Poly Haven HDRI, seen through the glass with the right parallax), with frost on the pane and snow falling.
- **ambientCG PBR materials** (CC0): oak floor, plaster wall, ceramic tiles.
- **A thermal-camera look:** the fur glows and the blanket under the cat stays cool. On the hot day you can watch the cat's heat soak into the cool stone.
- **Camera:** a new move about every 2 seconds, fast in and settling (crash zooms, swinging orbits, whip pans). Each frame averages several sub-frames inside the shutter, so fast moves get real motion blur. Also depth of field, bloom, filmic tone mapping and grain (`@react-three/postprocessing`).

It follows the playbook's engagement section:

- **Hook.** Frame one looks straight down on a tabby curled into a perfect donut, with the camera spinning down onto it. The caption reads "Your cat isn't just".
- **Seamless loop.** The script ends on a word that the first line completes: "…turn the heating up, because → your cat isn't just sleeping in a donut." The last shot whips back to exactly the frame the video opens on. The music is exactly 16 bars, and the purring runs across the loop point.
- **Share prompt on screen** in the last quarter: "Send this to someone whose cat sleeps like a donut". It fades out before the final shot, so the loop frame stays clean.
- **Comment trigger** in the pinned comment: "Be honest: is your cat a donut right now?" (see `upload/UPLOAD.md`).

**Every sound effect is a real recording** (CC0):
- wind gusting at an old window
- a thermostat dial clicking
- a gas boiler firing up
- a cat breathing in its sleep, and purring
- a thermal camera's shutter
- a summer garden
- a real swish on every fast camera move (bamboo, a stick, a coat hanger, a shirt)

Only the music is synthesized.

## Files

- `output/why-cats-sleep-curled-up-like-a-donut.mp4`: upload this one (1080×1920, 30 fps, captions and share prompt burned in)
- `output/why-cats-sleep-curled-up-like-a-donut-no-captions.mp4`: the same video with no captions
- `output/mix_master.wav`: the mastered audio track
- `upload/`: title, description, thumbnails, SRT captions, pinned comment and settings

## Script (97 words, 196 wpm, 29.8 s of voice)

> Your cat isn't just sleeping in a donut. It's a living thermometer. The colder the room, the tighter the curl. A tight ball hides as much of the body as possible from the cold air, so less heat escapes. The nose tucks under the tail, so the cat breathes air it already warmed, and the tail works like a scarf. Warm the room up, and the donut loosens. On a hot day, the cat stretches out flat, dumping heat into the cool floor. So if your cat is a tight little ball, turn the heating up, because

## Shots

| Time | Line | Picture | Real sound |
|---|---|---|---|
| 0.00 | Your cat isn't just sleeping in a donut. | Straight down on the tight donut, the camera spinning down onto it | Window wind (Freesound 627793), room tone (BSB 2387) |
| 2.55 | It's a living thermometer. | The same cat through a thermal camera | Camera shutter (271010) |
| 4.20 | The colder the room, | A frosted window, snow falling outside; the wall thermostat drops to 16 °C | Thermostat dial (626659) |
| 5.40 | the tighter the curl. | Orbiting the tight ball; "16 °C" | Purring (502051) |
| 6.95 | A tight ball hides as much of the body as possible | A loosely curled cat beside the tight one; heat streams off the loose one; "LOOSE", "TIGHT" | Wind |
| 9.40 | from the cold air, | Cold air sliding across the floor and around the ball | Wind |
| 11.00 | so less heat escapes. | Thermal, from above: the loose cat glows wide, the tight one stays compact; "LESS HEAT LOST" | Shutter |
| 13.10 | The nose tucks under the tail, | Close on the tucked face; "NOSE", "TAIL" | A cat breathing in its sleep (801960) |
| 14.65 | so the cat breathes air it already warmed, | Warm breath circling in the pocket by the nose; "WARM AIR" | Breathing |
| 16.85 | and the tail works like a scarf. | Swinging round the ball; "SCARF" | Breathing |
| 19.20 | Warm the room up, | The thermostat spins up to 22 °C | Dial, the boiler fires (112846) |
| 20.30 | and the donut loosens. | A warm lounge: the loosely curled tabby; "22 °C" | Purring |
| 21.95 | On a hot day, the cat stretches out flat, | A sunny veranda: a tabby stretched out on a cool tiled step; "30 °C" | A summer garden (157778) |
| 23.85 | dumping heat into the cool floor. | Thermal: the cat's heat spreads into the stone; "COOL STONE" | Shutter, garden |
| 25.95 | So if your cat is a tight little ball, | Back to the tight donut; "16 °C" | Wind |
| 28.30 | turn the heating up, | The thermostat turned up | Dial |
| 29.05 | because | A whip back to the opening frame (the loop) | Purring across the loop |

## Sources to check before publishing

- **Curling up to save heat.** Curling into a ball reduces the surface area exposed to cold air, and with it the heat lost. This is a standard principle of animal thermoregulation, and the reason many mammals curl up in the cold and sprawl out in the heat.
- **Cats' comfort zone.** Cats' thermoneutral zone is often given as about 30–38 °C (National Research Council, *Nutrient Requirements of Dogs and Cats*, 2006). That's why a "cool" room for a cat is warm for us.
- **Nose under the tail.** Tucking the nose under the tail keeps the nose warm, and the cat breathes air warmed inside the curl. It's a common explanation; the script keeps it simple.
- **Sprawling in the heat.** Stretching out on a cool surface sheds heat by conduction. Exact temperatures vary from cat to cat. The 16 / 22 / 30 °C tags are illustrative, not thresholds.

## How it was made

The project is in `../remotion-cat-shorts/` (shared by the three Remotion cat shorts). This short's code is `src/dn/Donut.jsx`:

- `src/engine/Stage.jsx`: the render engine.
  - A Remotion composition draws an R3F `<Canvas>` frame by frame. It waits for assets and for the post-processing composer, then renders several sub-frames inside the shutter and averages them into a 2D canvas (real motion blur). More sub-frames are used when the camera moves fast.
  - Labels and HUDs are HTML on top, projected from the same camera function as the shot.
- `src/engine/cam.js`: the camera moves (keyframes with expo ease-out, orbits, whips).
- `src/engine/fx.js`:
  - particles (heat, cold air, breath, snow)
  - the window "portal" onto an HDRI and the frost
  - the wall thermostat
  - a thermal material for scans that keeps the blanket cool
- `src/kit/kit.js`: the scan loader and helpers from the earlier cat shorts.

## Assets and rights

- **3D cats (CC BY 4.0, attribution required).** Put the credit line from `upload/UPLOAD.md` in the description.
  - "My other cat" by Abby Crawford (sketchfab.com/abby)
  - "Sleeping Cat On The Bed 1 - 3D scan" by Alben Tan (sketchfab.com/albentan2012)
  - "Sleeping Cat On The Table - 3D Scan" by Alben Tan
  - Downloaded through the Objaverse dataset (allenai/objaverse on Hugging Face).
- **HDRIs:** Poly Haven (CC0): small_empty_room_3, wooden_lounge, veranda, snowy_forest_path_01.
- **Textures:** ambientCG (CC0): WoodFloor051, Plaster001, Tiles107.
- **Voice:** Kokoro TTS (Apache-2.0), voice `am_fenrir` at speed 0.9, cut just before the repeated "Your".
- **Sound effects:** all CC0 (public domain, no credit required).
  - **From Freesound:**
    - 627793 "Old window gusty wind.wav" (poots)
    - 626659 "Rotary Dial Switch (Clicks).wav" (Epease123)
    - 112846 "gas_boiler_start_stop_02.wav" (xdrav)
    - 801960 "Elderly female cat breathing" (Sadiquecat)
    - 502051 "Cat Purring.wav" (shelbyshark)
    - 271010 "Camera Shutter Click" (Kodack)
    - 157778 "AMB_garden_summer_afternoon_birds and wind" (matucha)
  - **Swishes** (Freesound): 719637 and 719636 "Fast whoosh, bamboo swoosh through air" (zapsplat.com), 855844 "Whoosh - Long Bamboo stick" (Sadiquecat), 352719 "Woosh (stick swung in the air)" (Dalesome), 257713 "Whoosh.wav" (vmgraw, a coat hanger), 391448 "Shirt Whoosh 1.wav" (saturdaysoundguy).
  - **From BigSoundBank (Joseph Sardin):** room tone 2387.
- **Music:** synthesized in `../remotion-cat-shorts/audio/mix_cats3.py` (16 bars).
- **Software:**
  - Remotion. Its license is free for individuals and companies of up to 3 people; larger companies need a Remotion company license.
  - three.js, @react-three/fiber, @react-three/drei, @react-three/postprocessing (MIT).
- **Caption font:** Nunito ExtraBold (SIL Open Font License).

## Rebuild

`./build.sh`. It fetches the assets, renders the 893 frames with Remotion (about 3 hours on 4 CPU cores with software WebGL), mixes and masters the audio, and encodes both versions.
