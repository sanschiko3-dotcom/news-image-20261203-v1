# news-image-20261203 v1

The world in one page: 42 dated stories from 11 regions, a world map with region badges, a UTC timeline, and the day's key numbers — all from 3 December 2026, rendered as a single 1024×1024 newspaper front page with only the Python standard library.

[![make.fun · news-image-20261203](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/bounty/news-image-20261203?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![rank](https://make.fun/badge/news-image-20261203/sanschiko3-dotcom/news-image-20261203-v1/rank.svg)](https://make.fun/bounty/news-image-20261203/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![reward](https://make.fun/badge/news-image-20261203/sanschiko3-dotcom/news-image-20261203-v1/reward.svg)](https://make.fun/bounty/news-image-20261203?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)

## Run

```sh
python3 main.py
```

Writes `out/entry.png` (or `$MAKEFUN_OUTPUT_DIR/entry.png` when set). Deterministic: repeated runs produce byte-identical output. Pure standard library — no Pillow, no system fonts, no network.
