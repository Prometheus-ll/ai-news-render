# Motion library

Scene types and primitives for the HTML engine (`engine.html`). Everything is a pure function of time `t`
(no CSS transitions, no timers, no state between frames), so renders are deterministic.

## Style rules (from the channel's reference prompts)
- One idea per shot, lots of empty space, one accent colour (the theme's `--acc2`), one clean sans, tight tracking.
- Springs, never bouncy easing: a tiny overshoot at most. Use `spr()` / `trk()`.
- A cursor drives every UI change (real click, press-scale), content swaps with a short blur (`blurTo`).
- **Banned:** shockwave / ripple rings, particle bursts, RGB split, camera shake, lens flares, neon glows, grid floors,
  flashing backgrounds, bouncy easing, placeholder cards.
- **No full stops in on-screen text** (`nofs()` in the engine, `_nofs()` in the sanitizers).
- Real footage only: never fake clips. (The wall-of-clips / 3D carousel / phone-mockup ideas need your own vertical clips, so they are not built.)

## Primitives
| name | what |
|---|---|
| `spr(t,t0,z,w)` | closed-form damped-spring step response started at `t0` (z < 1) |
| `trk(t,keys,z,w)` | value that changes target many times = sum of one spring per change |
| `blurTo(el,a)` | opacity + blur swap for content that changes inside a morphing container |
| `slotAl(t,a,b)` | fade in at `a`, out at `b` for a content slot |
| `shapePath(s,R)` | radius-lerp morph between circle, squircle, triangle, star (`s` = 0..3) |
| `setSmear(el,k,sx,sy)` | directional motion blur (SVG feGaussianBlur with separate x / y deviation), so blur follows the direction of a move |
| `expo(t,t0,k)` | exponential approach: a move enters already moving and loses a fixed share of the remaining distance per second |
| transition `panel` | accent panel sweeps across the frame; the scene hard-cuts under it |

## Scene types
| type | fields | what it shows |
|---|---|---|
| `morph` | label, result | ONE pill: button -> loader -> check -> result, a cursor clicks it |
| `shapes` | items (2-4) | ONE shape morphs through the concepts, with a motion trail and a label that blur-swaps |
| `bars` | value, label, series (5-8) | counter + bars that grow on springs, a trend line that draws itself, a tooltip |
| `kinetic` | words (2-4) | each word lands on its own beat, hard cuts between light / dark / accent frames |
| `command` | query, results (3), toast | command palette: types, list filters, Enter, a toast confirms |
| `tabs` | items (3), pick, detail | liquid indicator: the leading edge rides a faster spring than the trailing edge |
| `prompt` | prompt, reply, hi | frosted-glass prompt box springs out and types, whip-tilt up with vertical smear, the answer page scrolls in from low and blurred with one bold key phrase |
| `stack` | items [{title, tag}] (2-3) | stacked cards with giant frosted-glass titles cut off by the card edge, blur-in with stagger |
| `connect` | sources (3), hub, targets (2) | clay tiles flow into one hub, which feeds two destinations |
| `tasks` | title, tasks (3-4) | chat answer turns into jobs; each gets a progress bar and a tick |
| `network` | items (5-8), hub, from, to | separate apps drift apart, then pull into a ring around one hub (Isolated -> Connected) |
| `strikehook` | lines (2-3), then (2), pill, tiles | OPENING: apps field, last old word struck out, new words replace it |
| `funnel` | title, sub, bar, names (4-5) | app tiles rise, fly into an ask bar that glows |
| `chatdemo` | app, prompt, results (1-2) | prompt types, dots, result cards arrive with a tick |
| `countchips` | number, suffix, label, chips (2-4), foot | number counts up, partner chips pop in |
| `plug` | title, left, right, badge, definition, steps | two boxes joined by a standard, packets cross, three steps |
| `dashboard` | name, sub, meters (2-3), tabs, on | account card with filling meters and a switch |
| `shift` | title, before (3-4), ask, done | old steps struck out one by one, one-step way lights up |
| `poll` | question, yes, no, prompt, pill | closing yes/no question with breathing buttons |
| `orbit` | icon, items (4) | four squares spin in around the product, lock into a cross, then slide into a labelled row |
| `wordmark` | name | end card: the word arrives zoom-smeared (18 scaled copies) and settles on black (manual use; not offered to Gemini) |
| `mark` | name | identity reveal: rings draw themselves, brand mark lands, wordmark tightens in (manual use; not offered to Gemini) |

Gemini can choose `morph shapes bars kinetic command tabs prompt stack orbit` in both styles (`rich`: each type once, with the kicker chip;
`focus`: at most 3 motion scenes per video). Each has a sanitizer in `pipeline/run_pipeline.py` (`_san_*`) that clamps lengths,
strips trailing full stops and pads missing items, so a sloppy script can never break a render.

## Explainer structure
The angle "problem, solution, 3 steps, proof" is available to Gemini: problem (`say`), what it does (`say`/`name`), how it works in 3 steps (`phases` or `stack`), one proof point (`stat`/`bars`), name at the end (`end`).
The channel's loop rule still applies in `focus` style: the last line echoes the first.

## Not built yet
Dot-field wave (`field`), steps/editor/pivot/branch/fanout scenes from the earlier explainer files, and anything that needs the user's own footage.

## Sound (render/soundtrack.py)
Every video gets a synthesized music bed and scene sound effects, mixed under the voice. Nothing is downloaded or sampled, so there is no licence to check.
- **Music:** soft pad, pluck arpeggio, sub bass and a gentle kick/hat. Tempo (96-120 BPM), key and chord loop are picked from the script text, so videos do not all sound the same.
- **Sound effects:** a whoosh peaking on every scene cut, plus clicks, chimes, typing ticks and thumps timed to each motion scene's own animation events (the formulas mirror `engine.html`).
- **Mix:** the music ducks under the voice (about 16-19 dB below it while speaking, rising in the pauses), effects stay clear, final loudness -14 LUFS with true peak under -1.5 dBFS.
- **Safety:** any failure falls back to the plain voice track. Set the environment variable `MUSIC=0` to turn the whole thing off. Temporary audio goes to a temp folder that is deleted after the render.

## Explainer engine (paper.html) - free tutorial videos
Canvas engine in the AI Quantum brand look (Poppins, theme colours, dark/light alternation, glass cards, brand caption pill).
Scenes: hook (chip wall), meet (name card), grid, path, example, step (numbered, terminal + alts/tree/move/output), stats, cta (search + Star click).
Selected with `"engine":"paper"` in the manifest. Script prompt, validation and manifest builder: `pipeline/explainer.py`. Sound effects: `paper_sfx` in `render/soundtrack.py`.
Commands must come from the repo README (validated).

## Motion craft rules (from HyperFrames, Apache 2.0)
Applied engine-wide in engine.html: arrivals use a long-tailed expo ease with no overshoot; fast moves carry a soft blur that peaks at the fastest frame;
scene changes are a blur swap on one stage (no crossfades); exits are shorter than entrances; titles land and stay still.
Removed: screen shake, tilt on slam words, floating loops, creeping scale, drifting particles, caption overshoot.

## HyperFrames scenes (render/hf_scenes.py)
The hook (slam) and the key-fact scene (bignumber) are drawn by HyperFrames (HTML + GSAP, Apache 2.0) when Node 22 is available; the engine adds the brand bar and captions on top.
Any failure falls back to the normal engine scene. Switch off with HYPERFRAMES=0. Test workflow: "HyperFrames scene test" (manual, output on branch lab-output).

## Custom scene studio (`pipeline/custom_motion.py`)
Per video, Gemini writes 2 (env `CUSTOM_SCENES`, max 3) brand-new scenes. Each one is rendered and checked like a person would: empty, nothing animates, still moving after p=.55,
text cut off / under 30px / overlapping / low contrast, then a Gemini vision pass looks at the settled frame. Failures go back with the exact problems (3 tries);
a scene that never passes is dropped and the library scene stays. Passing scenes are saved to `state/scene_library` (newest 40) and shown to Gemini as quality examples next time.

## Broadcast package layer (style refresh, from lemo-opuscar "Broadcast News Package")
Applied to every video, in the channel's own colours: slanted channel plate (top-left) that stays on screen, story progress bar (one segment per scene), mono source line with a gold edge, category kicker as a skewed yellow tab, and a vertical **band wipe** between scenes (accent bar + ink line + gold edge) replacing the old fades. Code: CSS block "broadcast package layer", `TRANS='band'` branch in `seek()`, `#bandw`, `#tickbar`.

### Broadcast package, part 2
- **Headline strap** (`#strap`): paper bar above the captions, words flip per scene; text auto-derived by `strapText()` (strap > value+label > headline > title > text > lines[0] > label > kicker). Hidden on hook/cta/rundown scenes.
- **Verdict stamp**: optional `stamp` on any scene (one per video), lands at 62% of the scene.
- **`flip` scene**: split-flap board, old value flips to new (`old`,`new`,`title`,`note`).
- **`rundown` scene**: auto-inserted before the CTA when a video has 4+ story scenes; lists strap headlines and ticks them off.
- Sound: plate slam at 0, flip clicks, stamp thump, rundown ticks (`render/soundtrack.py`).

### `appwalk` (living screencast, GitHub repo videos)
Pixel mascot inside a redrawn dark GitHub page (real owner/name/stars from `manifest.repo`): drops in, walks the file rows, cursor clicks Code, then the install command types in a terminal; mascot jumps onto the terminal, stomps Enter, confetti. Gemini fields: `cmd` (exact README command), `files`, `result`. Repo prompt now prefers it once per repo video.

### `board` (Briefing Board) and `casefile` (Visual Investigation), news videos
- `board`: grid board, 3 pinned paper cards (main actor + two sides), arrows draw between them, "VS"-style link, optional 2-3 step day timeline. Fields: `cards[3]{tag,title,text}`, `link`, `events[{day,label}]`.
- `casefile`: cork board with 3 pinned polaroids (real open-licence Wikimedia photo when `photo_name` resolves, else silhouette), red strings, sticky notes, slow camera push. Fields: `people[3]{name,role,photo_name}`, `notes[3]`. Photo credits shown along the bottom.
