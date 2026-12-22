"""Pretend USB cameras, so the tests never switch on a real one."""
import numpy as np

WIDTH, HEIGHT = 1280, 720

# Colours in OpenCV's order: blue, green, red.
RED, GREEN, BLUE = (0, 0, 255), (0, 255, 0), (255, 0, 0)


def picture(shade=255):
    """A frame with four different quarters, so every flip looks different.

    Top: red, green. Bottom: blue, grey. `shade` sets the grey, which is how
    tests tell one frame from the next.
    """
    frame = np.empty((HEIGHT, WIDTH, 3), np.uint8)
    middle_y, middle_x = HEIGHT // 2, WIDTH // 2
    frame[:middle_y, :middle_x] = RED
    frame[:middle_y, middle_x:] = GREEN
    frame[middle_y:, :middle_x] = BLUE
    frame[middle_y:, middle_x:] = shade
    return frame


class CameraRig:
    """The cameras plugged in to the pretend computer."""

    def __init__(self, *indexes):
        self.pictures = {index: picture() for index in indexes}
        self.silent = set()  # cameras that open but never send a picture
        self.handles = []    # everything the app opened, oldest first

    def open(self, index, *_):
        """Stands in for cv2.VideoCapture."""
        handle = FakeCapture(self, index)
        self.handles.append(handle)
        return handle

    def point_at(self, index, frame):
        """Change what a camera sees. Also plugs the camera in if it was not."""
        self.pictures[index] = frame

    def unplug(self, *indexes):
        """Open handles stay open but reading fails, like a pulled USB cable."""
        for index in indexes:
            self.pictures.pop(index, None)

    def kill_handles(self):
        """Every open handle dies, like after the PC wakes from sleep."""
        for handle in self.handles:
            handle.release()

    @property
    def in_use(self):
        return [handle.index for handle in self.handles if handle.isOpened()]


class FakeCapture:
    """The parts of cv2.VideoCapture that the app uses."""

    def __init__(self, rig, index):
        self.rig = rig
        self.index = index
        self.settings = {}
        self._open = index in rig.pictures

    def isOpened(self):
        return self._open

    def read(self):
        sees_something = self.index in self.rig.pictures and self.index not in self.rig.silent
        if not (self._open and sees_something):
            return False, None
        return True, self.rig.pictures[self.index].copy()

    def set(self, setting, value):
        self.settings[setting] = value
        return True

    def release(self):
        self._open = False
