# EP02: Publishing pack

## Title (recommended)
**GTA 6 in Minecraft** (18 characters)

It's the exact phrase people are searching for right now: GTA 6 launched on 19 Nov 2026. Add the channel's signature emoji once it's chosen; the style bible §9.1 says don't use 💀.

### Alternates
| Title | Chars | Why |
|---|---|---|
| GTA 6 in Minecraft | 18 | Recommended. The search term, nothing else. |
| I Built GTA 6 in Minecraft | 26 | "I built" framing, the classic Minecraft-video hook. |
| GTA 6 in Minecraft Runs at 3 FPS | 32 | Rides the real 30 FPS discourse. Strong for comments. |
| Our Pets Played GTA 6 (in Minecraft) | 36 | Uses the recurring cast and series continuity. |

## Thumbnail
`thumbnail.jpg` (1280×720), built from `thumbnail.json`:

```bash
node render.cjs ep02-gta --compose ../episodes/ep02-gta/thumbnail.json --name thumb_crazy
```

- Text: **WANTED!!**, plus five big wanted stars. Our own star design, not a copy of any game's UI.
- The pink getaway car airborne over the sunset, with Greg at the wheel, Duchess holding the Golden Cookie and Lou in his bucket.
- Rex in his police cap, shocked, in the foreground; Pico squawking.

## Description

> GTA 6 is finally out… but we can't afford it. So Ava built her own: GRAND BLOCK AUTO 6, in Minecraft! 🚗⭐
> A golden-cookie heist, a 2 MPH police chase, a game that runs at 3 FPS, and a goat who should NOT be driving.
>
> Would you play GTA 6 in Minecraft? Comment below!
>
> Next episode: GTA 7 in Minecraft (coming 2039).
>
> This is a fan parody and is not affiliated with, endorsed by, or connected to Rockstar Games or Take-Two Interactive. Grand Theft Auto and GTA are trademarks of Take-Two Interactive.
> Not an official Minecraft product. Not approved by or associated with Mojang or Microsoft.

**Tags:** gta 6, gta 6 minecraft, minecraft gta, minecraft animation, gta 6 parody, minecraft funny, minecraft pets, grand theft auto 6

---

## Vertical Short (≈59 s, 1080×1920)
Cut from the episode with `short.json` and rendered natively in portrait. It is not a crop of the 16:9 master. Build it with:

```bash
cd minecraft-channel/animatic
./short.sh ep02-gta ../episodes/ep02-gta/short.json
```

- **Edit:** the 2 MPH chase hook → "we have four emeralds" → Greg eats the car three times → 3 FPS lag → "Greg, take the wheel" → ramp jump in slow motion → MISSION FAILED → "Five stars."
- **Hook title** for the first 3 s: GTA 6 / IN MINECRAFT. Captions sit at 70% of the height and the HUD is moved inward, both clear of the Shorts UI (top bar, right-hand buttons, bottom title).
- **Audio:** the episode's voice and effects, cut to the edit, under a continuous music bed so the music isn't chopped at every cut. Mixed to −14 LUFS.

**Short title:** GTA 6 in Minecraft runs at 3 FPS 😭 (swap in the channel's signature emoji)
**Short description:** Full episode on the channel! #gta6 #minecraft #shorts
