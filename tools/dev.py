import os
import subprocess
import sys
import time

ADB = r"C:\Android\Sdk\platform-tools\adb.exe"
SERIAL = os.environ.get("X2_SERIAL", "19279312")
SHOTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "work", "shots")
SCALE = 1.28


def adb(*a, out=None):
    env = dict(os.environ, MSYS_NO_PATHCONV="1")
    return subprocess.run([ADB, "-s", SERIAL] + list(a), check=True, env=env, stdout=out)


def main():
    args = sys.argv[1:]
    os.makedirs(SHOTS, exist_ok=True)
    while args:
        cmd = args.pop(0)
        if cmd == "tap":
            x, y = float(args.pop(0)), float(args.pop(0))
            adb("shell", "input", "tap", str(int(x * SCALE)), str(int(y * SCALE)))
        elif cmd == "hold":
            x, y, ms = float(args.pop(0)), float(args.pop(0)), args.pop(0)
            px, py = str(int(x * SCALE)), str(int(y * SCALE))
            adb("shell", "input", "swipe", px, py, px, py, ms)
        elif cmd == "swipe":
            x1, y1, x2, y2, ms = [args.pop(0) for _ in range(5)]
            pts = [str(int(float(v) * SCALE)) for v in (x1, y1, x2, y2)]
            adb("shell", "input", "swipe", *pts, ms)
        elif cmd == "key":
            adb("shell", "input", "keyevent", args.pop(0))
        elif cmd == "wait":
            time.sleep(float(args.pop(0)))
        elif cmd == "shot":
            name = args.pop(0)
            with open(os.path.join(SHOTS, name + ".png"), "wb") as f:
                adb("exec-out", "screencap", "-p", out=f)
            print(os.path.abspath(os.path.join(SHOTS, name + ".png")))
        else:
            raise SystemExit("unknown " + cmd)


main()
