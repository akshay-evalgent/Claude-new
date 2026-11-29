# Why Cats Make That Face At Your Shoes 👟🐈

A 32-second vertical short (18 shots), made with **Remotion + React Three Fiber**:

- **A real cat's 3D model, rigged** ("Fripouille", CC BY 4.0). I gave it the flehmen face:
  - a jaw (the file had none): the lower-jaw vertices are re-weighted to a new hinged bone, and the mouth is cut open along the lip line
  - a mouth inside: the inside of the body is shaded as a dark red mouth (so the open jaw, corners included, shows a mouth, not the inside of the fur texture), with a tongue and small teeth
  - an upper lip that curls, and eyes that narrow
- **A pair of sneakers scanned by the Smithsonian** (CC0, Open Access; National Museum of African American History and Culture).
- **A real cat skull**, a museum specimen scanned by the RISD Nature Lab (CC BY 4.0). It's shown solid for the roof of the mouth and as an x-ray for the "second nose": the vomeronasal organ glows inside, and the scent is pumped up the ducts behind the front teeth.
- **A tiger:** the same rig scaled up and repainted with a shader-drawn coat (deep orange, a white chest and muzzle, stripes that taper down the flanks), on a South African pan at golden hour.
- **Real places from Poly Haven HDRIs** (CC0): an entrance hall, a sunny street in Palermo, the Aarfontein pan. Textures from ambientCG (CC0): dark wood floor, a doormat, paving stones, newsprint.
- **Camera:** a new move about every 2 seconds, fast in and settling (crash zooms, swinging orbits, whip pans). Each frame averages several sub-frames inside the shutter, so fast moves get real motion blur. Also depth of field, bloom, filmic tone mapping and grain (`@react-three/postprocessing`).

It follows the playbook's engagement section:

- **Hook.** Frame one: the cat pulls the face, open-mouthed and squinting, with the sneakers in the foreground. The caption reads "That face your cat makes".
- **Seamless loop.** The script ends on a word that the first line completes: "…so don't be offended by → that face your cat makes after smelling your shoes." The last shot lands on exactly the frame the video opens on. The music is exactly 16 bars.
- **Share prompt on screen** in the last quarter: "Send this to someone whose cat makes this face". It fades out before the final shot, so the loop frame stays clean.
- **Comment trigger** in the pinned comment: "Be honest: what did your cat smell right before the face?" (see `upload/UPLOAD.md`).

**Every sound effect is a real recording** (CC0):
- sneakers dropped on a wooden floor
- a cat sniffing, and breathing through its open mouth
- a real tiger growling
- a street by day
- newspaper pages
- a real swish on every fast camera move

Only the music is synthesized.

## Files

- `output/why-cats-make-that-face-at-your-shoes.mp4`: upload this one (1080×1920, 30 fps, captions and share prompt burned in)
- `output/why-cats-make-that-face-at-your-shoes-no-captions.mp4`: the same video with no captions
- `output/mix_master.wav`: the mastered audio track
- `upload/`: title, description, thumbnails, SRT captions, pinned comment and settings

## Script (95 words, 182 wpm, 32.1 s of voice)

> That face your cat makes after smelling your shoes isn't disgust. It's tasting the smell. Behind its front teeth are two tiny openings. They lead to a second nose, hidden in the roof of the mouth: the vomeronasal organ. So the cat opens its mouth, curls its lip, and pumps the scent up into it. It's called the flehmen response, and tigers do it too. That second nose reads chemical messages, like which cats have been around. To your cat, your shoes are a newspaper of everywhere you walked today. So don't be offended by

## Shots

| Time | Line | Picture | Real sound |
|---|---|---|---|
| 0.00 | That face your cat makes after smelling | The face: mouth open, lip curled, eyes narrowed; the sneakers in front | Room tone (BSB 2387) |
| 2.05 | your shoes isn't disgust. | The cat sniffs inside a sneaker, then pulls back into the face; "DISGUST?" | Sneakers dropped (Freesound 429129), sniffing (848385) |
| 3.80 | It's tasting the smell. | Scent drifting from the shoe into its open mouth | Sniffing |
| 5.70 | Behind its front teeth | A real cat skull from below, flying in toward the palate | — |
| 7.20 | are two tiny openings. | The two openings behind the incisors glow; "2 TINY OPENINGS" | — |
| 8.75 | They lead to a second nose, | The skull turns to x-ray: ducts lead up from the openings | — |
| 10.45 | hidden in the roof of the mouth: | Orbiting the glowing organ above the palate | — |
| 12.10 | the vomeronasal organ. | "VOMERONASAL ORGAN: the second nose" | — |
| 13.80 | So the cat opens its mouth, | Back on the cat: the jaw drops | Breathing through the mouth (801960) |
| 15.35 | curls its lip, | Closer: the upper lip lifts, the eyes narrow | — |
| 16.40 | and pumps the scent up into it. | X-ray: scent pumped up the ducts into the organ | A sniff drawn in |
| 18.30 | It's called the flehmen response, | The face in profile; "FLEHMEN RESPONSE" | Breathing |
| 19.80 | and tigers do it too. | A tiger lifts its head and pulls the same face | A real tiger growling (439280) |
| 21.90 | That second nose reads chemical messages, | X-ray: messages light up; "NEIGHBOR'S CAT", "STRAY TOMCAT", "NEW CAT IN TOWN" | — |
| 24.35 | like which cats have been around. | The sneakers on a street, glowing paw prints of three cats around them | A street (261473) |
| 26.05 | To your cat, your shoes are a newspaper | Newspaper pages ("THE DAILY SNIFF") swirl round the shoes | Newspaper (471903) |
| 28.50 | of everywhere you walked today. | The sneakers on the cobbles, scent rising off them | Street |
| 30.85 | So don't be offended by | Back to the face (the loop) | Sniffing |

## Sources to check before publishing

- **The flehmen response.** Cats, big cats, horses, goats and many other mammals curl the upper lip and open the mouth to draw scent molecules to the vomeronasal (Jacobson's) organ. Standard ethology; see Bradshaw, *Cat Sense* (2013).
- **Two openings behind the front teeth.** In cats the nasopalatine (incisive) ducts open on the incisive papilla, just behind the upper incisors. They connect the mouth to the vomeronasal organ and the nose.
- **"In the roof of the mouth".** The vomeronasal organ is a pair of small tubes at the base of the nasal septum, just above the hard palate. "Roof of the mouth" is the usual simplification.
- **Chemical messages.** It mainly detects pheromones and other non-volatile chemical signals from other animals. Cats show flehmen most often at urine marks of other cats. "Which cats have been around" and "a newspaper" are simplifications. The headlines on screen are jokes, not data.
- **The skull.** The glowing tubes are drawn in where the organ and ducts sit. They're an illustration, not part of the scan.

## How it was made

The project is in `../remotion-cat-shorts/` (shared by the three Remotion cat shorts). This short's code is `src/fx/Flehmen.jsx`:

- `src/kit/face.js`: the jaw, mouth cut, mouth parts, lip and squint added to the rigged cat. `setFace(cat, { open, curl, squint })` drives them.
- `src/kit/tiger.js`: paints the tiger coat in the shader from each vertex's rest position and normal: orange on the back, white on the chest, belly and muzzle, stripes thick at the spine and tapering down the flanks, rings on the legs, thin lines on the head.
- `src/engine/*`: the render engine, camera moves, particles and labels (see `../remotion-cat-shorts/README.md`).

## Assets and rights

- **3D models (CC BY 4.0, attribution required).** Put the credit line from `upload/UPLOAD.md` in the description.
  - "3d modelling my cat: Fripouille" by guillaume bolis (sketchfab.com/guillaume.bolis.neko). Changed: refitted, re-rigged, jaw and lip added, recoloured as a tiger.
  - "Domestic Cat skull" by RISD Nature Lab (sketchfab.com/RISDNaturelab)
  - Downloaded through the Objaverse dataset (allenai/objaverse on Hugging Face).
- **Sneakers:** "Pair of blue sneakers worn by Wellington Webb while campaigning", Smithsonian National Museum of African American History and Culture (2014.46.5ab), 3D model released CC0 through Smithsonian Open Access.
- **HDRIs:** Poly Haven (CC0): entrance_hall, palermo_sidewalk, aarfontein_pan.
- **Textures:** ambientCG (CC0): WoodFloor043, Carpet012, PavingStones138, Paper005.
- **Voice:** Kokoro TTS (Apache-2.0), voice `am_fenrir` at speed 0.9, cut just before the repeated "That".
- **Sound effects:** all CC0 (public domain, no credit required).
  - **From Freesound:**
    - 429129 "Tennis Shoes Drop Footwear" (leonelmail)
    - 848385 "Adult Cat Sniffing" (RavenWolfProds)
    - 801960 "Elderly female cat breathing" (Sadiquecat)
    - 439280 "Angry tiger.wav" (schots, a tiger in a zoo)
    - 261473 "street_ambience_day_2.wav" (ivolipa)
    - 471903 "Paper Rustling 1 (Newspaper)" (Sheyvan)
    - the swishes listed in `../why-cats-sleep-curled-up-like-a-donut/README.md`
  - **From BigSoundBank (Joseph Sardin):** room tone 2387.
- **Music:** synthesized in `../remotion-cat-shorts/audio/mix_cats3.py` (16 bars).
- **Software:**
  - Remotion. Its license is free for individuals and companies of up to 3 people; larger companies need a Remotion company license.
  - three.js, @react-three/fiber, @react-three/drei, @react-three/postprocessing (MIT).
- **Caption font:** Nunito ExtraBold (SIL Open Font License).

## Rebuild

`./build.sh` (about 3 hours of rendering on 4 CPU cores with software WebGL).
