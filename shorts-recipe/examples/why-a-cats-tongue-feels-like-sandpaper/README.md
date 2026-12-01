# Why A Cat's Tongue Feels Like Sandpaper 👅🐈

A 33-second vertical short (15 shots), made with **Remotion + React Three Fiber**:

- **The tongue up close, built in code:** a wet pink surface covered in backward-pointing hooks (papillae), each ending in a hollow scoop. In the close-ups the scoops fill with saliva.
- **The whole tongue from above,** with its 290 hooks counted onto it.
- **A cross-section of fur:** hair standing on skin, and a slab of tongue pressing down through it. The hooks reach the skin and leave drops of saliva behind.
- **A real cat's 3D model, rigged** ("Fripouille", CC BY 4.0), with a tongue added that slides out, curls its tip and licks: grooming its raised paw, and licking the back of a person's hand.
- **A scanned human hand and forearm** ("Hand" by BC-Studio, CC BY 4.0).
- **A thermal-camera view** of the same cat grooming, with a cooler patch where the spit dries.
- **Real rooms and studio light from Poly Haven HDRIs** (CC0); ambientCG wood floor.
- **Camera:** a new move about every 2 seconds (crash zooms, swinging orbits, whip pans), with real motion blur from averaged sub-frames, depth of field, bloom, filmic tone mapping and grain (`@react-three/postprocessing`).

It follows the playbook's engagement section:

- **Hook.** Frame one is low over a field of the hooks, looking back toward the throat. The caption reads "Your cat's tongue".
- **Seamless loop.** The script ends on words that the first line completes: "…and it feels like sandpaper, it's because → your cat's tongue is covered in tiny hooks." The last shot rushes back in over the hooks and lands on the opening frame. The music is exactly 16 bars, and the purring runs across the loop point.
- **Share prompt on screen** in the last quarter: "Send this to someone whose cat licks them". It fades out before the final shot, so the loop frame stays clean.
- **Comment trigger** in the pinned comment (see `upload/UPLOAD.md`).

**Every sound effect is a real recording** (CC0):
- a cat licking and grooming herself, and a single lick
- purring
- water drops (the scoops filling)
- a ticking clock (the counter, and "a quarter of their waking hours")
- a thermal camera's shutter
- a stroke of sandpaper
- a real swish on every fast camera move

Only the music is synthesized.

## Files

- `output/why-a-cats-tongue-feels-like-sandpaper.mp4`: upload this one (1080×1920, 30 fps, captions and share prompt burned in)
- `output/why-a-cats-tongue-feels-like-sandpaper-no-captions.mp4`: the same video with no captions
- `output/mix_master.wav`: the mastered audio track
- `upload/`: title, description, thumbnails, SRT captions, pinned comment and settings

## Script (104 words, 188 wpm, 33.2 s of voice)

> Your cat's tongue is covered in tiny hooks. About 290 of them, all pointing backward, made of keratin, like your fingernails. And every tip is hollow, like a little spoon. When your cat licks, each spoon fills with spit. Then the hooks rake through the fur, right down to the skin, and leave the spit there. It's a brush and a sponge at the same time. Cats spend up to a quarter of their waking hours on it. And as the spit dries, it cools them, the way sweat cools you. So when your cat licks you and it feels like sandpaper, it's because

## Shots

| Time | Line | Picture | Real sound |
|---|---|---|---|
| 0.00 | Your cat's tongue is covered in tiny hooks. | Low over a field of hooks on a wet pink tongue | A lick, room tone (BSB 2387) |
| 2.98 | About 290 of them, | The whole tongue from above; the hooks counted on, "290 HOOKS" | A ticking clock (511967) |
| 4.42 | all pointing backward, | Side view: every hook curls back; "← TO THE THROAT" | — |
| 5.52 | made of keratin, like your fingernails. | One hook, close; "KERATIN, like your fingernails" | — |
| 8.10 | And every tip is hollow, like a little spoon. | Its tip turns to show the scoop; "HOLLOW"; a drop of saliva fills it | A water drop (257349) |
| 11.05 | When your cat licks, | The cat licking its raised paw | Licking (844503) |
| 12.02 | each spoon fills with spit. | Over the hooks: the scoops fill with saliva | Water drops |
| 14.13 | Then the hooks rake through the fur, | Cross-section: the tongue presses down through the fur; "SKIN" | Grooming (844503) |
| 16.65 | right down to the skin, and leave the spit there. | Low along the skin: combed hair and drops of saliva | Drops |
| 18.70 | It's a brush and a sponge at the same time. | Over the wet hooks; "BRUSH + SPONGE" | Licking (467080) |
| 21.87 | Cats spend up to a quarter of their waking hours on it. | The cat grooming its paw; "24% of its waking hours" | Purring and licking (213347), a clock tick |
| 25.35 | And as the spit dries, it cools them, | Thermal camera: the cat grooming | Thermal camera shutter (271010) |
| 27.70 | the way sweat cools you. | Thermal, closer: a cooler patch where it licked; "COOLER" | — |
| 29.50 | So when your cat licks you and it feels like sandpaper, | The cat licking the back of a hand | Licking, one lick (461180), sandpaper (764684) |
| 31.65 | it's because | A rush back in over the hooks to the opening frame | Purring across the loop |

## Sources to check before publishing

- **The tongue.** Noel & Hu (2018), "Cats use hollow papillae to wick saliva into fur", *PNAS* 115(49), 12377–12382:
  - A domestic cat's tongue has about 290 papillae: sharp, rear-facing keratin spines.
  - Each tip is scoop-shaped, with a U-shaped cavity that wicks up saliva in about 0.1 s and releases it when it touches fur.
  - The papillae are long enough to reach the skin through the cat's compressed fur.
  - House cats spend up to 24% of their waking time grooming.
  - Evaporating saliva can supply up to about a quarter of the cooling a cat needs.
- **Keratin.** The papillae are keratin, the same protein as our nails (Noel & Hu, above).
- **On screen.** The papillae and the fur cross-section are built from the paper's description, not scanned; the size of the drops is illustrative. The thermal shot shows the idea (a cooler patch where saliva evaporates), not a measurement.

## How it was made

The project is in `../remotion-cat-shorts/` (shared by the Remotion cat shorts). This short's code:
- `src/tg/Tongue.jsx`: the sets (the macro tongue, the whole tongue, one papilla, the fur cross-section, the room, the thermal view) and the shots
- `src/kit/tongue.js`: the papilla with its scoop, the field of papillae with saliva drops, and the tongue on the cat's jaw that licks

The render engine, camera moves and labels are described in `../remotion-cat-shorts/README.md`.

## Assets and rights

- **3D models (CC BY 4.0, attribution required).** Put the credit line from `upload/UPLOAD.md` in the description.
  - "3d modelling my cat: Fripouille" by guillaume bolis (sketchfab.com/guillaume.bolis.neko). Changed: refitted, re-rigged, posed, a tongue and mouth added; a bare copy shown in thermal colours.
  - "Hand" by BC-Studio (Sketchfab). Changed: scaled and posed.
  - Downloaded through the Objaverse dataset (allenai/objaverse on Hugging Face).
- **HDRIs:** Poly Haven (CC0): studio_small_08, wooden_lounge.
- **Textures:** ambientCG (CC0): WoodFloor051.
- **Voice:** Kokoro TTS (Apache-2.0), voice `am_fenrir` at speed 0.85, cut just before the repeated "Your".
- **Sound effects:** all CC0 (public domain, no credit required).
  - **From Freesound:**
    - 844503 "Pearl the cat cleaning herself" (Sadiquecat)
    - 467080 "Catlicking.MP3" (DocSmilax)
    - 461180 "05_cat_lick.wav" (tovje_amma)
    - 213347 "Cat purring & licking" (peridactyloptrix)
    - 502051 "Cat Purring.wav" (shelbyshark)
    - 257349 "small water drops" (arseniiv)
    - 511967 "Clock Ticks (Loopable!)" (se2001)
    - 764684 "sand paper stroke" (getwecked)
    - 271010 "Camera Shutter Click" (Kodack)
    - the swishes listed in `../why-cats-sleep-curled-up-like-a-donut/README.md`
  - **From BigSoundBank (Joseph Sardin):** room tone 2387.
- **Music:** synthesized in `../remotion-cat-shorts/audio/mix_cats3.py` (16 bars).
- **Software:**
  - Remotion. Its license is free for individuals and companies of up to 3 people; larger companies need a Remotion company license.
  - three.js, @react-three/fiber, @react-three/drei, @react-three/postprocessing (MIT).
- **Caption font:** Nunito ExtraBold (SIL Open Font License).

## Rebuild

`./build.sh` (several hours of rendering on 4 CPU cores with software WebGL).
