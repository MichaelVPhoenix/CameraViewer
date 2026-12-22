"""Fullscreen mode and its on-screen controls."""
import pytest
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QPushButton


@pytest.fixture
def fullscreen(live, qapp):
    live.fullscreen_btn.click()
    qapp.processEvents()
    return live


def click(window, label):
    """Click one of the on-screen fullscreen buttons."""
    [button] = [b for b in window.fullscreen_overlay.findChildren(QPushButton) if b.text() == label]
    button.click()


def ordinary_controls(window):
    return [window.camera_label, window.camera_combo, window.refresh_btn, window.connect_btn,
            window.flip_h_checkbox, window.flip_v_checkbox, window.freeze_btn, window.save_btn,
            window.fullscreen_btn, window.disconnect_btn, window.status_label]


def test_shows_only_the_video_and_the_overlay(fullscreen):
    assert fullscreen.isFullScreen()
    assert fullscreen.video_label.isVisible()
    assert fullscreen.fullscreen_overlay.isVisible()
    assert not any(widget.isVisible() for widget in ordinary_controls(fullscreen))


def test_leaving_puts_everything_back(live, qapp):
    before = live.geometry()
    live.fullscreen_btn.click()
    qapp.processEvents()
    live.exit_fullscreen()
    qapp.processEvents()

    assert not live.isFullScreen()
    assert live.geometry() == before
    assert all(widget.isVisible() for widget in ordinary_controls(live))
    assert not hasattr(live, "fullscreen_overlay")
    assert not live.mouse_timer.isActive()


def test_overlay_sits_at_the_bottom_centre(fullscreen):
    overlay, area = fullscreen.fullscreen_overlay.geometry(), fullscreen.centralWidget().rect()
    assert abs(overlay.center().x() - area.center().x()) <= 1
    assert area.bottom() - overlay.bottom() == 50


def test_overlay_and_pointer_hide_after_a_while(live, wait_until):
    live.mouse_hide_delay = 50
    live.fullscreen_btn.click()
    wait_until(lambda: not live.fullscreen_overlay.isVisible())
    assert live.cursor().shape() == Qt.BlankCursor

    live.exit_fullscreen()
    assert live.cursor().shape() == Qt.ArrowCursor


def test_overlay_freeze(fullscreen):
    click(fullscreen, "Freeze (Space)")
    assert fullscreen.is_frozen


def test_overlay_save(fullscreen, folder):
    click(fullscreen, "Save (Ctrl+S)")
    assert len(list(folder.iterdir())) == 1


def test_overlay_flips(fullscreen):
    click(fullscreen, "Flip H (Ctrl+H)")
    assert (fullscreen.flip_horizontal, fullscreen.flip_vertical) == (True, False)
    click(fullscreen, "Flip V (Ctrl+V)")
    assert (fullscreen.flip_horizontal, fullscreen.flip_vertical) == (True, True)


def test_overlay_exit(fullscreen):
    click(fullscreen, "Exit (Esc)")
    assert not fullscreen.isFullScreen()


def test_losing_the_camera_does_not_trap_you_in_fullscreen(fullscreen, rig):
    rig.unplug(0)
    fullscreen.update_frame()
    fullscreen.exit_fullscreen()
    assert not fullscreen.isFullScreen()
    assert fullscreen.status_label.isVisible()
    assert fullscreen.status_label.text() == "Camera feed unavailable. Please reconnect."
