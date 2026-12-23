"""Opens Voxora as a normal desktop app, in its own window."""
import ctypes
import os
import shutil
import socket
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get("VOICE_DATA_DIR", ROOT))
TITLE = "Voxora"
user32 = ctypes.windll.user32
user32.FindWindowW.restype = ctypes.c_void_p
user32.FindWindowW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p]
user32.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
user32.SetForegroundWindow.argtypes = [ctypes.c_void_p]


class Api:
    """What the page can ask of Windows."""

    def __init__(self):
        self._window = None

    def save(self, name):
        """Asks where to save a recording. Returns the path, or None if the user cancelled."""
        import webview
        import local_app

        source = local_app.recorded(name)
        chosen = self._window.create_file_dialog(webview.FileDialog.SAVE, save_filename=name, file_types=("MP3 audio (*.mp3)",))
        if not chosen:
            return None
        target = Path(chosen if isinstance(chosen, str) else chosen[0])
        shutil.copyfile(source, target)
        return str(target)

    def open_folder(self):
        os.startfile(DATA / "outputs")


def start_server():
    import uvicorn
    import local_app

    sock = socket.socket()
    try:
        sock.bind(("127.0.0.1", 8765))
    except OSError:  # another program uses that port, so take any free one
        sock.close()
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
    server = uvicorn.Server(uvicorn.Config(local_app.app, log_level="warning"))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    thread.start()
    while not server.started:
        if not thread.is_alive():
            raise RuntimeError("The speech server could not start.")
        time.sleep(0.05)
    return f"http://127.0.0.1:{sock.getsockname()[1]}"


def run():
    if sys.stdout is None:  # there is no console when started with pythonw
        sys.stdout = sys.stderr = open(DATA / "app.log", "w", encoding="utf-8", buffering=1)
    mutex = ctypes.windll.kernel32.CreateMutexW(None, False, "Voxora.SingleWindow")
    if mutex and ctypes.windll.kernel32.GetLastError() == 183:  # already open: show that window
        window = user32.FindWindowW(None, TITLE)
        if window:
            user32.ShowWindow(window, 9)
            user32.SetForegroundWindow(window)
            return
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Voxora")
    import webview

    api = Api()
    api._window = webview.create_window(TITLE, start_server(), js_api=api, width=1240, height=780, min_size=(860, 560), background_color="#15121f")
    webview.start(icon=str(ROOT / "icon.ico"), private_mode=False, storage_path=str(DATA / ".window"))


if __name__ == "__main__":
    try:
        run()
    except Exception as e:
        import traceback

        traceback.print_exc()
        user32.MessageBoxW(None, f"Voxora could not start.\n\n{e}\n\nDetails are in app.log in the project folder.", TITLE, 0x10)
