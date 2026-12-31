import os
import subprocess
import sys
import time

from PIL import Image

ADB = r"C:\Android\Sdk\platform-tools\adb.exe"
SERIAL = os.environ.get("SERIAL", "19279312")
PKG = "com.feralinteractive.xcom2_android"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def adb(*a):
    return subprocess.run([ADB, "-s", SERIAL, *a], capture_output=True)


def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else "run"
    limit = float(sys.argv[2]) if len(sys.argv) > 2 else 150
    out = os.path.join(ROOT, "work", "shots", "t_" + tag)
    os.makedirs(out, exist_ok=True)
    adb("shell", "am", "force-stop", PKG)
    time.sleep(2)
    t0 = time.time()
    adb("shell", "monkey", "-p", PKG, "-c", "android.intent.category.LAUNCHER", "1")
    frames = []
    while time.time() - t0 < limit:
        el = time.time() - t0
        png = adb("exec-out", "screencap", "-p").stdout
        p = os.path.join(out, "%03d.png" % el)
        open(p, "wb").write(png)
        frames.append((el, p))
        time.sleep(max(0, 5 - (time.time() - t0 - el)))
    thumbs = [Image.open(p).convert("RGB").resize((320, 200)) for _, p in frames]
    cols = 6
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 320, rows * 200))
    for i, t in enumerate(thumbs):
        sheet.paste(t, ((i % cols) * 320, (i // cols) * 200))
    sheet.save(os.path.join(ROOT, "work", "shots", "sheet_%s.png" % tag))
    print(" ".join("%d" % e for e, _ in frames))


main()
