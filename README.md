# video-effects-claude

Open-source video effects for talking-head videos, driven from Claude Code with `/effects`.
Effects follow your face and can sit behind your head (person cut-out via MediaPipe, face tracking via YuNet).
Target: **108 effects**, built 10 at a time. MIT licensed (see `LICENSE`).

## Setup
```bash
bash scripts/setup.sh            # needs ffmpeg; creates .venv with Python 3.10+
.venv/bin/python scripts/fx.py --list
.venv/bin/python scripts/fx.py rack-focus in.mp4 out.mp4 --start 2 --end 5
.venv/bin/python scripts/fx.py --plan plan.json in.mp4 out.mp4      # several effects
.venv/bin/python scripts/fx.py --plan plan.json in.mp4 check.png --still 3.5   # fast check frame
```

## Progress: 40 / 108
| Batch | Theme | Effects | Status |
|---|---|---|---|
| 1 | Camera & Look | `shake` `whip-pan` `rack-focus` `film-grain` `vhs` `light-leak` `glitch-slice` `duotone` `color-pop` `letterbox` | done, smoke-tested |
| 2 | Text & Typography | `word-slam` `kinetic-words` `lower-third` `typewriter` `outline-word` `marquee` `stacked-words` `highlight-marker` `sticky-note` `glitch-title` | done, smoke-tested |
| 3 | UI Mockups | `notification-banner` `chat-bubbles` `like-burst` `progress-bar` `search-box` `dynamic-island` `rating-stars` `subscribe-button` `alert-dialog` `audio-player` | done, smoke-tested |
| 4 | Shapes & Backgrounds | `gradient-backdrop` `retro-grid` `floating-blobs` `halo-ring` `iris-reveal` `ripple-rings` `polka-dots` `sunburst` `memphis-shapes` `aurora` | done, smoke-tested |

## Adding an effect
Drop a function in a new `effects/batchNN_*.py` file: `@effect('name', 'description')`, `def fx(c, e): ...`
(see `scripts/core.py` for the context `c` and helpers). Then run
`python tests/smoke.py effects/batchNN_*.py clip.mp4 outdir` to render a contact sheet.

## Credits
Face tracking: OpenCV YuNet (MIT). Person cut-out: MediaPipe Selfie Segmenter (Apache 2.0). Fonts keep their own licences in `fonts/`.
