# Zoho Classes — Instagram reel development

Branded 9:16 Instagram reels cut from Zoho Classes customer videos. One script (`reels.py`) does the whole
job: colour grade, face-tracked vertical crop, captions, headline, logos, closing animation and audio mix.

Finished reels are in [`output/`](output/) and a 4-frame preview of each is in [`output/previews/`](output/previews/).

## Quick start (new Mac)

```bash
git clone https://github.com/neviscrm-collab/zoho-classes-insta-reel-development.git
cd zoho-classes-insta-reel-development
./setup.sh                                   # Python 3.12 venv + ffmpeg + Playwright
.venv/bin/python reels.py 09 --preview       # re-render one reel (id prefix) → output/
.venv/bin/python reels.py --preview          # render everything
```

Requirements: macOS, Google Chrome (only to rebuild the closing animation), and the **Zoho Puvi** fonts
installed in `~/Library/Fonts` or copied into `./fonts/` (fonts are not committed).

## Layout

| Path | What |
|---|---|
| `reels.py` | Reel list (`REELS`) + the renderer. Add a reel = add one `dict`. |
| `assets/` | Logos: white Zoho Classes (top-left), Zoho 4-tile (top-right), colour variants. |
| `closing/closing.html` | Closing animation — verbatim copy of the designer's `classes-logo-animation/index.html`. |
| `closing/end.mp4` | Pre-recorded closing, 5.7 s. Rebuild with `tools/build_closing.py` after replacing the HTML (reel sizing is injected by the script). |
| `sources/` | YouTube source `vidya-mandir.mp4` + English captions json3. Raw camera clip for reel 08 is **not** in git (263 MB). |
| `output/` | Rendered reels + previews. |
| `.claude/skills/zoho-classes-reels/` | Claude Code skill: brand rules + step-by-step for making new reels. |

## Reels

| File | Source range | Headline |
|---|---|---|
| ZohoClasses_01-learn-with-joy | 0:21–0:46 | At Vidya Mandir Estancia, children learn with joy, not by force |
| ZohoClasses_02-covid-bridge | 1:34–2:25 (3 cuts) | When COVID shut classrooms, Zoho Classes bridged the gap |
| ZohoClasses_03-ai-teacher-toolkit | 2:52–3:40 (2 cuts) | Teachers record lessons and build quizzes with AI on Zoho Classes |
| ZohoClasses_04-like-duolingo | 3:51–4:26 (2 cuts) | "Like Duolingo for school subjects" |
| ZohoClasses_05-100-notebooks | 4:34–5:03 (2 cuts) | One school saves 100 notebooks a year |
| ZohoClasses_06-quietest-child | 5:25–5:47 | A smartboard tug of war got even the quietest child responding |
| ZohoClasses_07-heart-of-education | 5:57–6:15 | "It is the heart of education." |
| ZohoClasses_08-english-tug-of-war | raw clip A011_10151333_C043 | Children in Chennai CBSE schools learn English through Zoho Classes! |
| Basker Chem | 2:25–2:53 | A chemistry teacher calls Zoho Classes a boon for today's generation |

## Notes
- Captions for reels 01–07 come from YouTube's English track (lightly cleaned wording). Basker Chem is in Tamil,
  so its captions are the video's own burned-in English subtitles, timed by hand (`beats=`).
- Reel 08's clip is silent; its music bed is the YouTube video's intro music. Confirm usage rights before posting.
