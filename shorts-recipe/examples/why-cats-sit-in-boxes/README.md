# Why Cats Sit In Boxes, Even Fake Ones 📦🐈

A 34-second vertical short (15 shots), made with **Remotion + React Three Fiber**:

- **A real cat's 3D model, rigged** ("Fripouille", CC BY 4.0): crouching inside the shapes on the floor, standing in a box with only its head and shoulders above the rim, ducking down when something big passes.
- **The 2021 study, rebuilt on an oak floor:**
  - a square of tape
  - the illusion: four black "pac-man" shapes that make the brain see a square that isn't there
  - the control: the same shapes turned outward
  - On screen, the square's missing edges glow in where your brain fills them.
- **A cardboard box** built from ambientCG's photographed cardboard (CC0), with its flaps folded out. Plus a felt toy mouse, a shelter kennel, a plush cat bed with a price tag, and a thermal view of a real scanned cat asleep in a box (CC BY 4.0).
- **Real rooms from Poly Haven HDRIs** (CC0); ambientCG floors and fabrics.
- **Camera:** a new move about every 2 seconds, fast in and settling (crash zooms straight down, swinging orbits, whip pans). Each frame averages several sub-frames inside the shutter, so fast moves get real motion blur. Also depth of field, bloom, filmic tone mapping and grain (`@react-three/postprocessing`).

It follows the playbook's engagement section:

- **Hook.** Frame one looks straight down at the cat inside the illusory square, spinning down onto it. The caption reads "Cats love boxes".
- **Seamless loop.** The script ends on words that the first line completes: "…for the box it came in, it's because → cats love boxes so much, they'll sit in one that isn't even there." The last shot lands on exactly the frame the video opens on. The music is exactly 16 bars, and the purring runs across the loop point.
- **Share prompt on screen** in the last quarter: "Send this to someone whose cat loves boxes". It fades out before the final shot, so the loop frame stays clean.
- **Comment trigger** in the pinned comment: "Be honest: what's the weirdest thing your cat has sat in?" (see `upload/UPLOAD.md`).

**Every sound effect is a real recording** (CC0):
- paper sheets laid down, and tape on the floor
- cardboard rustling, folding and knocking
- packing tape
- a big dog barking
- cats and dogs in a shelter
- purring
- a thermal camera's shutter
- a real swish on every fast camera move

Only the music is synthesized.

## Files

- `output/why-cats-sit-in-boxes.mp4`: upload this one (1080×1920, 30 fps, captions and share prompt burned in)
- `output/why-cats-sit-in-boxes-no-captions.mp4`: the same video with no captions
- `output/mix_master.wav`: the mastered audio track
- `upload/`: title, description, thumbnails, SRT captions, pinned comment and settings

## Script (103 words, 186 wpm, 33.7 s of voice)

> Cats love boxes so much, they'll sit in one that isn't even there. In a 2021 study, owners put paper shapes on the floor. One was an illusion: four pac-man shapes that trick the brain into seeing a square. Cats sat in it about as often as a real square. Any outline feels like a hiding spot. A box hides an ambush hunter from its prey, and from anything bigger. In a shelter study, cats given a box calmed down faster. And cardboard holds in heat. So when your cat ignores the bed you bought for the box it came in, it's because

## Shots

| Time | Line | Picture | Real sound |
|---|---|---|---|
| 0.00 | Cats love boxes so much, | Straight down on the cat inside the illusory square | Purring (Freesound 502051), room tone (BSB 2387) |
| 1.75 | they'll sit in one that isn't even there. | Low and wide: the cat crouched inside four black shapes | Room |
| 3.90 | In a 2021 study, | From above: tape square, illusion, control; "2021 STUDY" | — |
| 6.00 | owners put paper shapes on the floor. | The paper shapes drop onto the floor one by one | Paper laid down (471903) |
| 8.45 | One was an illusion: | Straight down on the four pac-man shapes; "ILLUSION" | — |
| 10.15 | four pac-man shapes that trick the brain into seeing a square. | The missing edges glow in | — |
| 13.60 | Cats sat in it about as often as a real square. | The cat in the illusion; "ILLUSION ≈ REAL SQUARE" | Purring |
| 16.75 | Any outline feels like a hiding spot. | From above: the cat crouched inside a square of tape | Tape (742620) |
| 19.75 | A box hides an ambush hunter from its prey, | In a box, eyes just over the rim, tracking a toy mouse | Cardboard (334215) |
| 22.25 | and from anything bigger. | A huge shadow sweeps over the box; the cat ducks | A big dog barking (440866), the box knocks (465450) |
| 23.95 | In a shelter study, cats given a box calmed down faster. | A shelter kennel with a box; a "STRESS" bar falls | A shelter (22973) |
| 27.40 | And cardboard holds in heat. | Thermal: the whole box, a cat asleep in it glowing hot, the cardboard warm inside | Shutter (271010) |
| 29.30 | So when your cat ignores the bed you bought | A plush bed with a $89 tag, empty; the cat in the box behind | Cardboard flaps (459447) |
| 31.30 | for the box it came in, it's because | The cat in its box | Packing tape (466211), a meow (418160) |
| 32.90 | (loop) | A whip back to the opening frame | Purring across the loop |

## Sources to check before publishing

- **The illusion study.** Smith, Chouinard & Byosiere (2021), "If I fits I sits: A citizen science investigation into illusory contour susceptibility in domestic cats", *Applied Animal Behaviour Science* 240, 105338. Owners placed a square, a Kanizsa illusory square and a control on the floor. Cats chose the illusory square about as often as the real square, and the control less often. The sample of cats that completed the trials was small.
- **The shelter study.** Vinke, Godijn & van der Leij (2014), "Will a hiding box provide stress reduction for shelter cats?", *Applied Animal Behaviour Science* 160, 86–93. Newly arrived shelter cats given a hiding box had lower stress scores in the first days than cats without one.
- **Ambush hunters.** Cats hunt by waiting under cover and are prey for larger animals, so enclosed spots feel safe. This is the standard explanation (e.g. Bradshaw, *Cat Sense*, 2013).
- **Warmth.** Cardboard insulates. Cats' comfort zone is warm (about 30–38 °C; National Research Council, 2006).
- **On screen.** The stress bar and the $89 tag are illustrations, not data.

## How it was made

The project is in `../remotion-cat-shorts/` (shared by the three Remotion cat shorts). This short's code is `src/bx/Boxes.jsx`:
- the box, paper shapes, glowing illusory edges, toy mouse, kennel and cat bed
- the cat's poses
- the shots

The render engine, camera moves and labels are described in `../remotion-cat-shorts/README.md`.

## Assets and rights

- **3D cats (CC BY 4.0, attribution required).** Put the credit line from `upload/UPLOAD.md` in the description.
  - "3d modelling my cat: Fripouille" by guillaume bolis (sketchfab.com/guillaume.bolis.neko). Changed: refitted, re-rigged, posed.
  - "My other cat" by Abby Crawford (sketchfab.com/abby): the cat asleep in the box in the thermal shot. Changed: the fleece it was scanned on is cropped to the box floor; shown in thermal colours.
  - Downloaded through the Objaverse dataset (allenai/objaverse on Hugging Face).
- **HDRIs:** Poly Haven (CC0): kiara_interior, small_empty_room_3.
- **Textures:** ambientCG (CC0): Cardboard004, WoodFloor051, Paper005, Fabric061, Concrete031.
- **Voice:** Kokoro TTS (Apache-2.0), voice `am_fenrir` at speed 0.9, cut just before the repeated "Cats".
- **Sound effects:** all CC0 (public domain, no credit required).
  - **From Freesound:**
    - 471903 "Paper Rustling 1 (Newspaper)" (Sheyvan)
    - 742620 "Masking Tape Short Piece" (WaltzOfTheWifi)
    - 334215 "Cardboard Box Rustle 5" (WasabiWielder)
    - 465450 "foley_Cardboard Box Hit.wav" (ittou)
    - 459447 "20 Cardboard Folding.mp3" (Coral_Island_Studios)
    - 466211 "PackingTape.wav" (Harrisando)
    - 440866 "Angry big dog barking - Close" (v23)
    - 22973 "cats kittens dogs.wav" (cognito perceptu)
    - 418160 "Cat meowing and purr.wav" (14FPanskaZummer_Jakub)
    - 502051 "Cat Purring.wav" (shelbyshark)
    - 271010 "Camera Shutter Click" (Kodack)
    - the swishes listed in `../why-cats-sleep-curled-up-like-a-donut/README.md`
  - **From BigSoundBank (Joseph Sardin):** room tone 2387.
- **Music:** synthesized in `../remotion-cat-shorts/audio/mix_cats3.py` (16 bars).
- **Software:**
  - Remotion. Its license is free for individuals and companies of up to 3 people; larger companies need a Remotion company license.
  - three.js, @react-three/fiber, @react-three/drei, @react-three/postprocessing (MIT).
- **Caption font:** Nunito ExtraBold (SIL Open Font License).

## Rebuild

`./build.sh` (about 3 hours of rendering on 4 CPU cores with software WebGL).
