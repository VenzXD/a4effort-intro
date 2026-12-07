# A+4Effort Movie Production — studio intro

A 9-second studio ident in the A24 spirit, built from the A+4Effort logo: a pen sketch of the A turns into the hatched 3D mark, the amber **+** snaps in, the EFFORT / MOVIE PRODUCTION lockup lands with hard cuts, and only the + is left at the end.

![final frame](preview/A4EFFORT_intro_1920x1080_final.png)

![key frames](preview/A4EFFORT_intro_1920x1080_sheet.jpg)

**Download the video:** see [Releases](../../releases).

| Time | Picture | Sound |
|---|---|---|
| 0.5–2.3 s | pen draws the A's outline | pen scratch, rising drone |
| 2.0–2.8 s | 3D depth with hatching, ghost leg | whoosh |
| 2.85 s | face snaps solid | sub thump |
| 3.3 s | amber + | metallic tick and bell |
| 4.1 s | hard cut to the lockup, EFFORT types on | ticks, warm chord |
| 7.85 s | hard cut, only the + remains | the bell once more |

## Render it yourself

Needs Python 3 with `numpy`, `scipy` and `Pillow`, plus `ffmpeg` on the PATH.

```
python intro.py              # 1920x1080
python intro.py 3840 2160    # 4K
python intro.py 1080 1920    # vertical 9:16
```

Writes `A4EFFORT_intro_WxH.mp4`, a key-frame sheet and a final-frame PNG next to the script. Everything (picture and sound) is generated in code.

Brand: background `#0F0F0E`, bone `#EDEAE2`, depth `#77736B`, hatch `#55524C`, accent `#E8A33D`, typeface Jost ([SIL Open Font License](fonts/OFL-Jost.txt)).
