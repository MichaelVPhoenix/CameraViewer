"""Start the real program from the outside, the way a user does."""
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent

# Runs CameraViewer.py as a program, with a pretend camera, and quits after a moment.
RUN_BRIEFLY = """
import runpy, sys
sys.path[:0] = [sys.argv[1], sys.argv[1] + "/tests"]
import cv2
from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import QApplication
from fake_camera import CameraRig

cv2.VideoCapture = CameraRig(0).open
run_until_quit = QApplication.exec_

def run_briefly(*_):
    [window] = [w for w in QApplication.topLevelWidgets() if w.isVisible()]
    print("window:", window.windowTitle())
    QTimer.singleShot(200, QApplication.quit)
    return run_until_quit()

QApplication.exec_ = staticmethod(run_briefly)
runpy.run_path(sys.argv[1] + "/CameraViewer.py", run_name="__main__")
"""


def test_program_starts_and_quits_cleanly():
    result = subprocess.run([sys.executable, "-c", RUN_BRIEFLY, str(PROJECT)],
                            capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    assert "window: USB Camera Viewer with Freeze" in result.stdout


def test_about_box_opens(window, dialogs):
    [help_menu] = [action.menu() for action in window.menuBar().actions() if action.text() == "Help"]
    [about] = [action for action in help_menu.actions() if action.text() == "About"]
    about.trigger()
    [(kind, text)] = dialogs
    assert kind == "about"
    assert "Camera Viewer with Freeze" in text
