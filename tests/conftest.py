"""Shared test setup.

Every test runs with a pretend camera, no visible window, no real clipboard, no
blocking dialogs, and an empty temporary folder to save into.
"""
import os
import sys
import time

os.environ["QT_QPA_PLATFORM"] = "offscreen"  # must be set before Qt loads

import cv2
import pytest
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QCursor, QFontDatabase
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QMessageBox

from CameraViewer import CameraViewer
from fake_camera import CameraRig


class SlotErrors(list):
    """Errors raised inside button, shortcut and timer handlers.

    PyQt5 closes the whole program when a handler raises. Collecting the errors
    instead turns "the app crashed" into an ordinary failing test.
    """

    def check(self):
        if self:
            first = self[0]
            self.clear()
            raise first


@pytest.fixture(autouse=True)
def slot_errors(monkeypatch):
    errors = SlotErrors()
    monkeypatch.setattr(sys, "excepthook", lambda kind, error, trace: errors.append(error))
    yield errors
    errors.check()


@pytest.fixture(autouse=True)
def rig(monkeypatch):
    """Cameras 0 and 1 are plugged in. No test can reach a real camera."""
    rig = CameraRig(0, 1)
    monkeypatch.setattr(cv2, "VideoCapture", rig.open)
    return rig


@pytest.fixture(autouse=True)
def dialogs(monkeypatch):
    """Message boxes would wait for a click forever, so just write them down."""
    shown = []
    for kind in ("about", "critical", "information", "warning"):
        def record(parent, title, text, *_, kind=kind):
            shown.append((kind, text))
        monkeypatch.setattr(QMessageBox, kind, staticmethod(record))
    return shown


@pytest.fixture(autouse=True)
def folder(monkeypatch, tmp_path):
    """The app saves into the current folder. Give each test its own."""
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.fixture(scope="session")
def qapp():
    app = QApplication([])
    # Without a visible screen, Qt has no fonts: text stays invisible and buttons get odd sizes.
    font = os.path.join(os.environ["WINDIR"], "Fonts", "segoeui.ttf")
    assert QFontDatabase.addApplicationFont(font) != -1, f"cannot load {font}"
    return app


@pytest.fixture
def window(qapp, rig, dialogs, slot_errors):
    """The app as it looks right after starting."""
    QCursor.setPos(0, 0)  # the pretend mouse starts in the corner, away from every button
    window = CameraViewer()
    window.show()
    qapp.processEvents()
    yield window
    window.exit_fullscreen()
    window.close()
    window.timer.stop()
    window.monitor_timer.stop()
    window.deleteLater()


@pytest.fixture
def live(window):
    """The app connected to camera 0, with a picture on screen."""
    window.connect_btn.click()
    window.update_frame()
    return window


@pytest.fixture
def wait_until(qapp):
    """Let the app run until something has happened. Waiting for a fixed time instead
    would make the tests fail now and then on a busy computer."""
    def wait_until(condition, seconds=10):
        deadline = time.monotonic() + seconds
        while not condition():
            assert time.monotonic() < deadline, f"did not happen within {seconds} seconds"
            QTest.qWait(10)
    return wait_until


@pytest.fixture
def press(window, slot_errors):
    """Press a key the way a user would, so shortcuts are really exercised."""
    def press(key, modifier=Qt.NoModifier):
        QTest.keyClick(window, key, modifier)
        slot_errors.check()
    return press
