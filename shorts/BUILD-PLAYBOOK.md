# "How to build…" 2.5D explainers: analysis and playbook

## Reference analysis: Ether3d (@ethers-3d), 31.7K subs, 39 Shorts

| Views | Video |
|---|---|
| 1.6M | how to make a Nepa hut |
| 1.5M | Building a Japanese garden |
| 1.0M | How to build a Bedouin tent |
| 455K | How to build a trullo |
| 296K | How to build an underground city |
| 26K | How the romans got water (your reference) |

History-story and trivia Shorts ("He escaped an island…", "20 seconds can get you fired in Japan") stall around 30K. Blender physics tests stall under 10K. **The money is the "How to build [traditional thing]" series.**

### Measured on the four videos (transcribed and frame-analysed)

- **Length:** 70–78 seconds, 1080×1920, 30fps. Far longer than our 32s split-screens, and it works because the story never pauses.
- **Narration:** about 250 words, 3.3–3.6 words per second, starting at 0.00s with no silent intro. One calm narrator throughout.
- **Captions:** one word at a time, heavy white sans with a thick black outline, centred just below middle.
- **Cuts:** almost none. The Japanese garden has 1 hard cut, the aqueduct 0, the Nepa hut 3 (all in the last 15s). It's **one continuous camera** moving around **one set that keeps growing**.
- **Camera:** slow orbits, push-ins on the character for jokes, crane-ups for reveals, low angles for drama (the flood under the stilts), and close-ups when a term is named. The newly named part glows yellow when its name is spoken ("This is thatch", "This is a tread wheel").
- **2.5D look:** a 3D world with nice lighting, time-of-day changes (night with fireflies, rain, sunset, monsoon), weather effects and water. Characters are flat 2D cartoon cutouts (round egg heads, big simple eyes) facing the camera. Animals and gags are cutouts too (snake, rats, chicken). Stats appear on in-world wooden signs ("84% FEWER", "91 cm").
- **Why the 1.6M beat the 26K:** the Nepa hut stays on one contained set with the character always in frame and escalating danger (snake → flood → mosquito → rats). The aqueduct flies across a whole valley with fast blurry drone moves and a tiny character. Contained set plus a character in frame wins.

### The script formula

1. **Hook, the naive version in one line:** "If you're lost in the jungle, lay some bamboo on the ground, and you have a bed!"
2. **The escalation chain, 7–10 rounds:** "**But** [problem]. **So you** [fix]." Each fix creates the next problem. Use concrete, funny problems (a snake in bed, goats eating the grass, the wind knocking it flat).
3. **Name it:** "**This is** [term]." 4–6 times, with the part glowing on screen.
4. **One or two hard numbers** a viewer can repeat: "84% fewer mosquitoes", "one sandal every kilometer", "2 million deer".
5. **The twist:** "**And that [odd thing] is not a mistake.**" A feature that looks like a flaw (holes in the roof, stones sticking out).
6. **Close:** "Add [2–3 small details], and **congratulations! You have built a [thing].**"

Always second person ("you"), present tense, short sentences, no dates in the hook.

## Our series: "How to build…" (2.5D, Three.js)

Engine: `src/build/`.
- **Sprites:** flat cartoon cutouts drawn in code (our own character "Nuka", plus a husky and wooden signs) that always face the camera.
- **Episode:** a 3D set, a timeline driven by the narration's word timings, a continuous camera that arrives on each line, captions one word at a time with keywords in yellow, and glowing highlights on named parts.
- **Voice:** Piper neural TTS, `en_US-ryan-high`, generated offline. `scripts/build/align.py` gets word timings with Whisper.

### BUILD-01: How to build an igloo ✅ (`releases/build01/`)

The full script is in `scripts/build/igloo.txt`. The chain: a hole in the snow → the wind blows snow in and it's minus forty (Celsius = Fahrenheit) → cut blocks → only storm-packed snow works (soft crumbles, old shatters) → a circle falls in → a spiral holds itself up → **key block** → wind through the gaps, chinked with snow → snow is mostly trapped air → cold rushes in when you crawl in → the door is dug lower than the floor (**cold trap**) → a seal-fat lamp glazes the walls → a raised bench, because warm air rises → −40 outside, above freezing inside → **"that hole in the roof is not a mistake"** → a window of clear ice and caribou furs → congratulations.

### BUILD-02 script: How to make ice in the desert (yakhchal)

> If you live in the Persian desert and you want ice in July, you're out of luck. Unless you make it in January.
> So on a clear winter night, you pour water into a shallow pool. The water loses its heat to the open sky, and it freezes, even when the air is above freezing.
> But the morning sun melts it. So you build a tall wall on the south side of the pool. Now it stays in the shade all day.
> But by spring, your ice is gone. So you cut it into blocks and drag them down into a deep pit.
> But the desert sun still cooks the pit. So you build a giant dome over it, as tall as a five-story building. Hot air rises out the top, and the cold air stays down with the ice.
> But normal mud cracks in the heat. So you mix sand, clay, lime, ash, goat hair, and egg whites. This is sarooj. It's two meters thick at the bottom, and water can't get through it.
> But where do you even get water in a desert? From a tunnel that carries snowmelt from the mountains, underground, for miles. This is a qanat.
> And that ditch around the ice is not a mistake. Melted ice runs into it, and the cold night freezes it again.
> Pack straw between the blocks, make frozen noodles in July, and congratulations! You have built a yakhchal.

**Set:** a desert at night, a pool and its wall, then the dome rising block by block over the pit, with a cutaway showing the cold air pooling.

### BUILD-03 script: How to build a city on water (Venice)

> If invaders are chasing you, run into the lagoon and hide on a muddy island. Now you're safe!
> But the mud can't hold up a house. So you hammer wooden poles down through the mud, until they hit hard clay. These are piles.
> But wood rots, right? Not down there. In the mud there's no oxygen, so the wood slowly turns almost as hard as stone.
> But one pole can't hold a church. So you pack them tight, like the bristles of a hairbrush. One church in Venice stands on over a million of them.
> Now lay oak planks across the tops, and a band of white stone that water can't soak into. This is Istrian stone. Then build your brick walls on top.
> But your island is getting crowded. So you build on the next island, and the next. A hundred and eighteen of them.
> But there's no room left for roads. So the water between the islands becomes your street. These are canals.
> And those wooden poles sticking out of the water are not a mistake. They're parking spots for boats.
> Add four hundred bridges, a gondola, and congratulations! You have built Venice.

**Set:** the lagoon, with an underwater cutaway of the piles (the "hairbrush" shot), then the city growing island by island at golden hour.

### More topics that fit the formula

Mongolian ger · Dutch windmill and polder · Inca rope bridge (Q'eswachaka) · Maasai manyatta · Hobbit-style earth-sheltered house · Chinese tulou · Viking longhouse · Egyptian shaduf · Inca terraces · Cappadocia cave homes.
