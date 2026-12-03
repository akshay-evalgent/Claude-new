# Play Video Games With Your Mind 🧠🎮

A 34-second vertical short (16 shots), made with **Remotion + React Three Fiber**:

- **A gamer's desk:** a real DualSense controller model and a mechanical keyboard model (both CC BY 4.0) fly off the desk, leaving a monitor (CC BY 4.0) running the game.
- **The game, built in code:** a neon arena with a little avatar that collects glowing orbs. The camera chases it, and when it's steered by an older system it stalls against a wall.
- **A real MRI scanner model** ("MRI Machine", CC BY 4.0) in a tiled scanner room from a Poly Haven HDRI. The patient lies under a hospital sheet that drapes over the real table (its shape found by casting rays onto the model) and slides into the bore on a cradle, with a pair of real scanned sneakers sticking out (Smithsonian Open Access, CC0).
- **A real brain model** ("Human brain, Cerebrum & Brainstem", CC BY 4.0) with sparks of activity, a scan plane that sweeps it every 2 seconds, jagged red "forced" patterns and smooth teal "well-worn routes" that run along its surface.
- **A desire path** worn through a lawn (ambientCG grass and ground, 150,000 grass blades), for the "well-worn routes" idea.
- **Camera:** a new move about every 2 seconds (crash zooms, whip pans, chase cameras), with real motion blur from averaged sub-frames, depth of field, bloom, filmic tone mapping and grain (`@react-three/postprocessing`).

It follows the playbook's engagement section:

- **Hook.** Frame one is the controller on the desk, about to fly off. The caption reads "No controller."
- **Seamless loop.** The script ends on words that the first line completes: "…One day, maybe: → No controller. No keyboard. Just your brain." The last shot pushes back in on the desk and lands on the opening frame. Thumbs on a controller cross the loop point, and the music is exactly 16 bars.
- **Share prompt on screen** in the last quarter: "Send this to a gamer who would try this". It shows from 25.4 s and fades out before the final shot, so the loop frame stays clean.
- **Comment trigger** in the pinned comment (see `upload/UPLOAD.md`).

**Every sound effect is a real recording of the thing on screen** (CC0, and two CC BY 4.0 recordings of real MRI scanners):
- buttons on a gamepad, typing on a mechanical keyboard
- a game controller dropped, a keyboard slammed down
- real MRI scanners running their sequences, and a scanner room's hum
- birds over a park and footsteps on grass
- a real swish on every fast camera move

The game's coin and menu blips are game sounds, as they would be in a real game. Only the music is synthesized.

## Files

- `output/play-video-games-with-your-mind.mp4`: upload this one (1080×1920, 30 fps, captions and share prompt burned in)
- `output/play-video-games-with-your-mind-no-captions.mp4`: the same video with no captions
- `output/mix_master.wav`: the mastered audio track
- `upload/`: title, description, thumbnails, SRT captions, pinned comment and settings

## Script (97 words, 172 wpm, 33.8 s of voice)

> No controller. No keyboard. Just your brain. Scientists at Yale let people steer a character in a video game using only their thoughts. Each player lay in an MRI scanner that took a new picture of their brain every two seconds, and a computer turned that activity into movement. Older systems like this were so hard that about a third of people never learned them. Yale's trick: instead of forcing new patterns, it followed the well-worn routes the brain already uses. Players learned it in under an hour. Today it takes a giant scanner. One day, maybe:

## Shots

| Time | Line | Picture | Real sound |
|---|---|---|---|
| 0.00 | No controller. | The desk: the controller flies off | Gamepad buttons (740413), the controller hitting the floor (535545), room tone (BSB 2387) |
| 1.20 | No keyboard. | The keyboard goes too | Typing (502653), the keyboard slammed down (390450) |
| 2.30 | Just your brain. | A flash, then the brain, sparking with activity | — |
| 4.30 | Scientists at Yale let people steer a character in | The monitor: the game running; "YALE", "Nature Neuroscience, 2026" | Coin blips from the game (347174) |
| 6.80 | a video game using only their thoughts. | Chasing the avatar through the arena; "STEERED BY THOUGHT" | Orbs collected |
| 9.38 | Each player lay in an MRI scanner that took | The scanner room, the patient under a sheet; "fMRI SCANNER" | A real MRI scanner (336851, 442835), the room's hum (708208) |
| 12.30 | a new picture of their brain every two seconds, and | The brain, a scan sweeping it every 2 s; a 2-second timer | A scan sequence on each new image (336851) |
| 15.05 | a computer turned that activity into movement. | The avatar moving again; "BRAIN ACTIVITY → MOVEMENT" | Orbs collected |
| 18.00 | Older systems like this were so hard | The avatar stuck against a wall; "OLDER SYSTEMS" | A menu blip (427455) |
| 20.30 | that about a third of people never learned them. | Three brains; the third goes dark; "1 IN 3", "never learned to control them" | — |
| 22.60 | Yale's trick: instead of forcing new patterns, | Jagged red patterns forced across the brain; "YALE'S TRICK" | — |
| 25.30 | it followed the well-worn routes | A path worn through a lawn; "WELL-WORN ROUTES" | Park birds (688301), footsteps on grass (682128) |
| 27.00 | the brain already uses. | Smooth teal routes flowing along the brain | — |
| 28.85 | Players learned it in under an hour. | Chasing the avatar, collecting every orb; a clock: "LEARNED IN UNDER AN HOUR" | Orbs collected |
| 30.90 | Today it takes a giant scanner. | Pulling back from the scanner: it fills a room | The MRI scanner (336852) |
| 33.00 | One day, maybe: | Back in on the desk: the opening frame | Gamepad buttons across the loop |

## Sources to check before publishing

- **The study.** Busch, Fincke, Lajoie, Krishnaswamy & Turk-Browne (2026), "Human learning of noninvasive brain–computer interfaces via manifold geometry", *Nature Neuroscience* (9 June 2026), doi:10.1038/s41593-026-02311-2. Yale News, 9 June 2026 (news.yale.edu/2026/06/09/brain-computer-interface-works-not-against-brain).
  - Participants steered an avatar through a virtual arena, first with a joystick, then "purely by thinking", in an fMRI scanner that "read a new brain scan every two seconds and instantly translated it into the avatar's movement direction".
  - Older fMRI neurofeedback BCIs: "About a third of users never gain control, regardless of how many hours they practice", and they "require up to 10 long training sessions per person". The one-third figure is about those fMRI systems, which is how the script uses it ("older systems like this").
  - The new mappings follow the brain's existing activity patterns (its "neural manifold"); participants "learned to control the avatar with less than an hour of training — and sometimes much faster". A mapping outside those patterns produced no learning in the same time.
- **On screen.** The game, arena and avatar are built for the video, not the study's own game. The scanner model's table stops short of the ring, so a sliding cradle is added to carry the patient into the bore, as on a real scanner. The "giant scanner" line is the narration's point that this needs an MRI scanner today; "One day, maybe" is the loop line, not a claim from the study.

## How it was made

The project is in `../remotion-cat-shorts/` (shared by the Remotion shorts). This short's code:
- `src/mg/Mind.jsx`: the desk, the game and its arena, the MRI room and the draped sheet, the brain with its sparks, scans and paths, the lawn and its worn path, the overlays (scan timer, clock) and the shots
- `src/n3/common.jsx`: helpers shared with shorts #43 and #44
- `audio/mix_n3.py`: the sound effects, music and voice mix for #43–#45

The render engine, camera moves and labels are described in `../remotion-cat-shorts/README.md`.

## Assets and rights

- **3D models (CC BY 4.0, attribution required).** Put the credit line from `upload/UPLOAD.md` in the description. All downloaded through the Objaverse dataset (allenai/objaverse on Hugging Face).
  - "Playstation 5 Dualsense" by AHarmlessPotato (Sketchfab). Changed: rescaled, animated.
  - "Mechanical Keyboard - Aesthetic" by M.Reslan (Sketchfab). Changed: rescaled, animated.
  - "Monitor" by Microsoft (Sketchfab). Changed: rescaled, a game screen added.
  - "MRI Machine" by Phillip Stephens (Sketchfab). Changed: rescaled, turned.
  - "Human brain, Cerebrum & Brainstem" by FrankJohansson (Sketchfab). Changed: rescaled, glowing paths added.
- **Sneakers (CC0):** Smithsonian Open Access, "Pair of blue sneakers worn by Wellington Webb while campaigning" (NMAAHC 2014.46.5ab).
- **HDRIs:** Poly Haven (CC0): small_empty_room_3, hospital_room_2, aarfontein_pan, studio_small_08.
- **Textures:** ambientCG (CC0): WoodFloor051, Tiles107, Plaster001, Grass004, Ground037, Fabric061.
- **Voice:** Kokoro TTS (Apache-2.0), voice `am_fenrir` at speed 0.9, cut just before the repeated "No".
- **Sound effects:**
  - **CC BY 4.0 (credit required, already in the description's credit line):**
    - 336851 "MRI scanner 3.wav" and 336852 "MRI scanner 2.wav" (borQue): the MRI scanner of UMC Utrecht
    - 442835 "MRI - PD T2 - Proton density - T2 weighted.wav" (solidphase): a 1.5 T scanner running a PD/T2 sequence
  - **CC0, from Freesound:**
    - 740413 "gamepad quickly pressing buttons 1" (FOSSarts)
    - 535545 "Hand controller Drop_Desk_wood.wav" (snapssound)
    - 502653 "Fast Typing on Mechanical Keyboard" (HeinzBBQ)
    - 390450 "Slamming_keyboard.mp3" (IgnoreThisAccount)
    - 347174 "Coin Pickup Sound V 0.2" (Davidsraba): a game sound
    - 427455 "AB_button_select.ogg" (ArtemBasov)
    - 708208 "X-Ray Room Ambience" (Kate_is_yellow): a scanner room's hum (an X-ray room)
    - 688301 "Park Birds [Clean].wav" (Shankfosho)
    - 682128 "Footsteps Grass.wav" (HenKonen)
    - the swishes listed in `../why-cats-sleep-curled-up-like-a-donut/README.md`
  - **From BigSoundBank (Joseph Sardin):** room tone 2387.
- **Music:** synthesized in `../remotion-cat-shorts/audio/mix_n3.py` (16 bars).
- **Software:**
  - Remotion. Its license is free for individuals and companies of up to 3 people; larger companies need a Remotion company license.
  - three.js, @react-three/fiber, @react-three/drei, @react-three/postprocessing (MIT).
- **Caption font:** Nunito ExtraBold (SIL Open Font License).

## Rebuild

`./build.sh` (several hours of rendering on 4 CPU cores with software WebGL).
