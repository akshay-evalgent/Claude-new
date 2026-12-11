# Why Reindeer Eyes Turn Blue in Winter 🦌💙

A 36.3-second vertical short (16 shots), made with **Remotion + React Three Fiber**. It rides the pre-Christmas rise in reindeer
searches. In the US, "Santa reindeer" has more search volume than last week's cat-and-tree topic, Rudolph video searches are up
1,600% on YouTube, and "reindeer antlers" went from 0 to 14 (relative index) in three months.

- **The Arctic, built in code:**
  - **The land.** A snowy valley under a real photographed sky (Poly Haven, CC0): a moonlit night, and a golden sunset for summer.
  - **The snow.** It has a cold blue tint in winter. In summer the same land turns to tundra grass and stone.
  - **The night.** An aurora and falling snow.
- **A herd of 11 reindeer.** They use a low-poly but realistic reindeer model (CC BY 4.0). Its antlers are split off in code, so one of them can fall into the snow. Each deer's eyes shine blue or gold in the light (eyeshine).
- **A wolf and a sleigh.** A white wolf (CC BY 4.0), and Santa's sleigh (CC BY 4.0) with a team of reindeer under the moon.
- **The eye, built in code (`src/xm/eye.js`):**
  - **The macro eye.** It has an iris with fibres, a horizontal pupil, a wet cornea, lashes and fur round it. The glow in the pupil is the tapetum's colour, gold in summer and blue in winter.
  - **A cut-away of the eye.** It shows the lens, the retina and the mirror behind it (the tapetum lucidum). Rays of light pass through the retina, bounce off the mirror and go back through it.
  - **The squeeze.** Pressure arrows push on the mirror, and its reflection shifts from gold to deep blue.
- **Ultraviolet view:** the picture switches to a UV look. Snow glows lavender and the white wolf turns dark against it.
- **Camera:** a new move about every 2 seconds, with motion blur, depth of field, bloom, filmic tone mapping and grain.

It follows the playbook's engagement section:

- **Hook.** Frame one shows a reindeer herd at night with their eyes shining blue. The first words: "Santa's reindeer have blue eyes".
- **Seamless loop.** The script ends "…And remember:", and the video restarts on "Santa's reindeer have blue eyes…". The last shot pulls back to the opening frame, and the music is exactly 16 bars.
- **Share prompt on screen** in the last quarter: "Send this to someone who loves Christmas" (27.5–31.1 s). It fades out before the last shot.
- **Comment trigger** in the pinned comment (see `upload/UPLOAD.md`).

**Every sound effect is a real recording of the thing it stands for:**

- an Arctic wind
- a real reindeer herd (a round-up in Lapland, recorded by YLE)
- a wolf howling
- an antler landing (a horn dropped, muffled for snow), with a heavy step in snow
- a real reindeer sledge passing with its bell ringing (YLE)
- a real swish on each fast camera move

Only the music (A major: pads, pizzicato, celesta) is synthesized.

## Files

- `output/why-reindeer-eyes-turn-blue.mp4`: upload this one (1080×1920, 30 fps, captions and share prompt burned in)
- `output/why-reindeer-eyes-turn-blue-no-captions.mp4`: the same video with no captions
- `output/mix_master.wav`: the mastered audio track
- `captions.ass` (burned in), `captions.srt` (for YouTube), `words.json` (word timings), `script.txt`, `build.sh`
- `upload/`: title, description, thumbnails, pinned comment and settings

## Script (105 words, 36 s of voice)

> Santa's reindeer have blue eyes, but only in winter. At the back of a reindeer's eye is a mirror that bounces light back through the retina. In summer, it shines gold. But in the long Arctic night, scientists think pressure builds inside the eye and squeezes that mirror until it reflects deep blue, making the eye far more sensitive in the dark. They even see ultraviolet light, so a white wolf looks dark against glowing snow. And here's the twist: big males drop their antlers by December, but pregnant females keep theirs until spring. So the reindeer pulling the sleigh are probably girls. And remember:

## Shots

| Time | Line | Picture | Real sound |
|---|---|---|---|
| 0.00 | Santa's reindeer have blue eyes, | A herd in the snow at night, eyes shining blue | Arctic wind (117136), the herd (250314) |
| 1.76 | but only in winter. | Crash zoom into one eye, glowing blue; "WINTER" | Wind, far off |
| 3.40 | At the back of a reindeer's eye is a mirror | The cut-away: lens, retina and the mirror behind; "A MIRROR", "RETINA" | |
| 5.70 | that bounces light back through the retina. | Rays pass through the retina, bounce off the mirror and come back | |
| 7.98 | In summer, it shines gold. | Golden tundra at sunset; "SUMMER" | A softer wind |
| 9.00 | | The eye, its glow gold | |
| 10.14 | But in the long Arctic night, | Dark snow under the aurora; "WEEKS WITHOUT SUNRISE" | The herd, wind |
| 11.90 | scientists think pressure builds inside the eye | The cut-away, arrows pressing in; "PRESSURE BUILDS" | |
| 14.40 | and squeezes that mirror until it reflects deep blue, | Close on the mirror: it squeezes and its reflection turns from gold to blue; "IT REFLECTS DEEP BLUE" | |
| 16.92 | making the eye far more sensitive in the dark. | The blue eye; "MORE SENSITIVE IN THE DARK" | |
| 18.60 | | The night herd, seen brighter | The herd |
| 20.34 | They even see ultraviolet light, | The view switches to UV: the snow glows lavender; "ULTRAVIOLET" | Wind |
| 22.16 | so a white wolf looks dark against glowing snow. | A white wolf on the snow, "WHAT WE SEE"; then in UV, dark against the glow, "WHAT A REINDEER SEES" | A wolf howling (398430) |
| 25.58 | And here's the twist: big males drop their antlers by December, | A big male; an antler drops into the snow; "MALES: GONE BY DECEMBER" | A horn dropped, muffled (264205), a step in snow (543385) |
| 28.80 | but pregnant females keep theirs until spring. | A female with her antlers; "FEMALES: KEEP THEM UNTIL SPRING" | |
| 32.38 | So the reindeer pulling the sleigh are probably girls. | The sleigh team crosses the snow under the moon; "PROBABLY GIRLS" | A reindeer sledge and its bell (334694) |
| 35.38 | And remember: | Back to the opening frame | The herd |

## Sources to check before publishing

- **Gold in summer, blue in winter.** Stokkan et al. (2013), "Shifting mirrors: adaptive changes in retinal reflections to winter darkness in Arctic reindeer", *Proc. R. Soc. B* 280 (PubMed 24174115).
  - The tapetum lucidum of Arctic reindeer reflects gold in summer and deep blue in winter.
  - The blue winter tapetum scatters more light, and the retina's sensitivity to light is markedly higher in winter.
- **The pressure.** The same paper proposes that the pupils stay dilated through the dark winter. That blocks the eye's fluid drainage, the pressure rises, and the tapetum's collagen fibres pack closer together, so they reflect shorter (bluer) wavelengths. This is the authors' explanation, not a direct measurement, so the script says "scientists think".
- **Ultraviolet.** Hogg et al. (2011), "Arctic reindeer extend their visual range into the ultraviolet", *J. Exp. Biol.* 214.
  - Reindeer see UV.
  - Snow reflects UV strongly, while fur absorbs it, so a white wolf stands out dark against the snow in UV.
  - The paper also suggests lichen (their food) shows up the same way. That point is disputed, so it's left out.
- **Antlers.**
  - Alaska Department of Fish and Game (caribou, the same species): bulls shed their antlers after the autumn rut, in early winter, while pregnant cows keep theirs until they calve in spring.
  - Snopes ("Reindeer Games", snopes.com/fact-check/reindeer-games) reaches the same conclusion about Santa's team. A caveat often raised: castrated males, which are common as sled reindeer, also keep their antlers longer.
  - So "probably girls" is an inference from the usual pictures of Santa's team (and a well-known Christmas joke), not a fact about any real sleigh. The script says "probably".
- **On screen.**
  - The macro eye and the cut-away are illustrations built in code, not scans of a reindeer eye.
  - The UV view is an artist's rendering of what UV-reflective snow and UV-absorbing fur would look like, not a UV photograph.
  - The reindeer model is low-poly; it's shown mostly at a distance or in silhouette.

## How it was made

The project is in `../remotion-cat-shorts/` (shared by the Remotion shorts). This short's code:

- `src/rd/Reindeer.jsx`: the Arctic scenes (winter, summer, night, UV), the herd, the antler drop, the wolf, the sleigh team, and the shots.
  - **The antlers:** the reindeer model is one mesh. It is split into connected parts when it loads, and the parts high up on the head become the antlers.
- `src/xm/eye.js`: the macro eye and the cut-away (rays, pressure arrows, and the mirror's colour shifting from gold to blue).
- `src/xm/iceland.js`: the snowy valley, the land material and the aurora (shared with #47).
- `audio/mix_xmas.py`: sound effects, music and voice.

The voice is Kokoro (am_fenrir, 0.9× speed). Captions come from faster-whisper word timings.

## Rights and credits

- **3D models (CC BY 4.0, Sketchfab, via the Objaverse mirror):**
  - "3December 8: Reindeer" by Glifo (antlers split off in code)
  - "Italian White Wolf" by sdpm (whitened in a shader)
  - "Santa Claus's Sleigh" by unleasharun
- **Skies and textures:** Poly Haven (qwantani moonrise and sunset skies, studio light) and ambientCG (CC0).
- **Sounds:** Freesound.
  - **CC BY 4.0:** YleArkisto ("Lapland, reindeer round-up"; "Reindeer with a sledge, sleigh-bell").
  - **CC0:** cobratronik (Arctic wind), NaturesTemper (wolf howl), kessir (horn dropped), alexo400 (steps in snow), and the swishes by zapsplat, Sadiquecat, Dalesome, vmgraw and saturdaysoundguy.
- The music, the eye and the scenes are made for this video.

The CC BY credit line is in the description (`upload/UPLOAD.md`); keep it.
