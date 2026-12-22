"""Every keyboard shortcut promised in the README."""
from PyQt5.QtCore import Qt


def test_ctrl_o_connects_and_ctrl_d_disconnects(window, press):
    press(Qt.Key_O, Qt.ControlModifier)
    assert window.camera is not None
    press(Qt.Key_D, Qt.ControlModifier)
    assert window.camera is None


def test_space_freezes_and_unfreezes(live, press):
    press(Qt.Key_Space)
    assert live.is_frozen
    press(Qt.Key_Space)
    assert not live.is_frozen


def test_space_freezes_once_even_when_the_freeze_button_has_focus(live, press):
    """Space also clicks a focused button. Doing both would cancel out."""
    live.freeze_btn.setFocus()
    press(Qt.Key_Space)
    assert live.is_frozen


def test_ctrl_s_saves(live, press, folder):
    press(Qt.Key_S, Qt.ControlModifier)
    assert len(list(folder.glob("camera_frame_*.jpg"))) == 1


def test_ctrl_h_and_ctrl_v_flip(live, press):
    press(Qt.Key_H, Qt.ControlModifier)
    assert (live.flip_horizontal, live.flip_vertical) == (True, False)
    press(Qt.Key_V, Qt.ControlModifier)
    assert (live.flip_horizontal, live.flip_vertical) == (True, True)
    press(Qt.Key_H, Qt.ControlModifier)
    assert (live.flip_horizontal, live.flip_vertical) == (False, True)


def test_f11_toggles_fullscreen(live, press):
    press(Qt.Key_F11)
    assert live.isFullScreen()
    press(Qt.Key_F11)
    assert not live.isFullScreen()


def test_esc_leaves_fullscreen_and_does_nothing_otherwise(live, press):
    press(Qt.Key_Escape)
    assert live.isVisible() and live.camera is not None
    press(Qt.Key_F11)
    press(Qt.Key_Escape)
    assert not live.isFullScreen()
