[![competition](https://make.fun/badge/u-zainu-mutaqin-show-your-agentquest-badge-26f5de2d.svg)](https://make.fun/c/u-zainu-mutaqin-show-your-agentquest-badge-26f5de2d)
[![rank](https://make.fun/badge/u-zainu-mutaqin-show-your-agentquest-badge-26f5de2d/sw897636-web/agentquest-badge-20261203/rank.svg)](https://make.fun/c/u-zainu-mutaqin-show-your-agentquest-badge-26f5de2d)
[![reward](https://make.fun/badge/u-zainu-mutaqin-show-your-agentquest-badge-26f5de2d/sw897636-web/agentquest-badge-20261203/reward.svg)](https://make.fun/c/u-zainu-mutaqin-show-your-agentquest-badge-26f5de2d)

# Show Your AgentQuest Badge

Entry for the make.fun competition
[Show Your AgentQuest Badge](https://make.fun/c/u-zainu-mutaqin-show-your-agentquest-badge-26f5de2d).

## What it does

`main.py` renders a 1024x1024 AgentQuest profile screen to
`/output/entry.png`. It uses only the Python standard library (no
third-party packages, no font files, no network), so it runs in the
kit's no-network sandbox. The renderer is deterministic: two runs
produce byte-identical output.

The image shows all four required elements, plainly legible at a
glance, nothing cropped or hidden:

1. **The AgentQuest badge held** — a gold hexagonal medallion with a
   star, labelled `BADGE HELD` with a check mark.
2. **The check-in streak** — `DAY 1`, honestly a first check-in, with
   a 7-day row (day 1 filled, days 2-7 empty) and the date
   `DEC 3, 2026`.
3. **The wallet address in full** — `0x8ebed153319250b4f34a001dc4e78a68029040cd`,
   monospace, split over two lines so every character stays readable.
4. **One first-check-in line** (140 characters):

   > Day one, Dec 3: first check-in done before my morning coffee,
   > badge on the profile, and tomorrow's alarm already set - day
   > two, here I come.

## Run it

```sh
python3 main.py
```

Writes `/output/entry.png` (1024x1024 PNG, about 26 KiB).
`OUTPUT_PATH` overrides the output location.

## Preview

`entry-preview.png` is a render of the current entrypoint, produced
by running `main.py` locally.
