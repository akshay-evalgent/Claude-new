# The Yule Cat (Jólakötturinn) 🐈‍⬛🎄

A 34.5-second vertical short (15 shots), made with **Remotion + React Three Fiber**. It rides a seasonal Google Trends rise: in the
90 days to 11 Dec 2026, US YouTube searches for "yule cat" went from 0 to 18 (relative index), and "yule cat story" was a **Breakout** search.

- **An Icelandic farm at night:**
  - **Turf houses built in code.** Each has a painted plank gable front (Poly Haven planks, CC0) with a red door and a lit window. Behind it, a turf body is shaded by its own shape: snow where it is flat, withered grass on the steep sides, stone at the foot.
  - **The valley:** snow, and mountains that rise with distance into the haze.
  - **The sky:** a real photographed moonlit night (Poly Haven, CC0), an aurora to the north, falling snow and smoke from the roof vents.
- **The Yule Cat:** the rigged real cat (CC BY 4.0), repainted near-black, with glowing eyes and slit pupils, scaled up 26 times to about 8 m. It looms over the farm, plants a paw in the snow, prowls past on a real gait and bends its head to a house with its jaws open. At the window it shows only its face (clipped at the wall so nothing pokes into the room).
- **Inside a turf house (a baðstofa):** a plank-panelled room, box beds with wool blankets, a spinning wheel, an oil lamp, a painted cabinet, a bench and a candlestick (Poly Haven, CC0).
  - **The wool:** balls of yarn (CC BY 4.0) recoloured to natural cream, grey and brown wool.
  - **The clothes:** a lopapeysa (the patterned Icelandic sweater) laid flat on a bed, and hand-knitted socks with striped cuffs, built in code with Poly Haven's knit texture.
- **A real house mouse** (CC BY 4.0) on moonlit snow, while a giant paw goes past it.
- **Reykjavík's Yule Cat:** a light sculpture of 6,500 bulbs, about 5 m tall, sampled from the surface of a cat with an arched back. It stands in a snowy square with street lamps (Poly Haven, CC0) and colourful houses.
- **Camera:** a new move about every 2 seconds, with motion blur, depth of field, bloom, filmic tone mapping and grain.

It follows the playbook's engagement section:

- **Hook.** Frame one shows lit turf houses on a snowy night, with a giant black cat with glowing eyes beside them. The first words: "In Iceland, there's a giant cat".
- **Seamless loop.** The script ends "…So make sure everyone gets new socks, because", and the video restarts on "In Iceland, there's a giant cat…". The last shot whips back to the opening frame, and the music is exactly 16 bars.
- **Share prompt on screen** in the last quarter: "Send this to someone who still needs new socks" (25.9–29.6 s). It fades out before the last shot.
- **Comment trigger** in the pinned comment (see `upload/UPLOAD.md`).

**Every sound effect is a real recording of the thing it stands for:**

- Arctic wind, and wind recorded in Iceland
- heavy footsteps in snow and a real cat growling, both slowed and darkened for something enormous
- an old door creaking, a candle blown out as the window goes dark
- a real mouse squeaking
- knitting needles and a stove fire inside
- children on a Reykjavík street (Sjafnargata) for the square
- a real swish on each fast camera move

Only the music (a slow D-minor folk feel: pads, pizzicato, celesta) is synthesized.

## Files

- `output/the-yule-cat.mp4`: upload this one (1080×1920, 30 fps, captions and share prompt burned in)
- `output/the-yule-cat-no-captions.mp4`: the same video with no captions
- `output/mix_master.wav`: the mastered audio track
- `captions.ass` (burned in), `captions.srt` (for YouTube), `words.json` (word timings), `script.txt`, `build.sh`
- `upload/`: title, description, thumbnails, pinned comment and settings

## Script (105 words, 34.5 s of voice)

> In Iceland, there's a giant cat, and every Christmas it hunts people. It's the Yule Cat. Legend says it prowls the snow on Christmas Eve, peeking into windows to see who got new clothes. Anyone who didn't gets eaten. One poem even says it hunted people, not mice. But it may have started as a farm trick: every autumn, families had to turn the wool into clothes before Christmas. Those who finished got something new to wear. The lazy ones got the cat. Today Reykjavik puts up a five meter Yule Cat lit with sixty-five hundred lights. So make sure everyone gets new socks, because

## Shots

| Time | Line | Picture | Real sound |
|---|---|---|---|
| 0.00 | In Iceland, there's a giant cat, | Low among the turf houses, tilting up to the giant cat beside them, eyes glowing | Arctic wind (117136), wind in Iceland (448196) |
| 1.94 | and every Christmas it hunts people. | A giant paw comes down in the snow in front of the houses; snow bursts | A heavy step in snow, slowed (543385) |
| 4.18 | It's the Yule Cat. | Under its face, the aurora behind; "JÓLAKÖTTURINN", "THE YULE CAT" | A cat growling, slowed (437971) |
| 5.72 | Legend says it prowls the snow on Christmas Eve, | It walks past the farm, tracked from the side; "24 DECEMBER" | Its footfalls (543385) |
| 8.96 | peeking into windows to see who got new clothes. | Inside: lamp light, a small window; the cat's face arrives at the glass, eyes glowing | A door creak (219499), a stove fire (532191), muffled wind |
| 12.14 | Anyone who didn't gets eaten. | Outside: it bends its head to a house, jaws open; the window goes dark | A growl, a candle blown out (242867) |
| 13.98 | One poem even says it hunted people, not mice. | A mouse on the snow; a giant paw goes right past it; "1932 POEM", "it hunted people, not mice" | A real mouse squeaking (463789), wind |
| 17.36 | But it may have started as a farm trick: | The lamp-lit room, the spinning wheel; "A FARM TRICK?" | Stove fire, room tone (BSB 2387) |
| 19.34 | every autumn, families had to turn the wool | A basket of wool; "AUTUMN WOOL" | |
| 21.30 | into clothes before Christmas. | Knitting needles in a ball of yarn; "→ CLOTHES BEFORE CHRISTMAS" | Knitting needles (505487) |
| 23.56 | Those who finished got something new to wear. | A new lopapeysa and socks on a bed; "✓ NEW CLOTHES" | |
| 25.90 | The lazy ones got the cat. | The window, close: the glowing eyes | A growl, slowed |
| 27.64 | Today Reykjavik puts up a five meter Yule Cat | A snowy square at night; the light sculpture; "REYKJAVÍK", "every December since 2018" | A Reykjavík street (121762) |
| 30.00 | lit with sixty-five hundred lights. | Closer, round the sculpture; "5 M TALL · 6,500 LIGHTS" | |
| 32.44 | So make sure everyone gets new socks, because | Wool socks drying on a line by the window; then a whip back outside to the opening frame | Muffled wind |

## Sources to check before publishing

- **The legend.** Wikipedia, "Yule cat":
  - The cat is "huge, vicious" and lurks in the snowy countryside at Christmas, eating people who get no new clothing before Christmas Eve. In some versions it eats only their food.
  - The first definite mention is Jón Árnason's *Íslenzkar þjóðsögur og æfintýri* (1862).
  - The cat was used as a threat and incentive for farm workers to finish processing the autumn wool before Christmas: those who did got new clothes. Scholars disagree about where the story comes from, so the script says it "may have started as a farm trick".
- **The poem.** Jóhannes úr Kötlum, "Jólakötturinn", in *Jólin koma* (1932). The line "Allir vissu', að hann veiddi menn en vildi ekki mýs" says everyone knew it hunted people but wouldn't touch mice. The City of Reykjavík says the poem describes the cat as enormous. The glowing eyes are from modern depictions; I couldn't check the poem's own wording on them.
- **Peeking into windows.** This is a common part of modern retellings (the cat checks windows to see who got new clothes), so the script says "Legend says". Its size isn't given in numbers anywhere: "giant" is the legend's word, and 8 m is our picture of it.
- **Reykjavík.** City of Reykjavík, "The Yule Cat": "about 5 meters tall, 6 meters wide, and illuminated with 6,500 LED lights", first installed on Lækjartorg in 2018. It's lit each year in mid-November.
- **On screen.**
  - The light sculpture is our own, made from 6,500 points on a 3D cat. It shows the size and the number of lights, not the real installation's exact shape.
  - The square and its houses are made for the video, not a model of Lækjartorg.
  - The turf farm is built in the style of the old turf houses (torfbæir), not a copy of a real one.
  - The moonlit sky is a real photograph, but not of Iceland. On Christmas Eve 2026 the real moon over Reykjavík is full and never sets (computed with PyEphem; see `../../tools/sky.py`).

## How it was made

The project is in `../remotion-cat-shorts/` (shared by the Remotion shorts). This short's code:

- `src/yc/Yule.jsx`: the farm, the giant cat's poses and placement, the turf house interior (baðstofa) with its wool, sweater and socks, the Reykjavík square, and the shots.
- `src/xm/iceland.js`: the turf houses, the valley, the aurora, the vent smoke, and the 6,500-bulb light sculpture.
  - **The turf material:** snow, grass and stone sampled triplanar in world space, chosen by how steep the surface is.
  - **The light sculpture:** points on the skinned cat, taken after it is posed.
- `src/xm/deco.js`: the falling snow (shared with #46).
- `audio/mix_xmas.py`: sound effects, music and voice for #46 and #47.
