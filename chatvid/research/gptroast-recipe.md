# GPTRoast teardown: what works in our niche (Dec 16, 2026)

Channel: youtube.com/@GPTRoast, 8.25K subscribers. AI chat skits, mostly 2–9 minute long-form videos.
Source: the public channel page (titles, views, lengths) and thumbnails. Watch pages hit YouTube's bot check,
so scripts were not read. The beats below are inferred from titles and thumbnails.

## Their numbers

| Views | Length | Title |
|---|---|---|
| 1.7M | 8:32 | I Told ChatGPT I'm an AI... It Added Me to a Group Chat 💀 |
| 787K | 3:51 | I Banned ChatGPT From Using the Letter E… |
| 680K | 3:09 | I Gave ChatGPT 3 Lives and Banned the Letter A... |
| 211K | 5:18 | I Trolled 3 AIs Until Google Joined… |
| 83K (2 days) | 8:12 | I Teamed Up With Grok to Sneak Back Into the AI Group Chat… |
| 63K | 3:45 | Trying to Break ChatGPT With One Banned Word... |
| 27K | 2:44 | I Banned a New Letter Every Time ChatGPT Messed Up… |
| 24K | 3:01 | I Gave ChatGPT 3 Wishes and It Regretted Everything... |
| 2K–10K | 2–4 min | dumb questions, Simon Says, roast cities, Temu ChatGPT, "MadGPT", emoji roast |

Their emoji-roast video got 9.9K views. Our emoji-only video has 30K, so emoji is our edge. Their constraint
format (banned letter, 3 lives) is theirs; combining the two is our angle.

## The two formats that pop

1. **A constraint game with visible stakes.**
   - The constraint is a banned letter, a banned word, or "only say yes".
   - The stake is 3 lives (❤️❤️❤️), or "the video ends".
   - The AI opens cocky ("Easy peasy…", "Too simple…", "Very easy…") and the rule then breaks it.
   - The irony is the thumbnail: the user states the rule, the AI says it's easy.
   - Runs 3–4 minutes.
2. **A multi-AI group chat with soap-opera drama.**
   - ChatGPT, Gemini, Grok, Claude and "Google" are characters, and the user sneaks in pretending to be an AI.
   - Has relationships (Gemini as "dad", partners, "HE'S NEW").
   - Sequels chain off the hit (group chat → trolled 3 AIs → sneak back in with Grok).
   - Runs 5–9 minutes.

## Titles

- First person, cause → consequence, and they end on "…" (a cliffhanger): "I Banned ChatGPT From Using the Letter E…"
- Name the rule and the stakes in the title: "3 Lives", "Banned the Letter A", "If ChatGPT Says Anything But Yes, the Video Ends…"
- 💀 or 😭 at most once, and only on the strongest ones.
- Short: 6–10 words. No "(It Went Wrong)" bracket; the "…" does that job.

## Thumbnails

- 2–3 chat bubbles and nothing else. The user bubble holds the rule; the AI bubble holds the cocky reply or a one-word punch.
- One keyword in the accent colour ("E", "3 Lives", "Google", "TRUMP").
- Hearts ❤️❤️❤️ shown when lives are the stake.
- Two looks: dark neon for group chats, and cream with black and orange for constraint games. We keep our dark neon brand.

## How we apply it (Bot Bothered)

- Engine: `hud: {"lives": 3}` plus `"lives": n` on an exchange shows hearts that break when a life is lost.
- Every emoji-only episode opens with the AI breaking the rule on its first reply ("Easy peasy… 😎"), so a life is lost at 0:20.
- Spread the life losses: one early, one at about 75%, and the last at the finale.
- Done: "I Gave ChatGPT 3 Lives to Explain Movies in Emojis…" and "If ChatGPT Uses One Word, Christmas Is Cancelled…"

## Next ideas in this shape

1. I Banned ChatGPT From Using Emojis… (the reverse of our hit; every emoji costs a life)
2. If ChatGPT Says "Sorry", the Video Ends…
3. I Gave ChatGPT 3 Lives and Banned the Word "I"…
4. I Told ChatGPT and Gemini to Talk Only in Emojis… (a 2-AI chat; needs multi-AI support in the engine)
5. I Snuck Into the AI Group Chat as a Toaster… (group-chat format plus our toaster hit; needs a group-chat engine)
6. ChatGPT Has 3 Lives to Explain the Internet to My Grandma…

## Similar channels, Dec 24, 2026 (views at the time)

| Channel | Recent hits | Pattern |
|---|---|---|
| Vlad Does Nothing | Secret Voice Chat… Then I Coughed (1M), …But I Wasn't the Only Human (729K), …So Did ChatGPT (350K) | Pretend to be an AI, then a human slip gives you away |
| It's Volto | AI's Secret Language (1M), "How to Delete Google"… Google Texted Me (525K), Someone Sneezed in the AI Group Chat (55K in 1 day) | Secret AI world, plus a body slip |
| Kravexa | Pretended to Be a Baby… Secret Group (450K), Pretended to Be Siri… They Fought Over Me (348K) | Pretend to be X, and the AIs compete over you |
| Explore With Zach | Pretended to Be the Terminator in an AI Interview (713K), Dune Sandworm in AI Therapy (419K) | Pretend to be a pop-culture character in an AI appointment |
| Novic | ChatGPT Accidentally Called Gemini "Babe" (290K) | AI shipping and romance |
| Quibbot | Banned 5 AIs From Saying "Christmas"… Then My Mom Yelled It (119K) | Banned word plus a real-world interruption |
| GPTRoast | Group chat (2.3M); now running Christmas and admin-fight videos | Group-chat drama sequels |

Takeaways:
- Human slips are the engine: a cough, a sneeze, "I'm not a robot", being thirsty, cold hands, Mom calling.
- Pair them with a timely backdrop: Christmas, Dune, a big AI update.

Our episodes using this:
- ai-group-chat-toaster
- chatgpt-controls-computer
- ai-worm-ban-dune
- ai-secret-santa
