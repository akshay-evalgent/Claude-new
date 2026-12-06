# @RoH_1-4 ("Revision of History & Art"): Shorts analysis (first pass, Dec 2026)

**Data:** 359 Shorts. 94 have 100k+ views, and together those 94 have 71.5M views.
**Method:** video metadata plus YouTube's thumbnail frames. The videos themselves are blocked by YouTube's bot check, so audio, length and cut pace still need the downloaded files.

## Format families (by title), ranked

| Family | Videos | Median views | Hits (100k+) | Biggest |
|---|---|---|---|---|
| A. "How [culture] depicted X vs how medieval Europe depicted it" | 98 | 101k | 49 (50%) | 7.4M (lion) |
| D. Then vs now / before and after / generations | 14 | 182k | 9 (64%) | 2.3M (Japanese fashion) |
| E. Lists ("most powerful man of each century") | 5 | 217k | 3 | 483k |
| B. Reel vs real (movies or Disney vs history) | 23 | 39k | 6 | 8.3M (Cleopatra) |
| C. A story behind one painting (text story) | 145 | 25k | 16 | 3.0M (Common Ground) |
| F. Other (facts, artists, mixed) | 74 | 37k | 11 | 3.4M (paintings that look modern) |

**What this means:**
- **A and D are reliable:** half or more of these clear 100k.
- **B and C are lottery tickets:** low medians but the biggest single hits. They only work when the subject is famous: Cleopatra, Mughal queens and Disney's Jasmine work; Medusa and Baldwin flop.
- **A's flops are obscure animals:** crab, octopus and wyvern stay under 3k. Lion, whale, elephant, dog and cat (animals everyone knows) hit.

## Visual recipe (from the frames)
- **Images:** a slideshow of still images (paintings, film stills, photos, reconstructions). There is no footage.
- **Layout:**
  - The image sits in a middle band, about 4:5, with black bars above and below.
  - A small `@RoH_1-4` watermark sits under the image.
- **Captions:** small white text in the centre of the image, usually 1 to 2 lines, for example "How ancient China depicted lions vs", then "How medieval Europe depicted them". Each image is labelled with its place or year ("Medieval China", "1948").
- **Structure:**
  - The setup line runs over 2 to 4 beautiful or accurate images.
  - The payoff is the last image: the ugly medieval one, the real face, or the "after" photo.
  - The ending is a punchline or reveal, and that drives replays and comments.
- **Text stories (C):** the same layout over one painting, with the story told in captions line by line.

## Measured from the 14 downloaded Shorts
- **Length:** 13.5 to 24.5 s (the Cleopatra video is 17.0 s), except the 48.8 s royal-family video.
- **Cuts:** hard cuts at a fixed beat interval, the same all the way through. There are no transitions and no zoom.

  | Video | Seconds per image |
  |---|---|
  | Cleopatra | 1.48 |
  | Mughal queens | 1.0 |
  | Lion | 1.5 |
  | Japanese fashion | 0.73 |
  | Famous people in their 20s | 2.5 |
  | Painting stories | 3.0 to 3.5 |

- **Frame:**
  - 1080x1920 on black.
  - Each image runs the full 1080 width at its own shape (heights 1000 to 1630), centred.
  - A small handle sits below the image.
- **Captions:**
  - One small caption (about 54 px, white, a semi-bold sans-serif with a soft shadow), the same over a whole group of images.
  - It sits in the black above the image, or over the top of the image when the image is tall.
  - Example: "How Cleopatra is presented in the movies vs", then "Cleopatra, according to forensic artists."
- **Movie vs real structure:**
  - Group 1 is about 6 glamorous "movie" images (about 55% of the run time).
  - Group 2 is about 5 to 8 "real" images and ends the video; the replay loops back to the glamour.
  - The flop (Medusa, 4k views) had the same structure. What it lacked was a famous human subject, and its movie stills were dark and low-resolution.
- **Audio:** music only, with no voiceover:
  - Cleopatra: "Bloody Mary" (a trending sped-up version).
  - Arabian princess: "Arabian Nights" (a song that fits the theme).
  - Mughal queens: an instrumental.
  - Loudness ranges from -8.5 to -14 LUFS.
- **Honesty note:** several of Cleopatra's "movie" images are AI-generated glamour shots, not film stills. Ours will be real film stills, each labelled with the actor and film.

## Our version
Renderer: `shorts/reelreal/reelreal.py`.
- **Same as the reference:** the layout, the group caption, and hard cuts on the beat.
- **Additions:**
  - A small label on every image (the actor and film, or the source and date).
  - Real portraits from public-domain museum images (credits in each description).
  - A royalty-free 117.5 BPM bed (`tvn/music_tvn.py`), with a cut every 3 beats (1.532 s).
- **A silent version too:** a trending sound can be added in the YouTube app.
