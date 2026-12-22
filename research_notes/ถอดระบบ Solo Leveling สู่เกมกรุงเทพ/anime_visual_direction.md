# Anime visual direction → dark look for our own game (added after the user asked for a darker tone)

Scope: how the anime's visuals were *made* and *lit* (technique only). Nothing here is a design to copy; our creatures, characters and shots are original.

## What the sources say (paraphrased)
- Named characters are hand-drawn; crowds and other characters use 3D for range and efficiency. The shadow army was first planned in 2D, then moved to 3D after many tests and composited in. — Producer Atsushi Kaneko, VFX Voice, 20 May 2025: https://vfxvoice.com/?p=13145822
- The hero's action is staged in steps: clumsy at first, more dynamic as he grows stronger. — Kaneko, same VFX Voice piece.
- Blows were deliberately allowed to have visible consequences, within broadcast limits. — Producer Sota Furuhashi, same VFX Voice piece.
- Many action decisions came from key animators improvising during storyboard/animation, not only from the directors. — Kaneko, same piece.
- In city fights the background can be part of the action: thrown, broken, smashed into characters. — Action director Yoshihiro Kanno, Cartoon Brew, 31 Jul 2024: https://cartoonbrew.com/anime/from-light-novel-to-anime-sensation-solo-leveling-producer-and-action-director-discuss-the-breakout-hit-242140.html
- For the final moments of one key duel the team switched to a white-on-black drawing style; the animator controlled line, background and colour of the whole shot. Live-action fight footage was studied for the hero's style. — Kanno, same Cartoon Brew piece.
- One fight was done as a single 26-second cut instead of several. Background orcs reuse one CG model with varied markings and colours, rendered to look 2D. — Storyboard artist Takayuki Kikuchi / CG director Toshitaka Morioka via Anime Corner, 27 Mar 2025: https://animecorner.me/how-the-solo-leveling-anime-was-made-behind-the-scenes-at-a-1-pictures-ahead-of-the-season-2-finale/
- Reviewers describe a rich palette with a lot of deep blue (https://animerants.net/2025/05/16/solo-leveling-season-1-review-basic-yet-bold/) and blue-toned dungeon lighting with hard-contrast staging (https://www.chapterbrief.net/blog/solo-leveling-anime-review — a small review blog, low confidence).
- Not found: any interview with the art director, colour designer or compositing director about the darkness/lighting itself.

## Readability rules for dark cel-shaded games
- Artist-controlled rim light so silhouettes read whatever the key light does; sharp cel bands for characters, softer ramps for backgrounds; backgrounds kept low-contrast so enemies are the high-contrast elements; small dangerous enemies get a bold accent on their key feature. — https://unity.com/blog/half-past-yellow-creating-enemy-visuals-tempest-tower
- Outline thicker than interior lines; silhouettes that show the role from shape alone (collar, coat length, asymmetry); restrained environment palette with saturated colour only at focal points; oversized props in boss arenas for scale. — https://80.lv/articles/interview-castlevania-belmont-s-curse-built-its-2d-look-with-layers-of-3d-depth
- A few saturated accents can carry a whole dark cast and help tell characters apart in a chaotic fight. — https://creativebloq.com/features/arkherons-art-director-explains-why-making-a-beautiful-game-is-sometimes-about-knowing-what-to-leave-out
- Bosses: bolder outline, stronger colour, more contrast, more scale. — https://news.xbox.com/en-us/?p=207668

## Design decisions for our game (ours, not from the sources)
1. Night is the default. Each gate has ONE key light colour; everything else falls to near-black.
2. Enemies are dark-bodied (roughly 8–35 % value) with one saturated glow accent and glowing eyes; rim light is always on.
3. Finishing blows and ultimates cut to a "shadow-theatre frame" for ~0.3 s: figures become flat pierced-hide silhouettes on a glowing cloth screen in the owner's aura colour.
4. Hit-stop, sparks and ink-like splashes instead of gore; breakable props so the arena takes part in the fight.
5. Combat grows with level: more hits, longer trails, bigger finishers.
6. Shadow crowds are instanced 3D with varied size, tint and timing so repetition is hidden.
7. The camera does not cut during fights; big moments are one continuous move.
