# A+4Effort Movie Production — studio intro

A 9.6-second studio ident in the A24 spirit, built from the A+4Effort logo. Construction lines and a pen sketch turn into the hatched 3D mark, the amber **+** turns from × into +, the A glides into the lockup while EFFORT slides out from behind it, and the outro runs the build in reverse down to the + and a point of light. 1080p, 50 fps, with motion blur.

![final frame](preview/A4EFFORT_intro_1920x1080_final.png)

![key frames](preview/A4EFFORT_intro_1920x1080_sheet.jpg)

**Download the video:** see [Releases](../../releases).

| Time | Picture | Sound |
|---|---|---|
| 0.35–1.95 s | construction guides draw out, the pen sketches the A | pen scratch, rising drone |
| 1.85–2.75 s | depth grows behind the open wireframe, hatching sweeps in, ghost leg | extrusion air |
| 2.55–3.15 s | bone fill wipes across at the hatch angle | swish, then a sub thump |
| 3.15–3.65 s | amber × turns into + | metallic tick and bell |
| 3.75–4.75 s | the A glides into the lockup, EFFORT slides out from behind it | whoosh, soft ticks |
| 4.35–5.75 s | rules draw across, MOVIE PRODUCTION settles | warm chord |
| 7.3–8.6 s | EFFORT slides back, the build plays in reverse, the + drifts to centre | reverse whoosh |
| 8.7–9.3 s | the + turns back to × and shrinks into a point of light | the bell once more |

## Render it yourself

Needs Python 3 with `numpy`, `scipy` and `Pillow`, plus `ffmpeg` on the PATH.

```
python intro.py              # 1920x1080
python intro.py 3840 2160    # 4K
python intro.py 1080 1920    # vertical 9:16
```

Writes `A4EFFORT_intro_WxH.mp4`, a key-frame sheet and a final-frame PNG next to the script. Everything (picture and sound) is generated in code. Frames render in parallel; set `INTRO_WORKERS` to the number of processes (default 10).

Brand: background `#0F0F0E`, bone `#EDEAE2`, depth `#77736B`, hatch `#55524C`, accent `#E8A33D`, typeface Jost ([SIL Open Font License](fonts/OFL-Jost.txt)).
