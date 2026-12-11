# Why Cats Hate Aluminium Foil 😾

A 32.3-second vertical short (13 shots), made with **Remotion + React Three Fiber**. It rides a fresh Google Trends rise: "why
do cats hate aluminium foil" was a **Breakout** search on Google this week (+1,400%, up from +650% the day before).

- **A kitchen, built in code:**
  - **The room.** A marble worktop and wooden cabinets (Poly Haven textures, CC0), a tiled splashback, a plaster wall and a wood floor (ambientCG, CC0), lit by a real photographed interior (Poly Haven, CC0).
  - **Props.** A cutting board, a wooden bowl and a potted plant (Poly Haven, CC0).
- **The foil:**
  - **The surface.** A scanned sheet of crumpled aluminium foil (ambientCG Foil001, CC0) on a sheet whose crumples and dents move with time.
  - **The reflections.** It reflects a neutral studio room, so it reads as silver rather than as a mirror of the warm kitchen.
  - **The light patches.** As the foil moves, patches of light skitter over the splashback, the cabinet doors and the floor.
- **The cat:** the rigged real cat (CC BY 4.0). It sniffs the foil and leaps straight up with its back arched and its tail puffed. Later it hovers a paw over the foil, steps and snatches the paw back, and tracks the light patches.
- **A real house mouse** (CC BY 4.0) by the cabinets.
- **On-screen graphics:** each crinkle drawn as a ring, and a hearing chart (YOU 20,000 Hz, YOUR CAT 85,000 Hz).
- **Camera:** a new move about every 2 seconds, with motion blur, depth of field, bloom, filmic tone mapping and grain.

It follows the playbook's engagement section:

- **Hook.** Frame one shows a cat on a kitchen worktop with its nose to a sheet of foil, and at 0.6 s it leaps straight up. The first words: "Most cats freak out over foil".
- **Seamless loop.** The script ends "…So if your cat won't go near it, now you know:", and the video restarts on "Most cats freak out over foil…". The last shot pulls back to the opening frame, and the music is exactly 16 bars.
- **Share prompt on screen** in the last quarter: "Send this to someone whose cat hates foil" (24.6–28.2 s). It fades out before the last shot.
- **Comment trigger** in the pinned comment (see `upload/UPLOAD.md`).

**Every sound effect is a real recording of the thing it stands for:**

- real aluminium foil being crumpled and crinkled (two recordings)
- a real cat jumping, and a real cat hissing
- a real mouse squeaking
- a real cat chattering at prey, and a short meow
- a quiet kitchen (room tone)
- a real swish on each fast camera move

Only the music (C major: pads, pizzicato, celesta) is synthesized.

## Files

- `output/why-cats-hate-aluminium-foil.mp4`: upload this one (1080×1920, 30 fps, captions and share prompt burned in)
- `output/why-cats-hate-aluminium-foil-no-captions.mp4`: the same video with no captions
- `output/mix_master.wav`: the mastered audio track
- `captions.ass` (burned in), `captions.srt` (for YouTube), `words.json` (word timings), `script.txt`, `build.sh`
- `upload/`: title, description, thumbnails, pinned comment and settings

## Script (97 words, 32 s of voice)

> Most cats freak out over foil, and there are three reasons. First, the sound. Every crinkle is a burst of sharp little clicks, and cats hear sounds four times higher than we can, up to 85,000 hertz. Their hearing is tuned for the squeaks of mice. Second, the feel. Paw pads are packed with sensitive nerves, and foil shifts and crackles under every step. Third, the flash. Every move throws light around, like something alive. That's why people lay foil on counters to keep cats off. So if your cat won't go near it, now you know:

## Shots

| Time | Line | Picture | Real sound |
|---|---|---|---|
| 0.00 | Most cats freak out over foil, | On a kitchen worktop a cat sniffs a sheet of foil; it crackles and the cat leaps straight up, back arched, tail puffed | Foil (835787, 71273), a cat jumping (498845), a hiss (146963) |
| 2.60 | and there are three reasons. | From above: the cat on the floor, three sheets of foil on the worktop; "3 REASONS" | Kitchen room tone (205165) |
| 3.76 | First, the sound. | Close on the foil, crinkling; "1. THE SOUND" | Foil crumpled, close (835787) |
| 5.12 | Every crinkle is a burst of sharp little clicks, | The foil crushing, each click a ring; "SHARP CLICKS" | Foil crinkling (71273, 835787) |
| 7.90 | and cats hear sounds four times higher than we can, up to 85,000 hertz. | The cat's face, ears up; the chart: YOU 20,000 Hz, YOUR CAT 85,000 Hz; "4× HIGHER" | A faint crinkle off to one side |
| 13.00 | Their hearing is tuned for the squeaks of mice. | A house mouse by the cabinets; the cat locks on; "TUNED FOR MOUSE SQUEAKS" | A mouse squeaking (463789) |
| 15.92 | Second, the feel. | On the worktop, a paw raised over the foil; "2. THE FEEL" | A tick of foil |
| 17.42 | Paw pads are packed with sensitive nerves, | Low, under the paw; "PAW PADS: PACKED WITH NERVES" | |
| 19.42 | and foil shifts and crackles under every step. | The paw comes down, the foil gives, the paw snaps back | A foil crunch (71273), a short hiss |
| 22.68 | Third, the flash. | The foil shifting, light flaring off it; "3. THE FLASH" | Foil (835787) |
| 23.92 | Every move throws light around, like something alive. | Light patches skitter over the floor and the cat's eyes follow them; "LIKE SOMETHING ALIVE" | A cat chattering (850110) |
| 26.46 | That's why people lay foil on counters to keep cats off. | The worktop covered in foil, the cat staying on the floor; "FOIL ON THE COUNTER" | A short meow (412017) |
| 30.36 | So if your cat won't go near it, now you know: | Back to the opening frame | |

## Sources to check before publishing

- **Cat hearing.** Heffner & Heffner (1985), "Hearing range of the domestic cat", *Hearing Research* 19.
  - At 70 dB, cats hear from about 48 Hz to 85 kHz, one of the broadest ranges of any mammal.
  - Young people hear up to about 20 kHz, so 85 kHz is just over four times higher.
- **Tuned for mice.** Mice and rats call well into the ultrasound. Extended high-frequency hearing in cats is widely explained as an adaptation for hearing that prey. It's the standard explanation, though not something one experiment proved.
- **Crinkles are clicks.** A crumpling sheet doesn't make a smooth noise. It makes a series of separate sharp clicks, each one a crease snapping into place: Houle & Sethna (1996), *Phys. Rev. E* 54, on paper; Kramer & Lobkovsky (1996), *Phys. Rev. E* 53, on Mylar sheets.
  - The script does **not** claim that foil's crinkle reaches 85 kHz. How much ultrasound it carries isn't well measured. Vets and pet-care sites commonly suggest that its sharp, high-pitched sound is part of what bothers cats, and the script only puts the two facts side by side.
- **The three reasons.** The sound, the strange feel under the paws, and the flashing reflections are the reasons vets and pet-care sites usually give. They're explanations of observed behaviour, not results of a controlled study.
- **Paw pads.** A cat's paw pads are rich in nerve endings and sensory receptors (standard feline anatomy, in vet references).
- **Foil on counters.** Shelters and pet-care guides commonly suggest foil (along with double-sided tape) to keep cats off counters.
- **"Most cats."** Many cats avoid foil, but not all, and there's no survey with a percentage. If you rewrite the description, "many cats" is the safer wording.
- **On screen.**
  - The kitchen, the click rings and the light patches are made for the video.
  - The hearing chart is to scale: 20 against 85 on the same bar.

## How it was made

The project is in `../remotion-cat-shorts/` (shared by the Remotion shorts). This short's code:

- `src/af/Foil.jsx`: the kitchen, the foil, the light patches, the cat's poses (the sniff and leap, the raised paw, the step), the overlays (click rings, the hearing chart) and the shots.
  - **The foil:** a 96×64 sheet whose height is noise plus crumple and dents, recomputed each frame, with ambientCG's scanned normal and roughness maps. It reflects three.js's neutral `RoomEnvironment`, not the warm kitchen.
- `audio/mix_xmas.py`: sound effects, music and voice for #46–#49.

The voice is Kokoro (am_fenrir, 0.9× speed). Captions come from faster-whisper word timings.

## Rights and credits

- **3D models (CC BY 4.0, Sketchfab, via the Objaverse mirror):** "3d modelling my cat: Fripouille" by guillaume bolis (rigged and posed), and "House Mouse" by jc.sekinger.
- **Poly Haven (CC0):** the kiara interior HDRI, a studio HDRI, the marble_01 and kitchen_wood textures, a cutting board, a wooden bowl and a potted plant.
- **ambientCG (CC0):** Foil001 (crumpled aluminium foil), WoodFloor043, Tiles107 and Plaster001.
- **Sounds (CC0):**
  - From Freesound: BogumilaMerc and qubodup (foil), 16FPanskaRollerova_Adriena (a cat jumping), Zabuhailo (a cat hissing), shyguy014 (mouse squeaks), CatPhony (chattering), skymary (a meow), and justingregoire (kitchen room tone). The swishes are by zapsplat, Sadiquecat, Dalesome, vmgraw and saturdaysoundguy.
  - A BigSoundBank room tone.
- The music, the kitchen and the foil are made for this video.

The CC BY credit line is in the description (`upload/UPLOAD.md`); keep it.
