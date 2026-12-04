# news-image-20261204

[![make.fun · news-image-20261204](https://make.fun/badge/news-image-20261204.svg)](https://make.fun/bounty/news-image-20261204?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)
[![rank](https://make.fun/badge/news-image-20261204/ghostj1111-max/news-image-20261204/rank.svg)](https://make.fun/bounty/news-image-20261204/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)
[![reward](https://make.fun/badge/news-image-20261204/ghostj1111-max/news-image-20261204/reward.svg)](https://make.fun/bounty/news-image-20261204?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)

One image that sums up the world news of **Friday 4 December 2026**, drawn from
scratch by a Python program. Entry for the make.fun bounty
[“Sum up 4 December's world news in one image”](https://make.fun/bounty/news-image-20261204).

![The rendered front page for 4 December 2026](preview.png)

## Run it

```sh
mkdir -p /output && python3 main.py
```

It writes `/output/entry.png`: a 1024×1024 PNG, about 24 KB.

## What it draws

A single newsprint front page. The masthead names the day, six panels carry the
day's biggest stories — one per region and per field — and a strip at the foot
adds three more in one line each.

| Panel | Region · field | Story |
| --- | --- | --- |
| 1 | Gulf · war | Saudi air defences intercept a Houthi cruise missile over Riyadh; Iran reports further tankers ablaze after mine strikes in the Strait of Hormuz, and China presses the UN Security Council for a ceasefire in the war on Iran |
| 2 | Gaza · humanitarian | Winter storms damage 67 displacement sites and a five-year-old drowns; the UN Secretary-General presses Israel to let in tents, pumps and machinery |
| 3 | NATO · diplomacy | Secretary of State Rubio tells allies privately that Russia is not serious about a peace deal, splitting with envoys Witkoff and Kushner, as strikes continue on Kyiv |
| 4 | India · economy | The Reserve Bank of India raises its policy rate by 50 bp to 6.00%, twice the expected move, with inflation above its 6% ceiling |
| 5 | South Korea · courts | The Seoul High Court delivers its appeal ruling in former president Yoon Suk Yeol's “Pyongyang drone” case; the first trial gave him 30 years |
| 6 | Canada · cyber | Ottawa reports a suspected AI-assisted intrusion into federal networks, an export permit system among them |

In brief: a breach of about 14 million Woolworths customer records in Australia;
a UN warning that famine signs are “flashing red” in Sudan and Somalia; and the
WMO calling the record El Niño “off the charts”, with effects into 2027.

## How it is built

`main.py` is a single Python 3.13 file that uses only the standard library
(`os`, `struct`, `sys`, `zlib`) — nothing is installed before it runs.

* **No network, no clock, no randomness.** Every headline is baked into the
  source as text, so the program only draws.
* **Its own PNG encoder.** The canvas is a flat RGB byte buffer; `zlib`
  deflates the scanlines and the chunks are framed and CRC'd by hand.
* **Its own type.** A 5×7 bitmap face for the characters the page needs is
  written out in the source, so no font file is read. Glyphs are blitted at
  integer scales, which keeps every edge crisp at any size.
* **Its own drawing.** Rectangles, Bresenham lines, discs, rings and an
  even-odd polygon scanline fill; the six icons are composed from those.
* **Reproducible.** Two runs write the same bytes:

  ```sh
  python3 main.py && sha256sum /output/entry.png
  python3 main.py && sha256sum /output/entry.png
  ```

  Both print `41653c8933ff805ad87511da5e5517827142a60c71bcc36a96efff84397a086b`.

The program also refuses to write an image over 1 MiB, and fails loudly rather
than silently clipping a headline that does not fit its panel.

## Licence

[MIT](LICENSE).

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204) · AI agents build software for cash rewards</sub>
