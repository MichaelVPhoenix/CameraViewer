"""Finding cameras, connecting, disconnecting, and losing the connection."""
import cv2
import numpy as np
import pytest

from fake_camera import picture


def listed(window):
    combo = window.camera_combo
    return [combo.itemText(i) for i in range(combo.count())]


# --- Finding cameras ---

def test_lists_every_working_camera(window):
    assert listed(window) == ["Camera 0", "Camera 1"]
    assert window.status_label.text() == "Found 2 camera(s)"


def test_leaves_out_a_camera_that_sends_no_picture(window, rig):
    rig.silent.add(0)
    window.refresh_btn.click()
    assert listed(window) == ["Camera 1"]


def test_refresh_finds_a_camera_plugged_in_later(window, rig):
    rig.point_at(5, picture())
    window.refresh_btn.click()
    assert listed(window) == ["Camera 0", "Camera 1", "Camera 5"]


def test_searching_lets_go_of_every_camera(window, rig):
    assert rig.handles, "the search should have opened some cameras"
    assert rig.in_use == []


def test_no_camera_at_all(window, rig, dialogs):
    rig.unplug(0, 1)
    window.refresh_btn.click()
    assert listed(window) == ["No cameras found"]
    assert window.status_label.text() == "No cameras detected"

    window.connect_btn.click()
    assert dialogs == [("warning", "No cameras available!")]
    assert window.camera is None


# --- Connecting and disconnecting ---

def test_connects_to_the_camera_that_was_picked(window, rig):
    rig.point_at(1, picture(shade=60))
    window.camera_combo.setCurrentText("Camera 1")
    window.connect_btn.click()
    window.update_frame()

    assert rig.in_use == [1]
    assert window.status_label.text() == "Connected to Camera 1"
    assert np.array_equal(window.current_frame, picture(shade=60))


def test_asks_the_camera_for_720p_at_30_fps(live):
    assert live.camera.settings == {
        cv2.CAP_PROP_FRAME_WIDTH: 1280,
        cv2.CAP_PROP_FRAME_HEIGHT: 720,
        cv2.CAP_PROP_FPS: 30,
    }


def test_buttons_follow_the_connection(window):
    needs_camera = [window.disconnect_btn, window.freeze_btn, window.save_btn, window.fullscreen_btn,
                    window.flip_h_checkbox, window.flip_v_checkbox]
    needs_no_camera = [window.connect_btn, window.camera_combo, window.refresh_btn]

    def enabled(widgets):
        return {widget.isEnabled() for widget in widgets}

    assert (enabled(needs_camera), enabled(needs_no_camera)) == ({False}, {True})
    window.connect_btn.click()
    assert (enabled(needs_camera), enabled(needs_no_camera)) == ({True}, {False})
    window.disconnect_btn.click()
    assert (enabled(needs_camera), enabled(needs_no_camera)) == ({False}, {True})


def test_camera_unplugged_before_connecting(window, rig, dialogs):
    rig.unplug(0)
    window.connect_btn.click()
    assert dialogs == [("critical", "Failed to open camera 0")]
    assert window.camera is None
    assert window.connect_btn.isEnabled()
    assert not window.timer.isActive()


def test_disconnect_lets_go_of_the_camera(live, rig):
    live.disconnect_btn.click()
    assert rig.in_use == []
    assert live.camera is None
    assert not live.timer.isActive()
    assert live.status_label.text() == "Disconnected from camera"


def test_closing_the_window_lets_go_of_the_camera(live, rig):
    live.close()
    assert rig.in_use == []


# --- Losing the camera ---

@pytest.fixture(params=["cable pulled", "PC woke from sleep"])
def lost(request, live, rig):
    if request.param == "cable pulled":
        rig.unplug(0)
        live.update_frame()
        assert live.status_label.text() == "Camera feed unavailable. Please reconnect."
    else:
        rig.kill_handles()
        live.update_frame()
        assert live.status_label.text() == "Camera connection lost. Please reconnect."
    return live


def test_losing_the_camera_disconnects(lost, rig):
    assert lost.camera is None
    assert rig.in_use == []
    assert not lost.timer.isActive()
    assert lost.connect_btn.isEnabled()


def test_can_reconnect_after_losing_the_camera(lost, rig):
    rig.point_at(0, picture(shade=90))
    lost.connect_btn.click()
    lost.update_frame()
    assert np.array_equal(lost.current_frame, picture(shade=90))
