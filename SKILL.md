---
name: effects
description: Add video effects (camera moves, looks, glitches, grades and more) to a talking-head video. Effects track the speaker's face and can sit behind their head. Use when the user types /effects or asks to add an effect to their video.
---

# Effects
Keep replies short; do the work for the user. Paths are relative to this folder.
1. Setup once: `bash scripts/setup.sh` (prints READY).
2. Timing from words: `.venv/bin/python scripts/words.py <video>` (if present) or ask the user for seconds.
3. Write `<video>_effects.json`: `{"effects":[{"fx":"rack-focus","start":2,"end":5}]}`.
4. Check frames: `.venv/bin/python scripts/fx.py --plan plan.json <video> check.png --still 3.5`, then view the PNGs and fix problems.
5. Render: `.venv/bin/python scripts/fx.py --plan plan.json <video> <video>_effects.mp4`.
Run `fx.py --list` for the current effects. Options go in the plan entry (e.g. `"color":"#ff7a2e"`, `"text":"..."`).
Short windows look best (0.3 to 0.6 s for `whip-pan`, `glitch-slice`, `shake`; 2 to 4 s for the rest).
