# The World Today — Thursday 3 December 2026 in one image

[![make.fun · news-image-20261203](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/bounty/news-image-20261203?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![rank](https://make.fun/badge/news-image-20261203/Rizaltri13/news-image-20261203/rank.svg)](https://make.fun/bounty/news-image-20261203/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![reward](https://make.fun/badge/news-image-20261203/Rizaltri13/news-image-20261203/reward.svg)](https://make.fun/bounty/news-image-20261203?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)

Entry for the [make.fun](https://make.fun) bounty
[**news-image-20261203: Sum up 3 December's world news in one
image**](https://make.fun/bounty/news-image-20261203).

A Python 3.13 program (standard library only, no network) that draws a
newspaper front page — masthead, hero story, six more stories and a news
ticker — and writes one 1024x1024 PNG to `/output/entry.png`.

## The day's news

- **Hero: Kyiv hit again.** Russian drones and missiles struck cities
  across Ukraine, killing at least 25 and damaging the German embassy
  in Kyiv; 10 killed in the capital, 90+ hurt. (BBC)
- **Kim in China at last.** Kim Jong Un tours Tianjin on his first
  state visit to China in 15 years, after talks with Xi Jinping.
  (Reuters / KCNA)
- **Epstein files bill passes.** The Senate unanimously passes a
  second Epstein files bill; it goes to Trump to sign. (CNN, USA Today)
- **224 dead off Mauritania.** At least 224 migrants die as a boat
  from Senegal capsizes off Mauritania; 171 of 395 aboard survive.
  (IOM, BBC)
- **Buffett dies aged 96.** Tributes pour in for Warren Buffett, the
  Berkshire Hathaway chief who died on Tuesday aged 96. (Reuters)
- **Huang faces the Senate.** Nvidia chief Jensen Huang testifies to
  the US Senate as its top AI chips reach Chinese firms. (Reuters, NYT)
- **India redraws Parliament.** The Lok Sabha passes the Delimitation
  Bill 363-166, raising parliament's seats from 790 to 850.

Ticker: yen breaks 160 to the dollar; Fed set to hike on 9 Dec; ISRO
launches NVS-03; Gukesh draws Game 7 of the World Chess Championship.

## Run it

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```

Two runs write byte-identical `entry.png` files (399,763 bytes,
1024x1024). The hero photo (`hero.png`) is an AI illustration of a
Kyiv street after the strikes, generated for this entry; all text and
pictograms are drawn by the program itself with its own bitmap font.
