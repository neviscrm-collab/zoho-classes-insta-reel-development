"""Re-record closing/end.mp4 from closing/closing.html (the Zoho Classes logo animation + zoho.to/Classes pill).

usage: python tools/build_closing.py [--stills]
closing/closing.html is a verbatim copy of the designer's classes-logo-animation/index.html. To pick up a new
version, copy it over closing/closing.html and re-run this script, then re-render the reels.
The page is sized for a 1080x1920 reel by the REEL_CSS injected below, so the original file stays untouched.
Needs Google Chrome installed (Playwright drives it headless). The page's own window.__seek(ms) freezes the
animation at an exact time, so the capture is frame-exact at 29.97 fps regardless of machine speed.
--stills writes a few PNGs to work/closing_stills/ instead of the video, for checking layout.
"""
import os, sys, subprocess, tempfile
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FPS = 30000 / 1001
N = 171                     # 5.7 s; keep in sync with END_SEC in reels.py
REEL_CSS = """
  html, body { width: 1080px; height: 1920px; }
  :root { --h: 250px; }
  .pill { font-size: 54px; border-width: 3px; }
  .replay { display: none !important; }
"""
try:
    import imageio_ffmpeg; FF = imageio_ffmpeg.get_ffmpeg_exe()
except ImportError:
    FF = 'ffmpeg'

stills = '--stills' in sys.argv
with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
    b = p.chromium.launch(channel='chrome', headless=True)
    pg = b.new_page(viewport={'width': 1080, 'height': 1920})
    pg.goto(f'file://{ROOT}/closing/closing.html'); pg.wait_for_load_state('networkidle')
    pg.add_style_tag(content=REEL_CSS)
    pg.evaluate('document.fonts.ready')
    pg.evaluate('play()'); pg.wait_for_timeout(100)   # re-measure the slide offset at reel size
    if stills:
        d = f'{ROOT}/work/closing_stills'; os.makedirs(d, exist_ok=True)
        for ms in (300, 1200, 2200, 2800, 3400, 5600):
            pg.evaluate(f'window.__seek({ms})'); pg.screenshot(path=f'{d}/{ms:05d}.png')
        print('wrote', d); b.close(); sys.exit()
    for i in range(N):
        pg.evaluate(f'window.__seek({i / FPS * 1000})')
        pg.screenshot(path=f'{tmp}/{i:04d}.png')
    b.close()
    subprocess.run([FF, '-v', 'error', '-y', '-framerate', '30000/1001', '-i', f'{tmp}/%04d.png',
                    '-c:v', 'libx264', '-crf', '8', '-preset', 'slow', '-pix_fmt', 'yuv444p',
                    f'{ROOT}/closing/end.mp4'], check=True)
print('wrote closing/end.mp4,', N, 'frames')
