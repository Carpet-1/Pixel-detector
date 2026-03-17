""
Monitors a fixed 50x50 pixel area on screen and fires a left-click
via Windows SendInput (ctypes) whenever the pixels change.

-Remember to set WATCH_X and WATCH_Y at the top of the file to the screen coordinates of the area you want to monitor. If you're not sure what the coordinates are, you can run python -c "import pyautogui; print(pyautogui.position())" while hovering over the spot before launching the game. 
- 1-second startup delay before monitoring begins
- Press 'I' at any time to stop the program

Requirements:
    pip install mss numpy keyboard

NOTE: Run as Administrator if the game runs elevated, otherwise the
      'keyboard' module may not intercept keystrokes from that window.
"""

import time
import sys
import ctypes
import threading
import numpy as np
import mss

# ─── Configuration 

WATCH_X   = 960   
WATCH_Y   = 540  
AREA_W    = 50   
AREA_H    = 50    

THRESHOLD     = 10   
POLL_RATE     = 0.05 
COOLDOWN      = 0.3   
STARTUP_DELAY = 1.0   






INPUT_MOUSE          = 0
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP   = 0x0004


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx",          ctypes.c_long),
        ("dy",          ctypes.c_long),
        ("mouseData",   ctypes.c_ulong),
        ("dwFlags",     ctypes.c_ulong),
        ("time",        ctypes.c_ulong),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


class INPUT(ctypes.Structure):
    class _INPUT(ctypes.Union):
        _fields_ = [("mi", MOUSEINPUT)]
    _anonymous_ = ("_input",)
    _fields_    = [("type", ctypes.c_ulong), ("_input", _INPUT)]


def send_left_click() -> None:
    """Send a left mouse button press + release without moving the cursor."""
    extra = ctypes.c_ulong(0)
    ptr   = ctypes.pointer(extra)

    down = INPUT(type=INPUT_MOUSE,
                 mi=MOUSEINPUT(dwFlags=MOUSEEVENTF_LEFTDOWN, dwExtraInfo=ptr))
    up   = INPUT(type=INPUT_MOUSE,
                 mi=MOUSEINPUT(dwFlags=MOUSEEVENTF_LEFTUP,   dwExtraInfo=ptr))

    ctypes.windll.user32.SendInput(1, ctypes.byref(down), ctypes.sizeof(INPUT))
    ctypes.windll.user32.SendInput(1, ctypes.byref(up),   ctypes.sizeof(INPUT))




def capture(sct: mss.mss, region: dict) -> np.ndarray:
    """Grab the watch region and return it as a float32 numpy array."""
    return np.array(sct.grab(region), dtype=np.float32)




_abort = threading.Event()


def _listen_for_abort() -> None:
    """Background thread: sets _abort when the 'i' key is pressed."""
    try:
        import keyboard          # pip install keyboard
        keyboard.wait("i")
    except Exception:
        # Fallback if 'keyboard' is not installed: block on stdin
        while not _abort.is_set():
            try:
                if input().strip().lower() == "i":
                    break
            except EOFError:
                break
    _abort.set()




def main() -> None:
    region = {
        "left":   WATCH_X,
        "top":    WATCH_Y,
        "width":  AREA_W,
        "height": AREA_H,
    }

   
    listener = threading.Thread(target=_listen_for_abort, daemon=True)
    listener.start()

    # 1-second startup delay (gives time to alt-tab into game, etc.)
    time.sleep(STARTUP_DELAY)

    with mss.mss() as sct:
        previous = capture(sct, region)

        while not _abort.is_set():
            time.sleep(POLL_RATE)

            if _abort.is_set():
                break

            current = capture(sct, region)
            diff    = np.mean(np.abs(current - previous))

            if diff >= THRESHOLD:
                send_left_click()
                previous = current      
                time.sleep(COOLDOWN)    
            else:
                previous = current      

    sys.exit(0)


if __name__ == "__main__":
    main()