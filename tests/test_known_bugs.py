"""Tests for every bug in docs/KNOWN_ISSUES.md that could be reproduced.

Each test describes the CORRECT behaviour, so it makes sure a fixed bug does not
come back. The comment above it names the bug. A bug that is still open has this
line there instead:

    @known_bug("CV-00", "what goes wrong")

Its test then fails without failing the run, and pytest calls it "xfailed". Once
the bug is fixed, the test passes and pytest reports "XPASS(strict)" as a failure.
That is good news: replace the @known_bug line with a comment.
"""
from datetime import datetime
from types import SimpleNamespace

import cv2
import pytest
from PyQt5.QtCore import QPoint, QRect, Qt
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QDialog, QPushButton, QShortcut, QWidget

import CameraViewer as app
from fake_camera import HEIGHT, WIDTH, picture


def known_bug(issue, summary, raises=AssertionError):
    """`raises` makes sure the test fails because of the bug, not a typo."""
    return pytest.mark.xfail(reason=f"{issue}: {summary}", raises=raises, strict=True)


def overlay_buttons(window):
    return window.fullscreen_overlay.findChildren(QPushButton)


def top_left_on_screen(window):
    image = window.video_label.pixmap().toImage()
    return image.pixelColor(image.width() // 4, image.height() // 4).getRgb()[:3]


# --- High: the app crashes or a picture is lost ---

# CV-01
@pytest.mark.parametrize("connected", [False, True], ids=["not connected", "just connected"])
def test_space_before_the_first_picture(window, press, connected):
    if connected:
        window.connect_btn.click()
    press(Qt.Key_Space)
    assert not window.is_frozen


# CV-02
def test_save_before_the_first_picture(window, press, dialogs):
    press(Qt.Key_S, Qt.ControlModifier)
    assert dialogs == [("warning", "No frame to save!")]


# CV-03
def test_pictures_saved_in_the_same_second_are_all_kept(live, rig, folder, monkeypatch):
    class StoppedClock:
        @staticmethod
        def now():
            return datetime(2026, 1, 2, 3, 4, 5)

    monkeypatch.setattr(app, "datetime", StoppedClock)
    expected = {
        "camera_frame_20260102_030405.jpg": 255,
        "camera_frame_20260102_030405_2.jpg": 40,
        "camera_frame_20260102_030405_3.jpg": 80,
    }
    for shade in expected.values():
        rig.point_at(0, picture(shade))
        live.update_frame()
        live.save_btn.click()
    saved = {path.name: int(cv2.imread(str(path))[-50, -50, 0]) for path in folder.iterdir()}
    assert saved == pytest.approx(expected, abs=3)


class Monitor:
    """A pretend monitor with a taskbar at the bottom."""

    def __init__(self, *rectangle):
        self.rectangle = QRect(*rectangle)

    def geometry(self):
        return self.rectangle

    def availableGeometry(self):
        return self.rectangle.adjusted(0, 0, 0, -40)

    def shows(self, window):
        return self.availableGeometry().contains(window.frameGeometry())


@pytest.fixture
def monitors(monkeypatch):
    """Two pretend monitors side by side. The test screen itself is a single small one."""
    monitors = [Monitor(0, 0, 1920, 1080), Monitor(1920, 0, 1280, 800)]
    monkeypatch.setattr(QApplication, "screens", staticmethod(lambda: monitors))
    monkeypatch.setattr(QApplication, "primaryScreen", staticmethod(lambda: monitors[0] if monitors else None))
    monkeypatch.setattr(QApplication, "screenAt", staticmethod(
        lambda point: next((m for m in monitors if m.geometry().contains(point)), None)))
    return monitors


@pytest.fixture
def unplugged(live, monitors):
    """The window is on the second monitor when that is unplugged, and Windows leaves it there."""
    live.move(2000, 20)
    assert monitors.pop().shows(live)
    live.monitor_timer.stop()  # only what the test does next may bring the window back
    return live


# CV-25
def test_window_comes_back_when_its_monitor_is_unplugged(unplugged, monitors, qapp, wait_until):
    qapp.screenRemoved.emit(unplugged.screen())
    wait_until(lambda: monitors[0].shows(unplugged))


# CV-25
def test_window_comes_back_when_it_is_clicked_in_the_taskbar(unplugged, monitors, wait_until):
    other_app = QWidget()
    other_app.show()
    other_app.activateWindow()
    unplugged.monitor_timer.stop()
    unplugged.activateWindow()
    wait_until(lambda: monitors[0].shows(unplugged))


# CV-25
def test_minimized_window_comes_back_when_it_is_clicked_in_the_taskbar(unplugged, monitors, wait_until):
    unplugged.showMinimized()
    before = unplugged.geometry()
    unplugged.return_to_a_monitor()
    assert unplugged.isMinimized() and unplugged.geometry() == before, "it should wait for the click"
    unplugged.showNormal()
    wait_until(lambda: monitors[0].shows(unplugged))


# CV-25
def test_leaving_fullscreen_after_the_monitor_was_unplugged(unplugged, monitors):
    unplugged.fullscreen_btn.click()
    unplugged.exit_fullscreen()
    assert monitors[0].shows(unplugged)


# CV-25
def test_fullscreen_covers_the_monitor_that_is_left(live, monitors, monkeypatch):
    live.fullscreen_btn.click()
    monitors.pop()
    asked_for = []  # the test screen cannot show a fullscreen window in a wrong place
    monkeypatch.setattr(live, "windowHandle", lambda: SimpleNamespace(setGeometry=asked_for.append))
    live.return_to_a_monitor()
    assert asked_for == [monitors[0].geometry()]


# CV-25
def test_fullscreen_stays_fullscreen_when_qt_forgets_it(live, wait_until):
    live.fullscreen_btn.click()
    live.showNormal()  # what Qt makes of it when the window is restored where no monitor is
    wait_until(live.isFullScreen)


# CV-25
@pytest.mark.parametrize("x, y, number", [
    (1915, 60, 0),
    (2000, -60, 1),
], ids=["only its edge is on a monitor", "title bar above the monitor"])
def test_window_comes_back_if_the_mouse_cannot_grab_it(live, monitors, x, y, number):
    live.move(x, y)
    if number == 0:
        monitors.pop()
    live.return_to_a_monitor()
    assert monitors[number].shows(live)


# CV-25
@pytest.mark.parametrize("x, y", [
    (2000, 60),
    (3000, 60),
    (200, 1030),
    (-700, 60),
], ids=["on the second monitor", "mostly to the right", "only the title bar", "mostly to the left"])
def test_window_that_can_be_grabbed_stays_where_it_is(live, monitors, x, y):
    live.move(x, y)
    before = live.geometry()
    live.return_to_a_monitor()
    assert live.geometry() == before


# CV-25
def test_maximized_window_comes_back_maximized(live, monitors, qapp):
    live.move(2000, 20)
    live.showMaximized()
    monitors[:] = [Monitor(5000, 0, 1920, 1080)]  # the test screen puts every maximized window at 0, 0
    live.return_to_a_monitor()
    assert live.isMaximized()
    live.showNormal()
    qapp.processEvents()
    assert monitors[0].shows(live), "the restore button must not send it back to the missing monitor"


# CV-25
@pytest.mark.parametrize("fullscreen", [False, True], ids=["normal", "fullscreen"])
def test_open_message_box_comes_back_too(unplugged, monitors, fullscreen):
    """The app does not react to anything until the box is closed, so it must not stay out of sight."""
    if fullscreen:
        unplugged.fullscreen_btn.click()
    box = QDialog(unplugged)  # instead of a QMessageBox, which crashes Qt without a real screen
    box.open()
    box.move(2200, 200)
    unplugged.return_to_a_monitor()
    assert monitors[0].shows(box)
    box.move(100, 100)
    before = box.geometry()
    unplugged.return_to_a_monitor()
    assert box.geometry() == before, "it could already be seen"


# CV-25
def test_window_from_a_larger_monitor_is_made_to_fit(unplugged, monitors):
    unplugged.resize(3000, 1700)
    unplugged.return_to_a_monitor()
    assert unplugged.frameGeometry() == monitors[0].availableGeometry()


# CV-25
def test_no_monitor_at_all(unplugged, monitors):
    monitors.clear()
    before = unplugged.geometry()
    unplugged.return_to_a_monitor()
    assert unplugged.geometry() == before


# --- Medium: a feature does not work as described ---

# CV-22
def test_holding_a_key_down_counts_as_one_press(window):
    repeats = [shortcut.autoRepeat() for shortcut in window.findChildren(QShortcut)]
    assert repeats and not any(repeats)


# CV-04
def test_moving_the_mouse_brings_the_controls_back(live, qapp):
    live.fullscreen_btn.click()
    qapp.processEvents()
    live.hide_controls_in_fullscreen()
    assert not live.fullscreen_overlay.isVisible()
    QTest.mouseMove(live.video_label, QPoint(300, 200))
    qapp.processEvents()
    assert live.fullscreen_overlay.isVisible()
    assert live.cursor().shape() == Qt.ArrowCursor


# CV-04
def test_controls_stay_while_the_mouse_is_on_them(live, qapp):
    live.fullscreen_btn.click()
    qapp.processEvents()  # the buttons move to their place
    QTest.mouseMove(overlay_buttons(live)[0])
    live.hide_controls_in_fullscreen()  # what the timer does after 3 seconds
    assert live.fullscreen_overlay.isVisible()
    QTest.mouseMove(live.video_label, QPoint(300, 200))
    live.hide_controls_in_fullscreen()
    assert not live.fullscreen_overlay.isVisible()


# CV-04
def test_controls_fade_again_after_appearing_under_the_mouse(live, qapp):
    live.fullscreen_btn.click()
    qapp.processEvents()
    live.hide_controls_in_fullscreen()
    QTest.mouseMove(overlay_buttons(live)[0])  # exactly where a hidden button is
    assert live.fullscreen_overlay.isVisible()
    QTest.mouseMove(live.video_label, QPoint(300, 200))
    live.hide_controls_in_fullscreen()
    assert not live.fullscreen_overlay.isVisible()


# CV-05
def test_save_after_disconnecting(live, press, folder, dialogs):
    live.disconnect_btn.click()
    press(Qt.Key_S, Qt.ControlModifier)
    assert list(folder.iterdir()) == []
    assert dialogs == [("warning", "No frame to save!")]


# CV-05
def test_space_after_disconnecting(live, press):
    live.disconnect_btn.click()
    press(Qt.Key_Space)
    assert not live.is_frozen
    assert not live.timer.isActive()


# CV-05
def test_freeze_button_label_after_disconnecting(live):
    live.freeze_btn.click()
    live.disconnect_btn.click()
    assert live.freeze_btn.text() == "Freeze (Space)"


# CV-06
def test_refresh_while_connected(window):
    window.camera_combo.setCurrentText("Camera 1")
    window.connect_btn.click()
    window.update_frame()
    window.refresh_btn.click()
    window.freeze_btn.click()
    window.freeze_btn.click()
    assert window.status_label.text() == "Connected to Camera 1 - live view"


# CV-07
def test_ctrl_o_while_connected(live, press, rig):
    already_opened = len(rig.handles)
    live.freeze_btn.click()
    press(Qt.Key_O, Qt.ControlModifier)
    assert len(rig.handles) == already_opened
    assert live.is_frozen


# CV-08
def test_message_after_disconnecting(live):
    live.disconnect_btn.click()
    assert live.video_label.text() == "No camera connected"


# --- Low: looks wrong or is confusing ---

# CV-09
def test_fullscreen_without_a_camera(window, press, dialogs):
    press(Qt.Key_F11)
    assert not window.isFullScreen()
    assert dialogs == [("information", "Connect to a camera first to use fullscreen mode.")]


# CV-10
@pytest.mark.parametrize("frozen", [False, True], ids=["live", "frozen"])
def test_fullscreen_buttons_fit_their_labels(live, qapp, frozen):
    live.fullscreen_btn.click()
    qapp.processEvents()
    if frozen:
        live.freeze_btn.click()  # "Unfreeze" is the longer label
        qapp.processEvents()
    for button in overlay_buttons(live):
        assert button.width() >= button.sizeHint().width(), button.text()
    overlay, area = live.fullscreen_overlay.geometry(), live.centralWidget().rect()
    assert abs(overlay.center().x() - area.center().x()) <= 1


# CV-11
@pytest.mark.parametrize("box, expected", [
    ("flip_h_checkbox", (0, 255, 0)),
    ("flip_v_checkbox", (0, 0, 255)),
], ids=["horizontally", "vertically"])
def test_flip_while_frozen(live, folder, box, expected):
    live.freeze_btn.click()
    getattr(live, box).setChecked(True)
    live.update_frame()
    assert top_left_on_screen(live) == expected

    live.save_btn.click()
    [path] = folder.iterdir()
    blue, green, red = map(int, cv2.imread(str(path))[HEIGHT // 4, WIDTH // 4])
    assert (red, green, blue) == pytest.approx(expected, abs=5)

    live.freeze_btn.click()
    live.update_frame()
    assert top_left_on_screen(live) == expected, "the live picture must be flipped once, not twice"


# CV-12
def test_fullscreen_freeze_button_label(live, rig):
    live.freeze_btn.click()
    live.fullscreen_btn.click()
    button = overlay_buttons(live)[0]
    assert button.text() == "Unfreeze (Space)"
    button.click()
    assert button.text() == "Freeze (Space)"
    button.click()
    assert button.text() == "Unfreeze (Space)"

    rig.kill_handles()
    live.update_frame()
    assert button.text() == "Freeze (Space)", "nothing is frozen once the camera is gone"


# CV-13
def test_menu_bar_is_hidden_in_fullscreen(live, qapp):
    live.fullscreen_btn.click()
    qapp.processEvents()
    assert not live.menuBar().isVisible()
    live.exit_fullscreen()
    assert live.menuBar().isVisible()


# CV-14
def test_window_is_still_maximized_after_fullscreen(live, qapp):
    live.showMaximized()
    qapp.processEvents()
    live.fullscreen_btn.click()
    live.exit_fullscreen()
    assert live.isMaximized()


# CV-15
def test_picture_fits_a_resized_window_at_once(live, qapp):
    everything_else = live.height() - live.video_label.height()
    for height in (1000, 680):
        live.resize(live.width(), height)
        qapp.processEvents()
        live.update_frame()
        at_once = live.video_label.height()
        assert at_once == height - everything_else, "the video should get all the spare room"
        for _ in range(20):
            live.update_frame()
            qapp.processEvents()
        assert live.video_label.height() == at_once

        shown, room = live.video_label.pixmap(), live.video_label.contentsRect()
        assert shown.width() <= room.width() and shown.height() <= room.height()
        assert shown.width() == room.width() or shown.height() == room.height()


# CV-20
def test_no_camera_message_is_readable(window):
    middle = QRect(0, 0, 200, 40)
    middle.moveCenter(window.video_label.rect().center())
    image = window.video_label.grab(middle).toImage()
    brightness = {image.pixelColor(x, y).lightness() for x in range(200) for y in range(40)}
    assert max(brightness) - min(brightness) > 128


# CV-21
def test_flip_boxes_are_greyed_out_before_connecting(window, press):
    boxes = [window.flip_h_checkbox, window.flip_v_checkbox]
    assert not any(box.isEnabled() for box in boxes)
    press(Qt.Key_H, Qt.ControlModifier)
    press(Qt.Key_V, Qt.ControlModifier)
    assert not any(box.isChecked() for box in boxes), "a greyed-out box should not change"


# CV-21
def test_flip_buttons_in_fullscreen_after_losing_the_camera(live, rig):
    live.fullscreen_btn.click()
    rig.unplug(0)
    live.update_frame()
    for button in overlay_buttons(live):
        if button.text().startswith("Flip"):
            button.click()
    assert not live.flip_h_checkbox.isChecked()
    assert not live.flip_v_checkbox.isChecked()


# CV-23
def test_video_covers_the_whole_window_in_fullscreen(live, qapp):
    before = live.video_label.geometry()
    live.fullscreen_btn.click()
    qapp.processEvents()
    assert live.video_label.geometry() == live.centralWidget().rect()
    live.exit_fullscreen()
    qapp.processEvents()
    assert live.video_label.geometry() == before


# CV-24
@pytest.mark.parametrize("key, expected", [
    (Qt.Key_H, (0, 255, 0)),
    (Qt.Key_V, (0, 0, 255)),
], ids=["horizontally", "vertically"])
def test_flip_and_freeze_before_the_next_picture(live, press, key, expected):
    press(key, Qt.ControlModifier)
    press(Qt.Key_Space)
    live.update_frame()
    assert top_left_on_screen(live) == expected
