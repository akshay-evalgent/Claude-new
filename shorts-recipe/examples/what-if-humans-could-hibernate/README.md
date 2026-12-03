# What If Humans Could Hibernate 🐻💤

A 33-second vertical short (14 shots), made with **Remotion + React Three Fiber**:

- **A bedroom on a winter night:** a real "Messy Bed" model (CC BY 4.0) with someone asleep under a duvet that rises and falls with their breathing, snow piling on the window sill, and a wall calendar whose pages flip from November to April.
- **A bear asleep in its den:** a real bear model ("Grizzly Bear", CC BY 4.0), darkened and posed lying down, in a rock hollow (ambientCG rock, ground and snow) lit by snow light from the entrance. A puff of breath from its nose, and snow drifting in as the months pass.
- **A real human heart model** (CC BY 4.0) beating 55 times a minute and slowing to 9, with a live ECG trace.
- **A lemur in a hollow tree at night:** a real "Lemur" scan and a real "Hollowed Tree Trunk" scan (both CC BY 4.0), under a Poly Haven night sky. The lemur is given a thick, furry fat tail (see "On screen" below).
- **Sleep pods on the way to Mars:** a spaceship corridor built in code, astronaut models (CC BY 4.0) asleep in the pods, and NASA's Mars (CC0) in the window.
- **Camera:** a new move about every 2 seconds (crash zooms, whip pans), with real motion blur from averaged sub-frames, depth of field, bloom, filmic tone mapping and grain (`@react-three/postprocessing`).

It follows the playbook's engagement section:

- **Hook.** Frame one is someone asleep in a snowy bedroom. The caption reads "What if you could sleep from November to April".
- **Seamless loop.** The script ends on words that the first line completes: "…So if you hate winter, ask yourself: → What if you could sleep from November to April without eating a single bite?" The last shot pushes back into the bedroom and lands on the opening frame. The snoring crosses the loop point, and the music is exactly 16 bars.
- **Share prompt on screen** in the last quarter: "Send this to someone who hates winter". It shows from 24.7 s and fades out before the final shot, so the loop frame stays clean.
- **Comment trigger** in the pinned comment (see `upload/UPLOAD.md`).

**Every sound effect is a real recording of the thing it stands for** (CC0, and public domain from the U.S. National Park Service):
- a man snoring, calendar pages turning, winter wind
- a real bear breathing (a grizzly recorded in Yellowstone), water dripping in a cave
- a real human heartbeat on every beat of the on-screen heart rate, and a real ECG monitor's beep
- a night forest
- a deep ventilation hum for the ship, and an air line releasing for a pod sealing
- a real swish on every fast camera move

Only the music is synthesized.

## Files

- `output/what-if-humans-could-hibernate.mp4`: upload this one (1080×1920, 30 fps, captions and share prompt burned in)
- `output/what-if-humans-could-hibernate-no-captions.mp4`: the same video with no captions
- `output/mix_master.wav`: the mastered audio track
- `upload/`: title, description, thumbnails, SRT captions, pinned comment and settings

## Script (100 words, 185 wpm, 32.4 s of voice)

> What if you could sleep from November to April without eating a single bite? Bears already do. A black bear's heart slows from about 55 beats a minute to as few as 9. It breathes about once a minute and goes up to seven months without eating, drinking or peeing. Even a primate does it: a tiny lemur in Madagascar sleeps for seven months on fat stored in its tail. Now the European Space Agency is studying how to hibernate astronauts on the way to Mars, burning a quarter of their normal energy. So if you hate winter, ask yourself:

## Shots

| Time | Line | Picture | Real sound |
|---|---|---|---|
| 0.00 | What if you could sleep from November to April | A bedroom at night, snow at the window; someone asleep, the duvet rising and falling | A man snoring (432997), wind (546871), room tone (BSB 2387) |
| 2.10 | without eating a single bite? | A whip to the wall calendar: the pages flip from November to April; "NOV → APR" | Pages turning (457767, 393843) |
| 4.50 | Bears already do. | A bear asleep in its den, snow light at the mouth; "BEARS ALREADY DO" | A real bear breathing (NPS, Yellowstone), cave drips (580931), wind |
| 5.90 | A black bear's heart slows from about 55 beats a minute | The heart beating; an ECG trace reading 55 | A real heartbeat on every beat (616836), an ECG monitor's beep (243638) |
| 8.40 | to as few as 9. | Closer: the beats spread out until the trace reads 9 | The same, slowing |
| 11.10 | It breathes about once a minute | The bear's nose: one slow puff of breath; "1 BREATH / MIN" | The one breath (NPS) |
| 13.40 | and goes up to seven months | Snow drifts into the den; "MONTH 1 … 7", "7 MONTHS ASLEEP" | A gust of snow (546871) |
| 14.50 | without eating, drinking or peeing. | Above the sleeping bear; "✕ NO FOOD", "✕ NO WATER", "✕ NO PEEING" | Cave drips, wind |
| 16.85 | Even a primate does it: a tiny lemur in Madagascar | A hollow tree at night, a lemur curled up inside; "MADAGASCAR", "the first primate found to hibernate" | A night forest (417532) |
| 19.60 | sleeps for seven months on fat stored in its tail. | Close on the lemur and its thick tail; "FAT-TAILED DWARF LEMUR", "FAT STORE" | The night forest |
| 23.10 | Now the European Space Agency is studying how to hibernate astronauts | A corridor of sleep pods, Mars in the window; "EUROPEAN SPACE AGENCY" | A deep ventilation hum (524286) |
| 25.70 | on the way to Mars, | Along the pods, astronauts asleep inside; "NEXT STOP: MARS" | A pod sealing: an air line releasing (131302) |
| 28.20 | burning a quarter of their normal energy. | A pod read-out: energy use falls from 100% to 25%; "¼ OF THE ENERGY" | Slow vital-sign beeps (243638) |
| 30.60 | So if you hate winter, ask yourself: | Back into the bedroom: the opening frame | Snoring across the loop |

## Sources to check before publishing

- **Black bears.** Tøien, Blake, Edgar, Grahn, Heller & Barnes (2011), "Hibernation in black bears: independence of metabolic suppression from body temperature", *Science* 331, 906–909.
  - "Heart rates were reduced from 55 to as few as 9 beats per minute, with profound sinus arrhythmia." The 9 is the lowest rate, between breaths; press coverage gives an average of about 14 in winter. The script says "as few as 9".
  - The bears breathed "only one to two times per minute". The script rounds this to "about once a minute".
  - Metabolism fell to about 25% of the basal rate, while body temperature dropped only a few degrees.
- **Seven months without eating, drinking or peeing.** North American Bear Center (bear.org): black bears in the north can stay in their dens for up to about seven months without eating, drinking, urinating or defecating.
- **The lemur.** Dausmann, Glos, Ganzhorn & Heldmaier (2004), "Hibernation in a tropical primate", *Nature* 429, 825–826. The fat-tailed dwarf lemur (*Cheirogaleus medius*) of western Madagascar hibernates for seven months in tree holes, living on fat stored in its tail. It was the first primate found to hibernate; other dwarf lemurs have been found to since, which is why the label says "first", not "only".
- **ESA.** European Space Agency, "Hibernate for a trip to Mars the bear way" and "Hibernating astronauts would need smaller spacecraft" (2019 study). ESA's target is a crew whose metabolism runs at 25% of normal (a 75% cut), modelled on bears; the study estimated it could cut the spacecraft's mass by about a third. This is a research target, not a tested system: the script says ESA "is studying" it.
- **On screen.**
  - The heart is a human heart model standing in for a bear's.
  - The bear model is a grizzly, darkened to stand in for a black bear.
  - The only free lemur scan is a ring-tailed lemur. Its banded tail is cut off and a thick, plain, furry tail is grown in code, since that's what makes the fat-tailed dwarf lemur different. It's a stand-in, not the real species.
  - The night forest sound was recorded in Mexico, not Madagascar.
  - The pods, the ship and the read-out are made for the video, not ESA designs.

## How it was made

The project is in `../remotion-cat-shorts/` (shared by the Remotion shorts). This short's code:
- `src/hi/Hibernate.jsx`: the bedroom and its calendar, the den and the posed bear, the heart and its ECG, the lemur's hollow and its grown tail, the ship and its pods, the overlays and the shots
- `src/n3/common.jsx`: helpers shared with shorts #43 and #45
- `audio/mix_n3.py`: the sound effects, music and voice mix for #43–#45 (the heartbeats are placed on the same beat times the heart animation uses)

The render engine, camera moves and labels are described in `../remotion-cat-shorts/README.md`.

## Assets and rights

- **3D models (CC BY 4.0, attribution required).** Put the credit line from `upload/UPLOAD.md` in the description. All downloaded through the Objaverse dataset (allenai/objaverse on Hugging Face).
  - "Messy Bed" by thethieme (Sketchfab). Changed: rescaled, a breathing duvet added.
  - "Grizzly Bear" by freddy1231 (Sketchfab). Changed: darkened, made matte, posed lying down.
  - "Human heart" by Freddan755 (Sketchfab). Changed: rescaled, animated to beat.
  - "Lemur" by Fundacja Collect (Sketchfab). Changed: the tail replaced with a thick, furry one.
  - "Hollowed Tree Trunk" by Terrie Simmons-Ehrhardt (Sketchfab). Changed: rescaled.
  - "Animated Astronaut Character in Space Suit Loop" by LasquetiSpice (Sketchfab). Changed: posed lying down.
- **Mars (CC0):** "Planet Mars - NASA Mars Landing 2021" by Thomas Flynn (Sketchfab), from NASA imagery.
- **HDRIs:** Poly Haven (CC0): hotel_room, snowy_forest_path_01, forest_cave, dikhololo_night, studio_small_08.
- **Textures:** ambientCG (CC0): WoodFloor051, Plaster001, Rock030, Ground037, Snow006, Bark007, Fabric061.
- **Voice:** Kokoro TTS (Apache-2.0), voice `am_fenrir` at speed 0.9, cut just before the repeated "What".
- **Sound effects:**
  - **Public domain, U.S. National Park Service:** Yellowstone grizzly bear vocalizations (nps.gov). Only the quiet huffs are used, low and filtered, as the bear's breaths.
  - **CC0, from Freesound:**
    - 432997 "Male Snore 1.wav" (mattyharm)
    - 457767 "turnPage.mp3" (partheeban), 393843 "Page_Turn.MP3" (envirOmaniac2)
    - 546871 "ATM INT Wind Howl Cold Winter 09 (stereo).wav" (Takkyi)
    - 580931 "cave dripping.mp3" (AKkingStudio)
    - 616836 "Heartbeat, male 42yrs old (2012).wav" (TRP): a real resting heartbeat
    - 243638 "Lifepak 12 touched.wav" (residentsparking): a real ECG monitor's beep
    - 417532 "Night valley jungle.wav" (aurelien.leveque): a night forest in Mexico
    - 524286 "Ambience: Deep Ventilation Hum" (Sheyvan)
    - 131302 "release_air_pffft.wav" (reg7783): an air line releasing
    - the swishes listed in `../why-cats-sleep-curled-up-like-a-donut/README.md`
  - **From BigSoundBank (Joseph Sardin):** room tone 2387.
- **Music:** synthesized in `../remotion-cat-shorts/audio/mix_n3.py` (16 bars, slow and sleepy).
- **Software:**
  - Remotion. Its license is free for individuals and companies of up to 3 people; larger companies need a Remotion company license.
  - three.js, @react-three/fiber, @react-three/drei, @react-three/postprocessing (MIT).
- **Caption font:** Nunito ExtraBold (SIL Open Font License).

## Rebuild

`./build.sh` (several hours of rendering on 4 CPU cores with software WebGL).
