"""Saving a frame to disk and to the clipboard."""
import re

import cv2
import numpy as np
import pytest
from PyQt5.QtWidgets import QApplication

from fake_camera import picture


def saved_picture(folder):
    """The one saved file, read back. Fails if there is not exactly one."""
    [path] = folder.iterdir()
    return cv2.imread(str(path))


def same(actual, expected):
    """JPEG changes pixels slightly, most of all along sharp edges."""
    return actual.shape == expected.shape and np.abs(actual.astype(int) - expected).mean() < 2


def test_saves_the_current_picture(live, folder):
    live.save_btn.click()
    assert same(saved_picture(folder), picture())


def test_file_is_named_after_the_time_and_reported(live, folder):
    live.save_btn.click()
    [path] = folder.iterdir()
    assert re.fullmatch(r"camera_frame_\d{8}_\d{6}\.jpg", path.name)
    assert live.status_label.text() == f"Frame saved as {path.name} and copied to clipboard"


def test_saves_the_frozen_picture_not_a_newer_one(live, rig, folder):
    live.freeze_btn.click()
    rig.point_at(0, picture(shade=40))
    live.update_frame()
    live.save_btn.click()
    assert same(saved_picture(folder), picture())


def test_saves_what_is_on_screen_when_flipped(live, folder):
    live.flip_h_checkbox.setChecked(True)
    live.update_frame()
    live.save_btn.click()
    assert same(saved_picture(folder), np.fliplr(picture()))


def test_copies_the_picture_to_the_clipboard(live):
    QApplication.clipboard().clear()
    live.save_btn.click()
    copied = QApplication.clipboard().image()
    assert (copied.width(), copied.height()) == (1280, 720)
    assert copied.pixelColor(10, 10).getRgb()[:3] == (255, 0, 0)


def test_says_so_when_the_file_cannot_be_written(live, dialogs, monkeypatch):
    monkeypatch.setattr(cv2, "imwrite", lambda *_: False)
    before = live.status_label.text()
    live.save_btn.click()
    assert dialogs == [("critical", "Failed to save frame!")]
    assert live.status_label.text() == before


@pytest.mark.parametrize("frozen", [False, True], ids=["live", "frozen"])
def test_saving_does_not_disturb_the_view(live, frozen):
    if frozen:
        live.freeze_btn.click()
    live.save_btn.click()
    assert live.is_frozen == frozen
    assert live.timer.isActive()
