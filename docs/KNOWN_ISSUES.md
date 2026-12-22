# Known issues

This list started with the first full code review on 2026-12-22. The `docs-updater` agent keeps it current after every code change.

**4 open, all low. 21 fixed: 20 found by the first code review, 1 reported by the user.**

| ID | What goes wrong | Severity | Waits for |
|---|---|---|---|
| [CV-16](#cv-16) | Pictures are saved wherever the app was started | Low | A decision: which folder? |
| [CV-17](#cv-17) | One missed picture drops the connection | Low | A try with a real camera |
| [CV-18](#cv-18) | The window hangs while a camera is slow | Low | A decision: worth a larger change? |
| [CV-19](#cv-19) | Two harmless leftovers in the code | Low | Nothing |

**High**: the app crashes or a picture is lost. **Medium**: a feature does not work as described. **Low**: looks wrong or is confusing.

## Open

These four come from reading the code and have no test. Line numbers refer to `CameraViewer.py`.

### CV-16
**Pictures are saved wherever the app was started**

- **What happens:** files land in the current folder, usually next to the `.exe`, and the message shows only the file name. If that folder is read-only, saving fails.
- **Cause:** `save_frame` (line 338) uses a file name without a folder.
- **Needs a decision:** always save to one place such as `Pictures\CameraViewer`, or ask the user. Do not give such a path to `cv2.imwrite`: if it contains non-English letters, for example in the user name, OpenCV reports success but writes a garbled file name. Use `cv2.imencode` and write the bytes with Python.

### CV-17
**One missed picture drops the connection**

- **What happens:** the app disconnects as soon as the camera fails to deliver a single picture. That is right for a pulled cable, but some cameras may skip one now and then. Not seen with a real camera yet.
- **Cause:** `update_frame` (line 256) does not try again.
- **Fix:** disconnect only after several misses in a row. Try it with a real camera that goes away: each failed attempt can take time, and the window does not react meanwhile.

### CV-18
**The window hangs while a camera is slow**

- **What happens:** at the start, on Refresh, on Connect and after sleep, the window does not react until the camera answers. At the start the app tries camera numbers 0 to 5 before its window appears. How long that takes was not measured, because it would switch on the real camera.
- **Cause:** all camera calls run on the same thread as the window (lines 70, 183, 204 and 256).
- **Fix:** show the window first and search afterwards. The complete fix is a separate thread for the camera, which is the largest change on this list.

### CV-19
**Two harmless leftovers in the code**

- The hint with the shortcuts (line 137) is replaced by the search result before anyone can read it.
- The message "OpenCV not found" (line 556) can never appear, because the import at the top of the file fails first.

## Fixed

CV-01 to CV-24, except the open ones, come from the first code review. Each was reproduced with a pretend camera before it was fixed. CV-25 was reported by the user and reproduced with a pretend second monitor; a real monitor has not been unplugged with the fix yet. Each fixed bug has at least one test in `tests/test_known_bugs.py` that fails if the bug comes back.

### 2026-12-22

| ID | What went wrong | Severity | What it does now |
|---|---|---|---|
| CV-01 | Space before the first picture crashed the app | High | Nothing happens until there is a picture |
| CV-02 | Ctrl+S before the first picture crashed the app | High | Says "No frame to save!" |
| CV-03 | Pictures saved within the same second overwrote each other | High | The next one gets `_2`, then `_3` |
| CV-04 | Fullscreen buttons never came back once they faded out | Medium | They return when the mouse moves, and stay while it is on them |
| CV-05 | The last picture stayed behind after disconnecting and could be saved as if it were new | Medium | Disconnecting clears it and resets the Freeze button |
| CV-06 | Refresh while connected made the app name the wrong camera | Medium | Refresh is greyed out while connected |
| CV-07 | Ctrl+O while connected opened the camera a second time | Medium | Nothing happens while a camera is connected |
| CV-08 | The video area went black after disconnecting | Medium | Says "No camera connected" |
| CV-09 | F11 without a camera opened an empty fullscreen window | Low | Asks you to connect a camera first |
| CV-10 | The labels on the fullscreen buttons were cut off | Low | The bar is as wide as its buttons need |
| CV-11 | Flipping did nothing while the picture was frozen | Low | The frozen picture flips at once |
| CV-12 | The fullscreen freeze button never said "Unfreeze" | Low | Both freeze buttons always show the same label |
| CV-13 | The menu bar stayed visible in fullscreen | Low | Hidden in fullscreen |
| CV-14 | A maximized window was no longer maximized after fullscreen | Low | It is maximized again |
| CV-15 | The picture took seconds to fill an enlarged window, and its edge was hidden behind the border | Low | It fits at once, without being cut off |
| CV-20 | "No camera connected" was black text on a black background | Low | White text |
| CV-21 | The flip boxes could be used before connecting, but not after disconnecting, and their shortcuts worked even then | Low | Greyed out, shortcuts included, whenever no camera is connected |
| CV-22 | Holding a key down repeated it: Space flickered between frozen and live, Ctrl+S saved over and over | Medium | A held key counts as one press |
| CV-23 | A light grey frame surrounded the picture in fullscreen | Low | The picture uses the whole screen |
| CV-24 | Flipping and then freezing at once gave a frozen picture that was not flipped, although the box was ticked | Low | The frozen picture matches the flip boxes |
| CV-25 | After a second monitor or projector was unplugged, the window could not be brought up until the app was restarted. Reported by the user | Medium | The window comes back to a monitor that is still there, by itself or with a click in the taskbar, and stays fullscreen or maximized |
