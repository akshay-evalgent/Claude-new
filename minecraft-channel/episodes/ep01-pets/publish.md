# EP01: Publishing pack

## Title (recommended)
**I Can Only Adopt ONE Pet…** (25 characters)

Add the channel's signature emoji at the end once it's chosen. The style bible §9.1 says don't use 💀.

### Alternates
| Title | Chars | Why |
|---|---|---|
| I Can Only Adopt ONE Pet… | 25 | Recommended. Personal stakes, and short enough to read in full on phones. |
| 5 Pets Fight to Get Adopted | 27 | States the premise and the "competition" plainly. |
| Only ONE Pet Gets Adopted… | 26 | Same hook told from the pets' side; good for A/B testing. |
| Would You Rather: Pets Edition | 30 | Series title, for when it becomes a recurring format. |

## Thumbnail
`thumbnail.jpg` (1280×720). Built from `thumbnail.json` with:

```bash
node render.cjs ep01-pets --compose ../episodes/ep01-pets/thumbnail.json --name thumb_crazy
```

- Text: **PICK ME!!** (2 words). It doesn't repeat the title.
- Rex big and pleading. Greg mid-explosion on an impact burst, with scoreboard blocks flying. Duchess smug, Pico squawking.
- A red arrow and circle on **Lou**, the small one in the bucket, who actually wins. The curiosity hook pays off honestly.
- Checked at 168×94 (phone feed size): text, circle and characters still read.

## Description

> Ava can only adopt ONE pet. Five pets enter a game show to win her over… and it gets chaotic. 🐶🐱🦜🐐
>
> Who would YOU pick? Comment below!
>
> Next episode: The Pets Meet Mom.
>
> Not an official Minecraft product. Not approved by or associated with Mojang or Microsoft.

**Tags:** minecraft animation, minecraft pets, minecraft story, would you rather, minecraft funny, pet adoption, minecraft dog, minecraft goat

---

## Vertical Short (≈58 s, 1080×1920)
Cut from the episode with `short.json` and rendered natively in portrait. Build it with:

```bash
cd minecraft-channel/animatic
./short.sh ep01-pets ../episodes/ep01-pets/short.json
```

- **Edit:** "I can only adopt ONE of you" → Rex: "ONE?!" → quick pet intros → Rex gives his food, Duchess swipes her bowl, Greg eats the card → the "lava" was wool → "Why do you want a home?" Snacks! Servants! Baaa. → Lou: "…so I'm not… alone." → "I choose… Lou… and Rex, and Pico, and… fine, Duchess" → the stray is Greg → Mom: "I SAID ONE!"
- **Hook title** for the first 3 s: ONLY ONE PET / GETS ADOPTED.
- Captions and HUD use the Shorts-safe layout. Voice and effects are cut to the edit under a continuous music bed, with music dropping out for Lou's line, as in the episode.

**Short title:** She could only adopt ONE pet… (add the channel's signature emoji)
**Short description:** Full episode on the channel! #minecraft #pets #shorts
