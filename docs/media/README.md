# README media

| File | What it is | Source |
|---|---|---|
| `showcase-short.gif` | The 26 s showcase video as a GIF, 320 px wide, 10 fps | `showcase-short-720p.mp4` |
| `showcase-short-720p.mp4` | 720p preview of the showcase short | Filmed on the Lemontart mill, 2026-12-30. Traces and numbers from that night's run logs (branch `field-data/mill-2026-12-30`). The four app clips in the middle are from the simulator |
| `x-*.png` | X axis tuned from the drive's rigidity level 15 preset, 2026-12-10 | Run `mill-2026-12-10/runs/20261210_004846_X` on branch `field-data/mill-2026-12-09`. 1 kHz drive captures, nothing simulated |

Rebuild the charts (needs numpy and Playwright):

```sh
git worktree add /tmp/fd origin/field-data/mill-2026-12-09
python3 docs/media/make/make.py /tmp/fd/mill-2026-12-10/runs/20261210_004846_X web/src/fonts /tmp/charts
node docs/media/make/shot.js /tmp/charts 1-before-after-trace 2-ferror-over-tune 3-headline
```

Rebuild the GIF (gifsicle from npm or your distro):

```sh
ffmpeg -i showcase-short-720p.mp4 -vf "fps=10,scale=320:-1:flags=lanczos,hqdn3d=3:3:8:8,split[a][b];[a]palettegen=max_colors=128:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle" big.gif
gifsicle -O3 --lossy=80 big.gif -o showcase-short.gif
```
