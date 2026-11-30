"""Re-record closing/end.mp4 from closing/closing.html (the Zoho Classes logo animation + zoho.to/Classes link).

usage: python tools/build_closing.py
Needs Google Chrome installed (Playwright drives it headless). Every animation on the page is paused and
seeked frame by frame, so the capture is exact at 29.97 fps regardless of machine speed.
"""
import os, sys, subprocess, tempfile
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
FPS = 30000 / 1001
N = 171                     # 5.7 s; keep in sync with END_SEC in reels.py
try:
    import imageio_ffmpeg; FF = imageio_ffmpeg.get_ffmpeg_exe()
except ImportError:
    FF = 'ffmpeg'

with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
    b = p.chromium.launch(channel='chrome', headless=True)
    pg = b.new_page(viewport={'width': 1080, 'height': 1920})
    pg.goto(f'file://{ROOT}/closing/closing.html'); pg.wait_for_load_state('networkidle')
    pg.evaluate('document.fonts.ready'); pg.evaluate('play()'); pg.wait_for_timeout(100)
    for i in range(N):
        pg.evaluate(f'document.getAnimations().forEach(a=>{{a.pause();a.currentTime={i / FPS * 1000}}})')
        pg.screenshot(path=f'{tmp}/{i:04d}.png')
    b.close()
    subprocess.run([FF, '-v', 'error', '-y', '-framerate', '30000/1001', '-i', f'{tmp}/%04d.png',
                    '-c:v', 'libx264', '-crf', '8', '-preset', 'slow', '-pix_fmt', 'yuv444p',
                    f'{ROOT}/closing/end.mp4'], check=True)
print('wrote closing/end.mp4,', N, 'frames')
