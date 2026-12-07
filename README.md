# video-effects-claude

Open-source video effects for talking-head videos, driven from Claude Code with `/effects`.
Effects follow your face and can sit behind your head (person cut-out via MediaPipe, face tracking via YuNet).
**108 effects**, built in 11 batches of about 10. MIT licensed (see `LICENSE`).

## Setup
```bash
bash scripts/setup.sh            # needs ffmpeg; creates .venv with Python 3.10+
.venv/bin/python scripts/fx.py --list
.venv/bin/python scripts/fx.py rack-focus in.mp4 out.mp4 --start 2 --end 5
.venv/bin/python scripts/fx.py --plan plan.json in.mp4 out.mp4      # several effects
.venv/bin/python scripts/fx.py --plan plan.json in.mp4 check.png --still 3.5   # fast check frame
```

## Progress: 108 / 108 (all batches built and smoke-tested)
| Batch | Theme | Effects | Status |
|---|---|---|---|
| 1 | Camera & Look | `shake` `whip-pan` `rack-focus` `film-grain` `vhs` `light-leak` `glitch-slice` `duotone` `color-pop` `letterbox` | done, smoke-tested |
| 2 | Text & Typography | `word-slam` `kinetic-words` `lower-third` `typewriter` `outline-word` `marquee` `stacked-words` `highlight-marker` `sticky-note` `glitch-title` | done, smoke-tested |
| 3 | UI Mockups | `notification-banner` `chat-bubbles` `like-burst` `progress-bar` `search-box` `dynamic-island` `rating-stars` `subscribe-button` `alert-dialog` `audio-player` | done, smoke-tested |
| 4 | Shapes & Backgrounds | `gradient-backdrop` `retro-grid` `floating-blobs` `halo-ring` `iris-reveal` `ripple-rings` `polka-dots` `sunburst` `memphis-shapes` `aurora` | done, smoke-tested |
| 5 | Transitions & Cuts | `flash-cut` `zoom-through` `spin-wipe` `slide-push` `circle-wipe` `shutter` `glitch-cut` `pixelate-dissolve` `panel-wipe` `film-burn` | done, smoke-tested |
| 6 | Cinematic Grades & Light | `teal-orange` `bleach-bypass` `golden-hour` `neon-night` `dream-glow` `anamorphic-flare` `halation` `day-for-night` `rim-light` `god-rays` | done, smoke-tested |
| 7 | Stickers & Emoji Reactions | `emoji-reaction` `reaction-rain` `speech-bubble` `thought-cloud` `circle-callout` `arrow-point` `underline-scribble` `sparkles` `exclaim-pop` `sticker-pack` | done, smoke-tested |
| 8 | Data & Infographics | `count-up` `bar-chart` `donut-chart` `line-graph` `percent-ring` `stat-cards` `timeline-steps` `leaderboard` `versus` `growth-arrow` | done, smoke-tested |
| 9 | Hand-Drawn & Doodles | `doodle-border` `pencil-sketch` `cartoon-ink` `paper-cutout` `scribble-fill` `head-doodles` `chalkboard` `notebook` `line-boil` `comic-halftone` | done, smoke-tested |
| 10 | Social Platform Moments | `profile-follow` `story-ring` `live-badge` `action-column` `duet-frame` `comment-pile` `hashtag-chips` `double-tap` `poll-sticker` `music-tag` | done, smoke-tested |
| 11 | Finishing Touches | `film-leader` `rec-overlay` `viewfinder` `timecode-glitch` `vignette-pulse` `beat-zoom` `title-card` `end-screen` | done, smoke-tested |

Data effects (batch 8) take your real numbers: `to` (`"12.4K"`, `"+248%"`), `values` (`"30|55|90"`), `text` (labels with `|`, or `value::label` for cards). They sit above your head when there is room, otherwise along the bottom.

Stickers (batch 7) are drawn in code, so no emoji font is needed. Pick one with `"emoji": "fire"` (smile laugh wow cool love fire heart star bolt check hundred).

Transitions (batch 5) cover or transform the frame at the *middle* of their window: put the window around your cut point (about 0.5 to 1 s) and the cut hides at the peak.

## Adding an effect
Drop a function in a new `effects/batchNN_*.py` file: `@effect('name', 'description')`, `def fx(c, e): ...`
(see `scripts/core.py` for the context `c` and helpers). Then run
`python tests/smoke.py effects/batchNN_*.py clip.mp4 outdir` to render a contact sheet.

## Credits
Face tracking: OpenCV YuNet (MIT). Person cut-out: MediaPipe Selfie Segmenter (Apache 2.0). Fonts keep their own licences in `fonts/`.
