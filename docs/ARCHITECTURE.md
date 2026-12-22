# How the code works

For anyone who wants to change CameraViewer. What works today and what does not is in [STATUS.md](STATUS.md).

## In short

All code is in `CameraViewer.py`: one window class, `CameraViewer`, and a `main()` that opens it. While a camera is connected, a timer fires about 30 times per second. Each time, the app takes one picture, flips it if asked, and shows it.

```
camera ──► apply_flips ──► display_frame ──► screen
                │
                └──► current_frame ──► save_frame ──► .jpg file and clipboard
                          │
                          └── copied on freeze ──► frozen_frame
```

## The three situations

```
                 connect                 freeze
Disconnected ──────────────► Live ◄──────────────► Frozen
      ▲                       │        unfreeze       │
      └───────────────────────┴───────────────────────┘
                 disconnect, or the camera is lost
```

| Situation | `camera` | `timer` | `current_frame` | `is_frozen` |
|---|---|---|---|---|
| Disconnected | `None` | stopped | `None` | `False` |
| Live | open | running | the last picture | `False` |
| Frozen | open | running, shows the same picture again | the last picture before freezing | `True` |

Fullscreen is separate. It only changes how the window looks and can be combined with Live and Frozen. If the camera is lost in fullscreen, the window stays fullscreen and says "No camera connected".

## What happens when

| When | Method | What it does |
|---|---|---|
| The app starts | `__init__` | Builds the window, connects buttons and shortcuts, searches for cameras |
| Start, or Refresh | `find_cameras` | Tries camera numbers 0 to 5 and lists those that deliver a picture |
| Connect | `connect_camera` | Opens the camera, asks for 1280×720 at 30 pictures per second, starts the timer |
| Every 33 ms | `update_frame` | Reads, flips and shows a picture. Disconnects if the camera is gone |
| Freeze | `toggle_freeze` | Copies `current_frame` to `frozen_frame`, or goes back to live |
| Flip | `toggle_flip_horizontal`, `toggle_flip_vertical` | Remember the setting for the next pictures, and flip `current_frame` and a frozen picture at once |
| Save | `save_frame` | Writes `camera_frame_<date>_<time>.jpg` to the current folder, with `_2`, `_3` and so on if the name is taken, and copies the picture to the clipboard |
| Disconnect | `disconnect_camera` | Stops the timer, lets go of the camera, forgets the pictures, resets the buttons. Also used when the camera is lost and when the window closes |
| Fullscreen | `enter_fullscreen`, `exit_fullscreen` | Hides the menu bar, the normal controls, the border and the margins, creates the overlay with five buttons, then undoes it all |
| A monitor is removed, or the window is activated or changes state | `check_monitor_soon` | Starts `monitor_timer`, which runs once after 300 ms. Qt reports a removed monitor with `screenRemoved`; the other two arrive in `changeEvent` |
| `monitor_timer` fires, or fullscreen ends in a window that was not maximized | `return_to_a_monitor` | Moves a window that `can_be_grabbed` says is out of reach to a monitor that is there, shrinking it if needed. A fullscreen window covers that monitor. An open message box comes back too. A minimized window is left alone |
| Mouse moves in fullscreen | `mouseMoveEvent` | Shows the overlay and restarts the 3-second timer |
| 3 seconds without movement | `hide_controls_in_fullscreen` | Hides the overlay and the mouse pointer, unless the mouse is on the overlay |

## What the window remembers

| Attribute | Meaning |
|---|---|
| `camera` | The open camera (`cv2.VideoCapture`), or `None` |
| `timer` | Calls `update_frame` every 33 ms |
| `current_frame` | The last picture, already flipped. `None` until the first one arrives, and after disconnecting |
| `frozen_frame`, `is_frozen` | The held picture, and whether one is held |
| `flip_horizontal`, `flip_vertical` | Set by the two check boxes |
| `is_fullscreen`, `normal_geometry`, `was_maximized`, `normal_margins`, `_hidden_widgets` | What `exit_fullscreen` needs to put things back |
| `fullscreen_overlay`, `overlay_freeze_btn` | The fullscreen buttons, and the freeze button among them. The overlay exists only while in fullscreen |
| `mouse_timer` | Hides the overlay and the mouse pointer after 3 seconds |
| `monitor_timer` | Waits 300 ms, then calls `return_to_a_monitor`, so that Windows can finish moving windows first |

## Good to know before you change something

- **An error in a button, shortcut or timer handler closes the whole app.** PyQt5 ends the program. Check for `None` first.
- **Shortcuts work even when their button is greyed out.** Every handler has to check the situation itself, or call the button's `click`, which does nothing while the button is greyed out.
- **A held key repeats about 30 times per second** unless the shortcut is told not to. `setup_shortcuts` does that for all of them at the end.
- **There is only one thread.** While a camera call takes time, the window does not react.
- **There are two freeze buttons**, the normal one and the one in fullscreen. Change their label only with `set_freeze_label`.
- **`video_label` shows either text or a picture.** Setting one erases the other.
- **Make a maximized window normal before you move it,** then maximize it again. Otherwise Qt and Windows no longer agree on whether it is maximized. `return_to_a_monitor` does this.
- **A real `QMessageBox` crashes Qt in the tests,** which have no real screen. The test for an open message box uses a plain `QDialog`.
- **Mouse movement travels from the video up to the window.** Every widget on the way needs mouse tracking switched on, or the movement stops there.
- **Do not use `underMouse()` for the overlay.** It can stay true after the mouse has left, when the overlay appeared right under it. `hide_controls_in_fullscreen` compares positions instead.
- **OpenCV stores colours as blue-green-red, Qt as red-green-blue.** `display_frame` and `save_frame` convert. They also call `.copy()` on the `QImage`, which otherwise would point to memory that is reused.

## Tests

`.venv\Scripts\python.exe -m pytest` runs everything in 5 to 10 seconds. The tests use the real window, but Qt draws it in memory, and `tests/fake_camera.py` stands in for the camera. Nothing appears on screen, and your camera and clipboard are not touched.

| File in `tests/` | What it covers |
|---|---|
| `test_camera.py` | Finding, connecting, disconnecting, losing the camera |
| `test_picture.py` | Colours, proportions, freezing, flipping |
| `test_save.py` | The file, the clipboard, errors while saving |
| `test_fullscreen.py` | Fullscreen and its buttons |
| `test_shortcuts.py` | Every keyboard shortcut |
| `test_app_start.py` | Starting the real program, the About box |
| `test_known_bugs.py` | Every bug in [KNOWN_ISSUES.md](KNOWN_ISSUES.md) that could be reproduced, so that it does not come back |
| `conftest.py`, `fake_camera.py` | Shared setup and the pretend camera |

A bug that is not fixed yet can have a test as well. It is marked with `@known_bug` and shows up as `xfailed`, which is expected. Once you fix the bug, pytest reports `XPASS(strict)` as a failure. Replace the `@known_bug` line with a comment, and the test guards the fix from then on. At the moment no test is marked.

## Automatic checks with Claude Code

Every code update goes through these steps, always in this order:

1. **Review:** the `code-reviewer` agent looks for bugs. It lists what must be fixed now and what can wait.
2. **Fixes:** Claude fixes what must be fixed, and the reviewer looks again, until nothing is left. Claude asks you if a fix needs your decision.
3. **Tests:** only now may the `test-runner` agent run the tests. If one fails, the cause is fixed and the review comes first again.
4. **Documents:** the `docs-updater` agent brings these documents up to date.

The agents are in `.claude/agents/`. `.claude/settings.json` connects them to `.claude/hooks/after_update.py`, which enforces the order:

- It recognises a version of the code by the content of the source files. A report counts only for the version the agent looked at, so after any change the review comes first again.
- It refuses to start `test-runner` until the review of the current version ends with `MUST FIX: 0`, and `docs-updater` until the tests have passed too.
- When Claude wants to finish while a step is missing, it is sent back, up to three times per step. After that you get a message instead.

This also catches changes you made outside Claude, for example in PyCharm, the next time you use Claude in this project. Changes to the documents do not start it.

To run the tests yourself at any time, use the command above. To switch the automatic checks off, delete the `hooks` part of `.claude/settings.json`. What each agent checked is noted in `.git/after-update/`, so it counts in every worktree of the project. You can delete that folder at any time; the next update then starts with a review.
