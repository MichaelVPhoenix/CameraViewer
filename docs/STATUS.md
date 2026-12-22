# Where the project stands

Last updated: 2026-12-22

**In short:** everything CameraViewer 1.0 promises works in the tests: connecting, freezing, flipping, saving and fullscreen. The window now also comes back when its monitor or projector is unplugged, but only a pretend monitor has tested that. 21 bugs are fixed: 20 found by the first full code review, three of them serious, and 1 reported by the user. Four small problems are open.

**Next step:** try the new `.exe` with a real camera, and unplug a real second monitor or projector while the app is on it.

## What works

| Feature | State |
|---|---|
| Find, connect and disconnect a camera | Works |
| Camera lost (cable pulled, PC was asleep) | Works. The app disconnects, says so, and can connect again |
| Freeze and unfreeze | Works |
| Flip | Works, on the live and on the frozen picture |
| Save as `.jpg` and copy to the clipboard | Works. Pictures land in the folder the app was started from |
| Fullscreen | Works |
| Keyboard shortcuts | Work |
| Second monitor or projector unplugged | Works. The window comes back to a monitor that is still there |

"Works" means that the automatic tests check it with a pretend camera and pretend monitors. This version has not been tried with a real camera or a real mouse yet, and nobody has unplugged a real monitor or projector with it.

## Open problems

4 open, all low. Details are in [KNOWN_ISSUES.md](KNOWN_ISSUES.md).

| ID | Problem | Waits for |
|---|---|---|
| CV-16 | Pictures are saved wherever the app was started | A decision: which folder? |
| CV-17 | One missed picture drops the connection | A try with a real camera |
| CV-18 | The window hangs while a camera is slow | A decision: worth a larger change? |
| CV-19 | Two harmless leftovers in the code | Nothing |

## Tests

99 tests, all pass (2026-12-22). They take 5 to 10 seconds.

They cannot tell how a real camera or a real unplugged monitor behaves, how fast the app is, or whether the finished `.exe` works.

## The .exe

`CameraViewer.exe` and `dist\CameraViewer.exe` are the same file, built on 2026-12-22 with all 21 fixes. It was started once without a camera: the window opens, reacts and closes. The version before it is kept as `CameraViewer_old_2025-09-25.exe`.

Changes to the code reach the `.exe` only when it is built again. [README.md](../README.md) says how. That replaces `dist\CameraViewer.exe`; copy it over the one in the project folder afterwards.

## Recent changes

### 2026-12-22, unplugged monitor

- **Fixed (CV-25, reported by the user):** after a second monitor or projector was unplugged, the window could not be brought up, and the app had to be closed and started again. Now the window comes back by itself after a moment, or at the latest with a click in the taskbar. Fullscreen stays fullscreen and maximized stays maximized. A minimized window waits for the click. An open message box comes back too.
- **Review:** it found two flaws in the first version of this fix, both fixed before it was finished. A maximized window came back broken and could be sent back to the missing monitor. An open message box stayed behind, out of sight, and blocked the app.
- **Not tried yet:** a real monitor or projector. The fix was checked with the tests and with real Windows windows and a pretend second monitor.
- **New `.exe`:** built from this version, so it has this fix and the 20 before it.

### 2026-12-22

- **Bugs:** first full code review. All 20 bugs that could be reproduced are fixed. The serious ones: Space or Ctrl+S before the first picture crashed the app, and two pictures saved within one second overwrote each other. The last ones found and fixed: a light frame around the picture in fullscreen, a frozen picture that did not match a flip made just before, a held key counting many times, and flip shortcuts that worked without a camera. The review also caught that one of the new fixes could leave the fullscreen buttons on screen for good; that is fixed too.
- **Tests:** the project has automatic tests for the first time.
- **Automatic checks:** after every code change, Claude Code reviews the code, fixes what has to be fixed, runs the tests, and updates these documents, always in this order.
- **Documentation:** this page, the list of known issues, and a description of how the code works.

### 2025-09-25

- The app no longer freezes after the PC was asleep.
- New Refresh button.

### 2025-08-28

- First version.

## Where things are

| Place | What it is |
|---|---|
| `CameraViewer.py` | The whole app |
| `tests/` | The automatic tests |
| `docs/` | This page, [the known issues](KNOWN_ISSUES.md) and [how the code works](ARCHITECTURE.md) |
| `.claude/` | The agents and the script that runs them in the right order |
| `CameraViewer.spec` | The recipe for building the `.exe` |
