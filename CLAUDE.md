# CameraViewer

Windows desktop app (PyQt5 + OpenCV) that shows a USB camera and can freeze, flip, save and go fullscreen. All app code is in `CameraViewer.py`.

- Where the project stands: `docs/STATUS.md`
- Open bugs: `docs/KNOWN_ISSUES.md`
- How the code works: `docs/ARCHITECTURE.md`

## Commands

- Tests: `.venv/Scripts/python.exe -m pytest` (5 to 10 seconds)
- Start the app: `.venv/Scripts/python.exe CameraViewer.py`. This switches on the real camera, so ask the user first.
- Always use `.venv`. The other Pythons on this computer cannot run the app. Setup is described in `README.md`. A Git worktree has no `.venv`; use the one in the main folder, which `git worktree list` shows first.

## After every code change

The user wants this order, one step at a time:

1. Run the `code-reviewer` agent.
2. Fix everything it lists under "Must fix", then run it again with a list of what you fixed. Repeat until it reports `MUST FIX: 0`.
   - Ask the user first if a fix needs their decision, or if they wrote the code themselves outside this session.
   - If the third round still finds something, stop and ask the user how to go on.
3. Only now run the `test-runner` agent. If a test fails, fix the cause and go back to step 1.
4. Run `docs-updater` with the reports of both agents in its prompt.
5. Tell the user what was found, what was fixed and what can wait, worst first.

Do not run the whole test suite before step 3, not even by hand. To see whether a fix works, run only the test that belongs to it.

The hooks in `.claude/settings.json` enforce this. They refuse `test-runner` and `docs-updater` until it is their turn, and send you back if you stop too early.

## Rules

- Never open a real camera from a test or script. Use `tests/fake_camera.py`.
- An error inside a button, shortcut or timer handler closes the whole app. Shortcuts also fire while their button is greyed out, so every handler checks the state itself.
- New behaviour gets a test. When you fix a known bug, replace the `@known_bug` line above its test in `tests/test_known_bugs.py` with a comment, and keep the test.
- `camera_frame_*.jpg` are the user's private pictures. Do not open, commit or upload them.
