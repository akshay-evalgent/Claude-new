# Why Ice Is Slippery 🧊

A 35-second vertical short (13 shots), made with **Remotion + React Three Fiber**:

- **A real boot, scanned** ("Columbia Boot Scan", CC BY 4.0) with a jeans leg, stepping onto a frozen lake and sliding out from under you. Cracks spread from the boot; the ice is a live reflective surface (drei's `MeshReflectorMaterial`) on ambientCG ice and snow textures.
- **A real hockey skate model** ("Ice Hockey Skate", CC BY 4.0) gliding across a rink, for the friction answer.
- **A frozen lake from a Poly Haven HDRI** (CC0), lit by its own low sun.
- **The molecular simulation, rebuilt in code:** a crystal of hexagonal ice (ice Ih: oxygens on its real lattice, a = 4.52 Å, c = 7.36 Å, one hydrogen on each O–O bond, hydrogen bonds drawn), one lopsided water molecule at its 104.5° angle with its − and + ends, and a layer of rubber chains from the sole that slides over the top. The top layers tug loose and scramble into a disordered film while the deeper layers stay crystal, then the same thing frozen at −263 °C.
- **Camera:** a new move about every 2 seconds (crash zooms, whip pans, a dive from the lake into the molecules), with real motion blur from averaged sub-frames, depth of field, bloom, filmic tone mapping and grain (`@react-three/postprocessing`).

It follows the playbook's engagement section:

- **Hook.** Frame one is the boot landing on bare ice and starting to slide. The caption reads "Everything you were taught".
- **Seamless loop.** The script ends on words that the first line completes: "…So next time you slip, remember: → Everything you were taught about why ice is slippery is probably wrong." The last shot is the boot stepping down onto the ice and lands on the opening frame. The boot's footfall is right on the loop point. The music is exactly 16 bars, and the wind and lake beds cross the seam.
- **Share prompt on screen** in the last quarter: "Send this to someone who fell on ice this week". It shows from 26.3 s, fades out before the final shot, so the loop frame stays clean.
- **Comment trigger** in the pinned comment (see `upload/UPLOAD.md`).

**Every sound effect is a real recording of the thing on screen** (CC0):
- boots sliding on ice, and a long slide on a frozen road
- a body falling on hard snow
- ice cracking, and a frozen lake's deep fractures and low booms
- a hockey skate cutting the ice, and people skating on a frozen lake
- winter wind
- a real swish on every fast camera move

Only the music is synthesized.

## Files

- `output/why-ice-is-slippery.mp4`: upload this one (1080×1920, 30 fps, captions and share prompt burned in)
- `output/why-ice-is-slippery-no-captions.mp4`: the same video with no captions
- `output/mix_master.wav`: the mastered audio track
- `upload/`: title, description, thumbnails, SRT captions, pinned comment and settings

## Script (97 words, 167 wpm, 34.9 s of voice)

> Everything you were taught about why ice is slippery is probably wrong. The old answer: your weight melts the ice. But to do that, you'd have to weigh thousands of kilograms. Friction, then? Sliding does warm the ice, but ice is slippery before you even move. In 2025, physicists simulated the surface. Water molecules are lopsided, like tiny magnets. The molecules in your shoe tug on the top layers of ice and scramble the crystal into a slick, liquid-like film, even at minus 263 degrees. Scientists are still arguing about it. So next time you slip, remember:

## Shots

| Time | Line | Picture | Real sound |
|---|---|---|---|
| 0.00 | Everything you were taught about why ice | The boot lands on the lake and starts to slide | Boots sliding on ice (488508), wind (546871), the lake (818918) |
| 2.00 | is slippery is probably wrong. | A whip pan: the foot shoots forward, the leg goes down | A long slide on a frozen road (420392), a body falling on hard snow (675895) |
| 4.05 | The old answer: your weight melts the ice. | Close on the boot: a film of water spreads under the sole; "PRESSURE?" | — |
| 6.60 | But to do that, you'd have to weigh thousands of kilograms. | Above the boot, pushing in; cracks run out across the ice; "THOUSANDS OF KG" | Ice cracking (168712), the lake fracturing (737896) |
| 9.95 | Friction, then? Sliding does warm the ice, | A hockey skate glides past on a rink; "FRICTION?" | A skate on ice (593623), people skating on a lake (260707) |
| 12.60 | but ice is slippery before you even move. | The boot standing still; "0 km/h"; then it slips anyway | Wind, the lake |
| 15.30 | In 2025, physicists simulated the surface. | A dive from the lake down into the ice crystal; "COMPUTER SIMULATION · 2025" | Singing lake ice under the molecules (779044) |
| 18.95 | Water molecules are lopsided, like tiny magnets. | One water molecule, its − and + ends marked; "LIKE TINY MAGNETS" | — |
| 22.40 | The molecules in your shoe tug on the top layers of ice | The sole's molecules come down onto the crystal; "YOUR SHOE", "TUGS ON THE TOP LAYERS" | — |
| 25.00 | and scramble the crystal into a slick, liquid-like film, | The top layers break up and slide; "LIQUID-LIKE FILM" | Tiny ice crackles (168712) |
| 28.00 | even at minus 263 degrees. | The same, frozen blue; "−263 °C" | Ice crackles |
| 30.90 | Scientists are still arguing about it. | Back on the lake, the boot from behind; "STILL DEBATED" | A last creak (262635), wind |
| 33.00 | So next time you slip, remember: | The boot steps down onto the ice: the opening frame | The footfall on icy snow (563745), across the loop |

## Sources to check before publishing

- **The study.** Atila, Sukhomlinov & Müser (2025), "Cold Self-Lubrication of Sliding Ice", *Physical Review Letters* 135, 066204, doi:10.1103/1plj-7p4z (preprint arXiv:2402.10843). Saarland University press release, 29 August 2025: "Why we slip on ice: Physicists challenge centuries-old assumptions".
  - Molecular-dynamics simulations: "the low-energy zones arise when the dipoles of surface molecules are aligned with and thus attracted by the counterbody's electrostatic field"; the ice surface turns amorphous ("cold, displacement-driven amorphization") rather than melting.
  - The simulations start at T = 10 K (−263 °C), and the ice liquefies there "roughly six times faster" than at −10 °C. The press release says the film at such low temperatures is "more viscous than honey".
  - It argues against pressure melting ("would require the true contact … to be unreasonably small to explain skiing at −20 °C") and frictional heating (slider-heating experiments found no warming; ice is slippery from the start).
- **"Thousands of kilograms"** is a back-of-envelope figure, not from the paper. Ice's melting point drops only about 0.074 °C per MPa, so melting it at −10 °C takes roughly 135 MPa. On a skate blade's ~3 cm² of contact that's about 4,000 kg; on a boot sole it's far more. So "thousands" is the low end.
- **"Still debated."** This is one simulation study, and other groups favour surface premelting or frictional melting. The script says it's still argued about; keep that line.
- **On screen.** The molecule shots are a rebuilt illustration of the simulation, not its output. The jeans leg is built in code; the boot and skate are real models.

## How it was made

The project is in `../remotion-cat-shorts/` (shared by the Remotion shorts). This short's code:
- `src/ic/Ice.jsx`: the lake, the boot and leg and its slide, the cracks, the rink, the ice crystal, the water molecule, the sole layer and the shots
- `src/n3/common.jsx`: helpers shared with shorts #44 and #45 (model loading and clean-up, particle bursts, an aimed spotlight)
- `audio/mix_n3.py`: the sound effects, music and voice mix for #43–#45

The render engine, camera moves and labels are described in `../remotion-cat-shorts/README.md`.

## Assets and rights

- **3D models (CC BY 4.0, attribution required).** Put the credit line from `upload/UPLOAD.md` in the description.
  - "Columbia Boot Scan" by Milkislegit (Sketchfab). Changed: the scan's base removed, rescaled, posed on a jeans leg.
  - "Ice Hockey Skate" by Lassi Kaukonen (sketchfab.com/thesidekick). Changed: rescaled.
  - Both downloaded through the Objaverse dataset (allenai/objaverse on Hugging Face).
- **HDRIs:** Poly Haven (CC0): frozen_lake, studio_small_08.
- **Textures:** ambientCG (CC0): Ice003, Snow006, Fabric069.
- **Voice:** Kokoro TTS (Apache-2.0), voice `am_fenrir` at speed 0.9, cut just before the repeated "Everything".
- **Sound effects:** all CC0 (public domain, no credit required).
  - **From Freesound:**
    - 488508 "slide.wav" (03Thib): a person sliding on ice in boots
    - 420392 "Sliding on a frozen asphalt road.wav" (Magdaadga)
    - 675895 "S29-30 Body falls in hard snow.wav" (craigsmith)
    - 563745 "FOOTSTEPS ON ICE/SNOW" (jamesdrake89)
    - 168712 "Ice Cracks" (karlis.stigis): a frozen puddle cracking
    - 262635 "Ice Crack 1" (j_p_higgins): recorded with a piezo frozen into a block of ice
    - 737896 "Ice - Lake fractures" (Vrymaa)
    - 818918 "frozen lake" (mentos987): a lake's ice cracking and booming
    - 779044 "FROZEN LAKE - 2" (Anilan)
    - 593623 "Skates on Ice.wav" (Rehanjo)
    - 260707 "Skating people on lake" (darthbaul)
    - 546871 "ATM INT Wind Howl Cold Winter 09 (stereo).wav" (Takkyi)
    - the swishes listed in `../why-cats-sleep-curled-up-like-a-donut/README.md`
  - **From BigSoundBank (Joseph Sardin):** room tone 2387.
- **Music:** synthesized in `../remotion-cat-shorts/audio/mix_n3.py` (16 bars, A minor).
- **Software:**
  - Remotion. Its license is free for individuals and companies of up to 3 people; larger companies need a Remotion company license.
  - three.js, @react-three/fiber, @react-three/drei, @react-three/postprocessing (MIT).
- **Caption font:** Nunito ExtraBold (SIL Open Font License).

## Rebuild

`./build.sh` (several hours of rendering on 4 CPU cores with software WebGL).
