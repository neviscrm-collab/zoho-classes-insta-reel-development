---
name: zoho-classes-reels
description: Make or edit branded Zoho Classes Instagram reels (9:16) from a YouTube video or raw clip with this repo's reels.py — brand layout, captions, headline, closing animation. Use when asked for a new insta reel/short, to change reel branding, or to re-render reels.
---

# Zoho Classes Instagram reels

Everything renders through `reels.py` in the repo root. Run with `.venv/bin/python reels.py <id-prefix> --preview`
(run `./setup.sh` first on a new machine). Output goes to `output/`; check `output/previews/<id>_preview.jpg`
(3 video frames + closing) before handing a reel over, and decode-check with
`ffmpeg -v error -i <file> -f null -`.

## Brand rules (agreed with the marketing owner — keep them)
- Canvas 1080×1920. Video window is the top 1300 px; below it is near-black `#08080B`.
- **Top-left:** white Zoho Classes logo (`assets/classes-white.webp`), 70 px tall, at x=48, y=84.
- **Top-right:** Zoho 4-tile logo (`assets/zoho-logo-new.webp`) with the ZOHO wordmark recoloured white, 64 px tall,
  right margin 48, vertically centred with the left logo. Never put "Classes" text beside the Zoho logo.
- **Feature chip:** yellow `#F9B21D` pill, Zoho Puvi Bold 40, at x=48, y=270.
- **Captions:** Zoho Puvi Bold 64, white with 4 px dark stroke, centred at y≈1135, max width 900.
- **Kicker:** `VIDYA MANDIR ESTANCIA · CHENNAI`, Semibold 40, at y=1262 (change `KICKER` for other schools).
- **Headline:** Zoho Puvi Extrabold 76 (auto-shrinks to 64 to stay ≤3 lines), left-aligned at x=42, y=1316,
  max width 940; wrap `**like this**` to highlight in yellow. It states the crux of the clip.
- **Colour:** Instagram-style grade (`GRADE` for YouTube 1920×820 sources, `VGRADE` for flat vertical camera clips).
- **Closing (every reel):** `closing/end.mp4`, 5.7 s — the designer's animation
  (`closing/closing.html`, a verbatim copy of `classes-logo-animation/index.html`): the logo grows as one line from
  a dot, the wordmark types in, then the `zoho.to/Classes` pill appears. Video crossfades into it over 0.4 s. Do not use an
  "Out now on YouTube" screen.
- Audio is loudness-normalised to −14 LUFS; the closing uses intro music from the YouTube source (4.0 s onward).

## Adding a reel from the YouTube source
1. Pick the range and read what is said: `sources/vidya-mandir.en.json3` has English captions. If a range has no
   captions (Tamil speech), read the burned-in subtitles from frames — crop band `crop=1200:56:360:764` — and
   time them by hand.
2. Find clean in/out points: detect shot cuts (mean abs diff of 48×20 gray frames > ~15) and speech ends
   (RMS of 8 kHz mono audio). End before the next shot's cut and after the speaker's last word.
3. Append to `REELS` in `reels.py`:
   ```python
   REELS.append(dict(
       id='10-short-slug', name='Optional File Name',     # name → output/<name>.mp4
       segs=[(start_s, end_s), ...],                     # source seconds; several = jump cuts
       chip='Feature tag',
       beats=[(t0, t1, 'caption'), ...],                 # optional; reel-relative seconds. Omit to auto-caption from json3
       headline='Crux of the clip with **Zoho Classes** highlighted'))
   ```
4. `.venv/bin/python reels.py 10 --preview`, review the preview strip, fix, re-render.

## Other sources
- **Raw vertical clip:** set `src=<path>, vertical=True`, `segs=[(start, end, centre_x, centre_y, zoom), ...]`
  in clip pixels, and `music=(a, b)` (seconds of the YouTube intro) if the clip is silent. See reel 08.
- **New YouTube video:** download with yt-dlp (`--js-runtimes node`, needs a recent yt-dlp) incl. `--write-subs
  --sub-langs en --sub-format json3`, then point `SRC` and the json3 path at it (or add a per-reel `src`).

## Layout checks
- `--still` renders one frame per reel (fast) to `output/<id>_white_still.jpg`.
- Faces are auto-centred per shot; if a face hits the top-left logo or the chip, swap the shot or adjust segs.
- Changing the closing: copy the new `index.html` over `closing/closing.html` (don't edit it; reel sizing lives in
  `REEL_CSS` in `tools/build_closing.py`), check with `tools/build_closing.py --stills`, then run it without the
  flag and re-render every reel.
