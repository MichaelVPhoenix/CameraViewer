"""What is on screen: colours, shape, freezing and flipping."""
import numpy as np
import pytest

from fake_camera import picture


def quarters(window):
    """Colours in the middle of each quarter of the picture on screen:
    top left, top right, bottom left, bottom right."""
    image = window.video_label.pixmap().toImage()
    names = {(255, 0, 0): "red", (0, 255, 0): "green", (0, 0, 255): "blue"}
    colours = []
    for y in (image.height() // 4, image.height() * 3 // 4):
        for x in (image.width() // 4, image.width() * 3 // 4):
            red, green, blue, _ = image.pixelColor(x, y).getRgb()
            colours.append(names.get((red, green, blue), f"grey {red}"))
    return colours


# --- Showing the picture ---

def test_colours_are_shown_correctly(live):
    assert quarters(live) == ["red", "green", "blue", "grey 255"]


def test_picture_is_not_stretched(live):
    pixmap, area = live.video_label.pixmap(), live.video_label
    assert pixmap.width() / pixmap.height() == pytest.approx(1280 / 720, abs=0.01)
    assert pixmap.width() <= area.width() and pixmap.height() <= area.height()


def test_picture_keeps_updating_by_itself(live, rig, wait_until):
    rig.point_at(0, picture(shade=40))
    wait_until(lambda: quarters(live)[3] == "grey 40")


@pytest.mark.parametrize("nothing", [None, np.empty((0, 0, 3), np.uint8)], ids=["None", "empty"])
def test_ignores_an_empty_frame(live, nothing):
    live.display_frame(nothing)
    assert quarters(live) == ["red", "green", "blue", "grey 255"]


# --- Freezing ---

def test_freeze_holds_the_picture_and_unfreeze_resumes(live, rig):
    live.freeze_btn.click()
    rig.point_at(0, picture(shade=40))
    live.update_frame()
    assert quarters(live)[3] == "grey 255"
    assert live.freeze_btn.text() == "Unfreeze (Space)"
    assert live.status_label.text() == "Image frozen - click Unfreeze to resume"

    live.freeze_btn.click()
    live.update_frame()
    assert quarters(live)[3] == "grey 40"
    assert live.freeze_btn.text() == "Freeze (Space)"
    assert live.status_label.text() == "Connected to Camera 0 - live view"


def test_reconnecting_starts_live(live, rig):
    live.freeze_btn.click()
    live.disconnect_btn.click()
    rig.point_at(0, picture(shade=40))
    live.connect_btn.click()
    live.update_frame()
    assert quarters(live)[3] == "grey 40"


# --- Flipping ---

@pytest.mark.parametrize("horizontal, vertical, expected", [
    (False, False, ["red", "green", "blue", "grey 255"]),
    (True, False, ["green", "red", "grey 255", "blue"]),
    (False, True, ["blue", "grey 255", "red", "green"]),
    (True, True, ["grey 255", "blue", "green", "red"]),
])
def test_flips(live, horizontal, vertical, expected):
    live.flip_h_checkbox.setChecked(horizontal)
    live.flip_v_checkbox.setChecked(vertical)
    live.update_frame()
    assert quarters(live) == expected


def test_flip_can_be_undone(live):
    live.flip_h_checkbox.setChecked(True)
    live.update_frame()
    live.flip_h_checkbox.setChecked(False)
    live.update_frame()
    assert quarters(live) == ["red", "green", "blue", "grey 255"]
