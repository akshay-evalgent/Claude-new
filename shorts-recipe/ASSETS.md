# Free assets and tools for realistic 3D shorts

A working list of free libraries and Python/Node tools, by what they give a scene: blockout, models, colour, materials, low poly,
textures, sky, sun, moon and air. Everything here downloads without a login.

- **What "Checked" means:** each source's API or file pattern was called from a script while making shorts #46 and #47.
- **Licences:** licences are exact. CC BY needs a credit line in the video description; CC0 and public domain don't.
- **"Used":** these assets appear in #46 (Why Cats Attack Christmas Trees) or #47 (The Yule Cat).

## Sources at a glance

| Source | Licence | What | How to download (scripted) |
|---|---|---|---|
| Poly Haven | CC0 | HDRIs, PBR textures, scanned models (trees, furniture, props) | `api.polyhaven.com/assets?t=hdris\|textures\|models&c=<category>`, then `/files/<id>` for URLs. `tools/polyhaven_models.py`, `tools/polyhaven_textures.py` |
| ambientCG | CC0 | PBR texture sets (snow, wood, fabric, rock, planks, paving…), some HDRIs | Search: `ambientcg.com/api/v2/full_json?q=snow&type=Material`. Download: `ambientcg.com/get?file=<id>_2K-JPG.zip` |
| Sketchfab via the Objaverse mirror | per model: CC BY 4.0 or CC0 (check each) | about 800k models, including real scans | Search: `api.sketchfab.com/v3/search?type=models&q=…&downloadable=true&license=by` (no token). Download: `huggingface.co/datasets/allenai/objaverse/resolve/main/glbs/000-XXX/<uid>.glb`. `tools/sketchfab_find.py` does both. |
| Smithsonian 3D | CC0 (Open Access items) | museum scans | the `3d-api.si.edu` file URLs on each item page |
| NASA SVS CGI Moon Kit | NASA (credit requested) | Moon colour map and displacement (LRO), 1k–16k | `svs.gsfc.nasa.gov/api/4720` lists every file, e.g. `lroc_color_2k.jpg`, `ldem_3_8bit.jpg` |
| NASA SVS Deep Star Maps 2020 | NASA (credit requested) | Star fields and the Milky Way as equirectangular EXR, 4k–64k | `svs.gsfc.nasa.gov/api/4851` |
| HYG star catalogue v4.4 | CC BY-SA 4.0 | 119,614 real stars: position, magnitude, colour | `codeberg.org/astronexus/hyg/media/branch/main/data/hyg/CURRENT/hyg_v44.csv.gz` (`/media/`, not `/raw/`) |
| Freesound | CC0 / CC BY (per sound) | real recordings for sound effects | the search page works without a key; preview MP3s at `cdn.freesound.org/previews/…-hq.mp3`. `tools/freesound_find.py` |
| Kenney (via OpenGameArt) | CC0 | low-poly kits for blockouts | `opengameart.org/sites/default/files/kenney_*.zip`. kenney.nl itself refuses scripts. |
| Quaternius | CC0 | low-poly animals, nature, buildings | the site is reachable; downloads are Google Drive folders |
| Poly Pizza | mixed | low-poly | needs an API key, so it isn't scriptable |

## By what you need

### Blockout (rough shapes first, real assets later)
- **three.js primitives and `RoundedBoxGeometry`** (MIT, built in). Used for the presents, the folded clothes and the room walls; rounded edges catch light like real objects.
- **`ExtrudeGeometry` from a 2D `Shape` with holes.** Used for the turf-house gables with their window and door, and the sweater laid flat.
- **CSG** to cut doors and windows in solid walls: `three-bvh-csg` (MIT) or `manifold-3d` (npm) / `manifold3d` (pip, Apache-2.0).
- **Kenney / Quaternius (CC0)** low-poly kits for stand-ins while framing shots.

### Models
- **Poly Haven (CC0):**
  - Used: the fir sapling (#46's Christmas tree), `sofa_02`, `ArmChair_01`, `side_table_01`, `wicker_basket_01`, `spinning_wheel_01`, `vintage_oil_lamp`, `painted_wooden_cabinet`, `painted_wooden_bench`, `wooden_candlestick`, `street_lamp_01`.
  - Also there: `fir_tree_01`, `pine_tree_01`, rocks, moon rocks, many furniture pieces and `street_rat`.
- **Sketchfab via Objaverse (CC BY 4.0):**
  - Used: the rigged cat "Fripouille", a cat skull (RISD Nature Lab), "House Mouse" (jc.sekinger) and "Ball Of Yarn" (mikkoh).
  - Search tip: without `license=` many results are Sketchfab's own "Free Standard" licence, which is not CC.
  - Check a model's shape before using it. "Long White Cotton Socks" turned out to be shaped like human legs, so the socks were built instead.
- **Real scans worth knowing:**
  - Savn (Faroe Islands) turf-house scans, CC0, e.g. `6ef2e32060e14a9dad92a508b638a310`.
  - "Christmas Tree – Artec Leo Scan" (CC BY, 1M faces).
  - Smithsonian Open Access.
- **Not found free:** a realistic downloadable Icelandic turf house. It's built in code instead (`src/xm/iceland.js`).

### Colour (grading)
- **`tools/make_lut.py`** (colour-science, BSD-3). Builds a `.cube` 3D LUT from simple controls: white balance, split toning, saturation and contrast.
  ```bash
  python tools/make_lut.py moonlight.cube --temp -0.25 --shadows 0.92,0.98,1.1 --sat 0.85
  ```
- **Using the LUT:** postprocessing (Zlib) has `LUT3DEffect` + `LUTCubeLoader`; `ToneMappingEffect` offers AGX, NEUTRAL and ACES_FILMIC.
- **OpenColorIO** (pip, BSD-3) can bake a proper ACES view to `.cube` with `ociobakelut`.
- **Avoid the LUTs in three.js's `examples/luts/`.** They are © RocketStock/Presetpro and not openly licensed.
- **What these shorts do:** ACES filmic tone mapping, a little saturation and contrast, vignette and grain (`src/engine/Stage.jsx`), plus lighting colour: warm 2,000–2,700 K lamps against cool moonlight.

### Materials and textures
- **ambientCG (CC0):** Snow001–015, Ice, Planks, WoodFloor, WoodSiding, Fabric, Carpet, Bark, Rock, PavingStones, Moss, ChristmasTreeOrnament001–021.
  - Used: WoodFloor043, Plaster001, Fabric061, PavingStones138.
- **Poly Haven textures (CC0):** used `weathered_plank_siding`, `raw_plank_wall`, `old_planks_02`, `withered_grass`, `snow_02`, `knitted_fleece` and `mossy_stone_wall`.
- **Techniques from #46–#47:**
  - **Triplanar world-space materials** (`landMat` in `src/xm/iceland.js`) need no UVs. The surface's slope picks the material: snow where flat, grass where steep, stone near the ground.
  - **Alpha-cut foliage:** Poly Haven ships the needle cut-out as a separate alpha map. The glTF's JPG colour map has no alpha.
  - **Clear-coat physical materials** for glass baubles. **Sheen** for wool and velvet.
  - **Canvas-painted textures** for wrapping paper, a lopapeysa yoke and house facades, combined with a real knit normal map for relief.

### Low poly
- Kenney and Quaternius (CC0) for stylised or background pieces.
- For distant hills and mountains, a noise-displaced plane that rises with distance (`makeValley`). Fog hides the low detail far away.

### Sky
- **Real photographed skies (Poly Haven HDRIs, CC0):**
  - Used: `qwantani_moonrise_puresky` (a moonlit night with no ground, so 3D terrain can sit under it), `wooden_lounge` and `snowy_forest_path_01`.
  - Also good: `rogland_moonlit_night`, `kloppenheim_02_puresky`, `satara_night_no_lamps`, `moonless_golf`, `winter_evening`.
- **Real stars:** the NASA Deep Star Maps EXR as a background, or HYG points with real magnitudes (copyleft CC BY-SA).
- **Procedural:** three.js `Sky.js` (Preetham daylight), drei `<Sky>`/`<Stars>`, and an aurora curtain shader (`makeAurora`). Write your own: Shadertoy code defaults to a non-commercial licence.

### Sun and moon
- **`tools/sky.py`** (PyEphem, MIT) gives the sun and moon altitude/azimuth, phase and rise/set times for any place and time.
  ```bash
  python tools/sky.py 64.1466 -21.9426 '2026/12/24 21:00' 0
  ```
  For Reykjavík on Christmas Eve 2026 at 21:00 it gives a 99% full moon at 26° up in the east, a moon that never sets that day, and the sun 31° below the horizon (sunrise 11:22, sunset 15:32).
- **skyfield** (MIT, with JPL `de421.bsp`) and **astral** (Apache-2.0) agree with it.
- **Moon surface:** NASA's CGI Moon Kit maps on a sphere. Light it from the sun's real direction to get the right phase.

### Air (atmosphere, haze, particles)
- **Distance haze:** `FogExp2`, about 5e-6 per cm for a valley a few km deep.
- **Falling snow:** `makeSnow`, a pure function of time so every frame renders the same in parallel.
- **Smoke from vents:** `makeSmoke`. **Dust in a light beam:** additive points.
- **Bloom** for glowing windows and bulbs, plus additive halo sprites.
- **Heavier options** (untested under software WebGL): postprocessing `GodRaysEffect`, `three-good-godrays`, `three.quarks` particles, `@takram/three-atmosphere` / `three-clouds`, and `n8ao` ambient occlusion.

## Python tools in `tools/`

| Tool | What it does |
|---|---|
| `trends_related.py` | Google Trends related queries (rising and top) for seed terms, on YouTube Search or the web |
| `trends_compare.py` | up to five terms on one 0–100 scale over time: average, early vs late, peak |
| `sketchfab_find.py` | Sketchfab search filtered to CC BY / CC0, mapped to Objaverse download paths |
| `polyhaven_models.py`, `polyhaven_textures.py` | download Poly Haven models (glTF + textures) or texture sets at a resolution |
| `freesound_find.py` | find real recordings (CC0 / CC BY) by keyword, sorted by downloads |
| `sky.py` | real sun and moon positions, phase, rise and set |
| `make_lut.py` | a colour-grade `.cube` LUT |
| `voice.py`, `loop_align.py` | Kokoro voiceover; word timings via Whisper, the loop point, the trimmed `vo.wav`, `words.json` and `captions.ass` with the share prompt |
| `captions.py`, `check_short.py` | captions in the reference style; score a short against the reference numbers |

Mesh helpers worth installing: `trimesh` (inspect and repair), `fast-simplification` / `pyfqmr` (decimate scans), and `@gltf-transform/cli` (`optimize --simplify --texture-size 2048`). `pymeshlab` and `bpy` are GPL: fine as tools, but don't bundle them.
