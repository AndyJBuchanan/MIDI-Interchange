# Development Guide

How to set up, run, test and build MIDI Interchange on a new machine, from the terminal or from Visual Studio Code.

For how the app behaves, how the code fits together and why, see [APP.md](../APP.md).

## Prerequisites

| Tool | macOS | Windows |
|---|---|---|
| Git | `xcode-select --install` or Homebrew `brew install git` | [git-scm.com](https://git-scm.com/download/win) |
| Python **3.12 or newer**, 64-bit | `brew install python@3.12` or the python.org installer | python.org installer. Tick "Add python.exe to PATH" and keep the `py` launcher. Or `winget install Python.Python.3.12 --scope user`. **The Microsoft Store Python isn't enough**: it doesn't install the `py` launcher, which the build script and VS Code tasks call. Open a new terminal after installing so `py` is on `PATH`. |
| Xcode Command Line Tools (macOS release builds) | `xcode-select --install`. Provides `codesign`, `xcrun notarytool` and `stapler`. A Developer ID Application certificate is also needed; see [signing](#macos-signing-and-notarisation) | n/a |
| VS Code (optional) | [code.visualstudio.com](https://code.visualstudio.com) | same |

Nothing else needs a system-wide install. PySide6 (Qt), mido, pytest and PyInstaller all go into a project-local virtual environment from `requirements*.txt`. There are no C/C++ build tools to install.

Development is on macOS (Apple silicon) with Python 3.12 and PySide6 6.12. Releases are also built and tested on Windows 11 x64. Nobody has tried Linux.

## Get the code

The repository is public on GitHub at **https://github.com/AndyJBuchanan/MIDI-Interchange**. To read the code, build it or run the tests, a plain clone is enough and needs no GitHub login:

```bash
git clone https://github.com/AndyJBuchanan/MIDI-Interchange.git
```

To propose changes, fork the repository on GitHub first, then clone **your fork** (`https://github.com/<your-github-username>/MIDI-Interchange.git`) and add the original as `upstream`:

```bash
git remote add upstream https://github.com/AndyJBuchanan/MIDI-Interchange.git
```

Then set up Python and run the tests as described below. Before you commit or push from a clone, **configure it** (next section).

### Configure each clone: identity and GitHub login

If your machine is also signed in to other git or GitHub accounts, such as a work account, a global `user.email`, other `gh` accounts, SSH keys or logins saved by credential managers, it's easy to commit or push as the wrong person. So set these in the repo itself (`--local`), and don't change your global settings for it. If you only have one account, steps 1 and 2 are all you need.

**1. Commit identity.** Use your name and GitHub's no-reply address, so no real email gets published. Your no-reply address is on GitHub under Settings ▸ Emails, and looks like `<id>+<your-github-username>@users.noreply.github.com`:

```bash
git config --local user.name "<Your Name>"
```
```bash
git config --local user.email "<id>+<your-github-username>@users.noreply.github.com"
```

Check it with `git config user.email`: it must print that address, not the machine's global email.

**2. GitHub CLI login.** The GitHub CLI (`gh`) is used for pushing and for releases ([release skill](../../.claude/skills/release/SKILL.md)). Install it from [cli.github.com](https://cli.github.com), then run:

```bash
gh auth login --hostname github.com --git-protocol https --web
```

- When it asks **"Authenticate Git with your GitHub credentials?"**, answer **No**. Saying yes sets up git globally, so every github.com push from every repo would use whichever `gh` account happens to be active.
- The browser approval uses whichever account that browser is signed in to. Check that the page shows **your own username** before you authorise; a private window is safest.
- A `gh` that already has another github.com account keeps it, and the new login becomes the active account.

Check the result with `gh api user --jq .login`, which must print your username, and `gh auth status`.

**3. Point this repo's git login at `gh` (only if the machine has other github.com logins).** The empty first value removes every login helper set elsewhere, such as the macOS keychain helper (`osxkeychain`) or Git Credential Manager on Windows. Either could return a different account's login.

```bash
git config --local credential.https://github.com.helper ""
```
```bash
git config --local --add credential.https://github.com.helper '!gh auth git-credential'
```
```bash
git config --local credential.https://github.com.username <your-github-username>
```

On Windows, run these three commands in **Git Bash**, not PowerShell. Windows PowerShell 5.1 drops the empty `""` argument, so the existing helpers wouldn't be removed.

Check it without printing the token. This should show only `gh auth git-credential get` being run and `username=<your-github-username>`:

```bash
printf 'protocol=https\nhost=github.com\n\n' | GIT_TRACE=1 git credential fill 2>&1 | grep -E "run_command|^username="
```

The remote then needs no other setup: `git push` and `git pull` sign in through `gh` as you, whichever `gh` account is active.

### Without GitHub

To copy the repository with no network access, make a single-file bundle and clone from it on the other machine. Then set the remote and configure the clone as above:

```bash
git bundle create midi-interchange.bundle --all
```
```bash
git clone midi-interchange.bundle MIDI-Interchange
```

Don't copy `.venv/`. Virtual environments contain absolute paths and platform-specific binaries, so recreate it on each machine.

If you copy a whole working tree (for example macOS → Windows) instead of cloning, check these too:

- Delete the copied `.venv/`. A macOS venv has `bin/` instead of `Scripts\` and points at a Homebrew Python, so nothing in it runs on Windows. Recreate it as shown below.
- `build/` and `dist/` hold the other platform's PyInstaller output. They're git-ignored and harmless. The Windows build cleans `build/` and replaces `dist\MIDI Interchange\`, but leaves the macOS `.app` and DMG alone.
- Windows doesn't keep the executable bit, so Git reports `old mode 100755 / new mode 100644` on `scripts/build_macos.sh`. Run `git config core.filemode false` in that working copy (local config only), and don't commit the mode change.
- `.gitattributes` keeps `*.sh` at LF and `*.ps1` at CRLF in every checkout, so a tree copied from Windows to a Mac still runs under bash.

## Terminal workflow

### macOS / Linux

```bash
cd MID-Xfr-App
```
```bash
python3.12 -m venv .venv
```
```bash
.venv/bin/python -m pip install -U pip
```
```bash
.venv/bin/python -m pip install -r requirements.txt -r requirements-dev.txt
```
```bash
.venv/bin/python -m pytest -q
```
```bash
.venv/bin/python main.py samples/*.mid
```

### Windows (PowerShell)

```powershell
cd MID-Xfr-App
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -U pip
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
.venv\Scripts\python -m pytest -q
.venv\Scripts\python main.py samples\piano_96bpm.mid samples\bass_96ppq.mid samples\vocal_lyrics.mid samples\drums_format0.mid
```

PowerShell doesn't expand `*.mid` for the program, so either list the files or start with no arguments and drop files onto the window.

### Everyday commands

| Task | Command (swap `.venv/bin/python` for `.venv\Scripts\python` on Windows) |
|---|---|
| Run the app | `.venv/bin/python main.py [files…]` |
| Run all tests | `.venv/bin/python -m pytest -q` |
| Run one test | `.venv/bin/python -m pytest -q tests/test_export.py::test_concatenate_in_user_order` |
| Regenerate the demo files in `samples/` | `.venv/bin/python tools/make_demo_midi.py` |
| Build a standalone macOS app | `scripts/build_macos.sh` → `dist/MIDI Interchange.app` and `dist/MIDI-Interchange-<version>-macOS-<arch>.dmg`. Signed and notarised if `scripts/signing.local.env` exists (a few minutes, waits for Apple) |
| macOS build, signed but not notarised | `SKIP_NOTARIZE=1 scripts/build_macos.sh` |
| Build a standalone Windows app | `powershell -ExecutionPolicy Bypass -File scripts\build_windows.ps1` → `dist\MIDI Interchange\MIDI Interchange.exe` and `dist\MIDI-Interchange-<version>-Windows-x64.zip`, plus `...-Windows-x64-Setup.exe` if Inno Setup 6 is installed. Not code-signed |

The tests need no display. `tests/conftest.py` sets `QT_QPA_PLATFORM=offscreen`, so the GUI tests also run over SSH and in CI. `samples/` is committed because `tests/test_ui.py` loads those files.

## Visual Studio Code

The repository includes ready-made VS Code configuration in `.vscode/`.

### Extensions

When you open the folder, VS Code suggests these (from `.vscode/extensions.json`):

| Extension | ID | Why |
|---|---|---|
| Python | `ms-python.python` | Interpreter selection, venv activation, Test Explorer (pytest) |
| Pylance | `ms-python.vscode-pylance` | Language server: completion, type checking, go-to-definition into PySide6 and mido |
| Python Debugger | `ms-python.debugpy` | The `debugpy` launch configurations (breakpoints in app code and tests) |

Accept the "install recommended extensions" prompt, or install them from the command line:

```bash
code --install-extension ms-python.python --install-extension ms-python.vscode-pylance --install-extension ms-python.debugpy
```

Optional extras: GitLens or Git Graph for history, and markdownlint for the docs. No Qt-specific extension is needed. The UI is built in code, with no `.ui` or QML files.

### First-time setup in VS Code

1. **File ▸ Open Folder…** and choose the repository root.
2. Create the environment: **Terminal ▸ Run Task… ▸ Setup: create .venv and install deps**. Alternatively, use **Python: Create Environment** (⇧⌘P / Ctrl+Shift+P), choose **Venv**, then Python 3.12, and tick both `requirements.txt` and `requirements-dev.txt`.
3. **Python: Select Interpreter** and choose `./.venv/bin/python` (macOS) or `.\.venv\Scripts\python.exe` (Windows). The workspace setting points at the macOS/Linux path; Windows needs this one-time choice. Until you make it, the Python extension may say the default interpreter path is invalid; you can ignore that.
4. Open the **Testing** panel (the flask icon). The tests are discovered automatically from `tests/`.

### Running and debugging (Run and Debug panel, F5)

Launch configurations from `.vscode/launch.json`:

| Configuration | What it does |
|---|---|
| **MIDI Interchange** | Starts `main.py` under the debugger with an empty workspace |
| **MIDI Interchange (demo samples)** | Starts with the four files in `samples/` already loaded |
| **pytest: all** | Runs the whole suite under the debugger (breakpoints work in tests and library code) |
| **pytest: current file** | Runs only the test file open in the editor |

Breakpoints work in Qt slots, paint code and event handlers. The app pauses while it's stopped at a breakpoint, which is normal. You can also run or debug a single test from the gutter icon next to it.

### Tasks (Terminal ▸ Run Task…)

From `.vscode/tasks.json`. Each one picks the macOS/Linux or Windows command automatically.

| Task | Shortcut |
|---|---|
| Setup: create .venv and install deps | |
| Generate demo samples | |
| Run tests | default **test** task |
| Run app | |
| Build standalone app | default **build** task, ⇧⌘B / Ctrl+Shift+B. On macOS this is a full release build, including notarisation if signing is set up |

## Building standalone apps

`scripts/build_macos.sh` and `scripts/build_windows.ps1` create a separate `.venv-build/`, install the requirements, and run PyInstaller with `midi_interchange.spec`. The spec's exclude list keeps out unused Qt modules such as WebEngine and Multimedia. Some Qt plugins still pull in QML/Quick, VirtualKeyboard and Pdf, which is why the app is about 100 MB. On macOS it also produces a `.app` bundle that registers `.mid`, `.midi` and `.smf` document types. The macOS script then packages that bundle into a compressed DMG with an Applications shortcut (drag to install) and prints the DMG's SHA-256. The version comes from the `__version__ = "x.y.z"` line in `midi_interchange/__init__.py`, which the spec imports. It feeds the macOS `CFBundleShortVersionString`/`CFBundleVersion`, the Windows exe version resource and the Windows zip name. Set `PYTHON=python3.13` (macOS) or `$env:PY_VERSION="3.13"` (Windows) to build with a different interpreter. On macOS the script also signs and notarises; see [macOS signing and notarisation](#macos-signing-and-notarisation).

- Build on the platform you're targeting. PyInstaller doesn't cross-compile, so build the Windows exe on Windows and the macOS app on a Mac.
- A macOS build runs on the CPU architecture it was built on (arm64 on Apple silicon).
- A Windows build is x64 unless it's built on an ARM64 Python.

### Windows build

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_windows.ps1
```

This takes about 1.5 minutes. It produces:

- `dist\MIDI Interchange\MIDI Interchange.exe` and its `_internal\` folder: a PyInstaller one-folder app (about 125 MB). It's a GUI exe with no console window. The VC++ runtime DLLs are bundled, so users don't need to install a redistributable.
- `dist\MIDI-Interchange-<version>-Windows-x64.zip` (about 50 MB). It contains the `MIDI Interchange\` folder. This is the portable option: users extract it anywhere and run the exe. The script prints the zip's SHA-256.
- `dist\MIDI-Interchange-<version>-Windows-x64-Setup.exe` (about 35 MB): **the one to give users.** It's built from `scripts\installer.iss` with [Inno Setup 6](https://jrsoftware.org/isinfo.php), and only if Inno Setup is installed. Otherwise the script warns and stops after the zip. Install Inno Setup once per build machine with `winget install JRSoftware.InnoSetup --scope user`. The script finds `ISCC.exe` in the standard install folders or on `PATH`, or you can set `$env:ISCC` to its path. To skip the installer, set `$env:SKIP_INSTALLER="1"`.

What the installer does:

- **Install location:** by default it installs for the current user only, with no UAC prompt, into `%LOCALAPPDATA%\Programs\MIDI Interchange`. The wizard also offers *Install for all users*, which goes into `C:\Program Files\MIDI Interchange` and needs admin rights.
- **Shortcuts and uninstaller:** it adds a Start-menu shortcut, an optional desktop shortcut, and an entry in *Settings ▸ Apps*. Uninstalling removes all of these, along with the files and registry keys.
- **"Open with" for MIDI files:** it adds the app to *Open with* for `.mid`, `.midi` and `.smf` (ProgID `MIDIInterchange.mid`, under `HKCU` or `HKLM`). It deliberately doesn't claim to be the default handler; since Windows 10, users choose that themselves.
- **Upgrades:** an upgrade installs over the old version and deletes the old `_internal\` first, so no stale DLLs are left behind. Windows recognises upgrades by the `AppId` GUID in `installer.iss`. **Never change it.** The version comes from `__version__` in `midi_interchange/__init__.py`.
- **Silent installs** (for testing or deployment): `Setup.exe /VERYSILENT /SUPPRESSMSGBOXES /CURRENTUSER`, optionally with `/DIR="..."`. Uninstall silently with `unins000.exe /VERYSILENT` in the install folder.

How the script works:

- It requires the `py` launcher and fails early with an install hint if `py` is missing.
- It checks `$LASTEXITCODE` after every native command. Windows PowerShell 5.1 doesn't stop on a failing exe even with `$ErrorActionPreference = "Stop"`.
- The file is ASCII-only, because PowerShell 5.1 reads a BOM-less script as ANSI. Keep it that way.
- If you redirect the script's output to a file with `*>` or `2>&1`, PyInstaller's INFO log (written to stderr) shows up as `NativeCommandError` records. That's cosmetic; the exit code is what counts.

Not done yet on Windows:

- **No code signing.** Windows SmartScreen shows "Windows protected your PC" for a downloaded zip; users click **More info ▸ Run anyway**, or unblock the zip first (file Properties ▸ Unblock). Signing needs an Authenticode certificate (OV/EV, or Azure Trusted Signing) and `signtool sign /fd sha256 /tr <timestamp-url> /td sha256` on the exe before zipping.
- **The installer isn't signed either.** It needs the same certificate as the exe (sign the exe before running Inno Setup, then sign the Setup exe; Inno's `SignTool` directive can automate both).
- **Drags between MIDI Interchange and other apps on Windows** haven't been tested (see [Works with](../../README.md#works-with)).
- **Installing for all users:** there's no record of this being tested.

### macOS signing and notarisation

Release builds are signed with a **Developer ID Application** certificate, use the hardened runtime with a secure timestamp, and are notarised by Apple and stapled. Then Gatekeeper opens them on any Mac without warnings. The settings for each machine live in **`scripts/signing.local.env`**, which is git-ignored and never committed. `scripts/signing.env.example` is the checked-in template.

One-time setup on each build machine:

1. Install the Developer ID Application certificate and its private key in the login keychain, then confirm it appears:
   ```bash
   security find-identity -v -p codesigning
   ```
2. Create the local config from the template, and set `CODESIGN_IDENTITY` to the certificate's SHA-1 (or its full name) and `NOTARY_KEYCHAIN_PROFILE` to a profile name:
   ```bash
   cp scripts/signing.env.example scripts/signing.local.env
   ```
3. Create an **app-specific password**. Notarisation won't accept your normal account password.
   - Sign in at https://account.apple.com with the Apple Account that belongs to the Developer team. It may not be the account signed in to this Mac's iCloud. For example, a work Mac can use a personal developer account.
   - Go to **Sign-In and Security ▸ App-Specific Passwords**, click **+**, and enter any label (for example `notarytool`). The label only identifies the password on that page, for when you want to revoke it. Nothing in the build uses it.
   - Copy the generated password (`xxxx-xxxx-xxxx-xxxx`). Apple shows it only once.
4. Store the notary credentials in the keychain under the profile name from step 2. Run this in Terminal; it's interactive, so don't script it:
   ```bash
   xcrun notarytool store-credentials "MIDI-Interchange-Notary" --apple-id "<developer account sign-in email>" --team-id "<TEAMID>"
   ```
   - `--apple-id` is the **email address you sign in with** at developer.apple.com / account.apple.com for the Developer team.
   - `--team-id` is the 10-character Team ID, shown under Membership details at developer.apple.com/account. It's also the `(XXXXXXXXXX)` suffix on the certificate name.
   - At the `App-specific password for …:` prompt, paste the password from step 3. The tool validates it with Apple, then prints `Credentials validated` and `Credentials saved to Keychain`.
   - The profile name (`MIDI-Interchange-Notary`) must match `NOTARY_KEYCHAIN_PROFILE` in `scripts/signing.local.env`. That name is the only thing the build refers to. The Apple ID and password stay in the keychain, never in the repo.
5. Check the profile works. An empty list or past submissions means it's set up correctly; "No Keychain password item found" means step 4 didn't save:
   ```bash
   xcrun notarytool history --keychain-profile "MIDI-Interchange-Notary"
   ```

An App Store Connect API key works instead of an Apple ID and password, and suits CI or a shared machine. Create a Team key with the Developer role under App Store Connect ▸ Users and Access ▸ Integrations, then store it:
```bash
xcrun notarytool store-credentials "MIDI-Interchange-Notary" --key AuthKey_XXXXXXXXXX.p8 --key-id XXXXXXXXXX --issuer <issuer-uuid>
```

To change accounts, run `store-credentials` again with the same profile name, which overwrites the profile. To remove it, delete the `com.apple.gke.notary.tool` item in Keychain Access.

Then run `scripts/build_macos.sh`. The first time, the keychain asks to let `codesign` use the private key: choose **Always Allow** promptly, because the build waits and the signature's timestamp can fail. The script does the following:

1. PyInstaller signs every nested binary, framework and the bundle with `--options=runtime --timestamp`. The identity is passed through the `CODESIGN_IDENTITY` environment variable, read by `midi_interchange.spec`. Entitlements come from `scripts/entitlements.plist`, which is deliberately empty because the app needs no hardened-runtime exceptions.
2. The script checks the app with `codesign --verify --deep --strict`. It fails unless the signature has the Developer ID authority, the runtime flag and a timestamp.
3. It builds the DMG: a blank HFS+ image, `ditto` the app in, convert to compressed UDZO. This avoids the `hdiutil -srcfolder` "Resource busy" failures seen on macOS 26.
4. It signs the DMG, submits it with `notarytool submit --wait`, and on rejection prints the notary log and fails.
5. It staples the ticket to the DMG and to `dist/MIDI Interchange.app`, then confirms both with `stapler validate` and `spctl --assess`.

Options:

- `SKIP_NOTARIZE=1 scripts/build_macos.sh` signs without submitting, for a quick local check. Gatekeeper reports such a build as `Unnotarized Developer ID`.
- `APP_ONLY=1 scripts/build_macos.sh` stops after building and checking the app, with no DMG.
- Without a `signing.local.env` (or `CODESIGN_IDENTITY`), the build falls back to ad-hoc signing and prints a warning.

Only the DMG is submitted. Its notarisation ticket also covers the app inside, which is why the script can staple the app in `dist/`. The copy *inside* the DMG isn't stapled, so if a user drags it out while offline, Gatekeeper checks it online the first time it opens.

## Project layout and conventions

How the code fits together, the data model, the saved session and mirror mode are in [APP.md](../APP.md#how-it-fits-together). The rest of the repository:

| Where | What it holds |
|---|---|
| `tests/` | The test suite. `helpers.py` builds MIDI files for tests, and `fixtures/` holds old saved sessions and their exports. |
| `samples/` | MIDI files and DAW projects the tests read ([what's in each folder](../../samples/README.md)) |
| `tools/` | Scripts that make the demo files, icons and README screenshots, and inspect Cubase and Reason files |
| `scripts/` | Builds, the Windows installer, the signing template, and `compare_project_exports.py`, which compares our exports with a DAW's |
| `midi_interchange.spec` | PyInstaller settings: app details, version, signing |
| `assets/icon/` | The icon artwork and the files made from it |
| `docs/` | [APP.md](../APP.md) (what the app does), [ROADMAP.md](../ROADMAP.md) (what's next), `plans/`, `investigation/`, `releases/` and this folder |
| `AGENTS.md` | Working rules for every session. Read it first. |
| `.claude/skills/release/` | The release checklist |

### Writing code and tests

[AGENTS.md](../../AGENTS.md#tests) has the main test rules, and [APP.md](../APP.md#rules-these-rely-on) has the rules the code relies on. Also:

- Import and export regression tests usually go in `tests/test_roundtrip.py` and `tests/test_export.py`.
- Compare file names with `os.path` or `pathlib`, never `split("/")`, which fails on Windows.
- Mirror mode tests use an injected clock and their own executor, never real waits.
- `QMenu.exec` can't be patched in PySide6. Subclass `QMenu` and patch `main_window.QMenu`, or `track_panel.QMenu` for the track menu.
- Anything that installs an application-wide event filter must remove it when it's hidden or closed, as `Timeline` does. Every event passes through every filter, and leaked ones once took the suite from 40 seconds to 11 minutes.
- The single-instance tests open local sockets, which a restricted environment may refuse.

### Keeping the documents right

- Record decisions in the feature's plan. When the feature is finished, update [APP.md](../APP.md), including any reason worth keeping.
- Record which drags work in the README's [Works with](../../README.md#works-with) table, only once that drag has been tested.
- A plan links to its section of [TEST_CHECKLIST.md](TEST_CHECKLIST.md) and doesn't keep its own copy.

## Troubleshooting

- **`python3.12: command not found`.** Use any Python 3.12 or newer (`python3.13 -m venv .venv`), or install 3.12 as shown above. On Windows use `py -0` to list the installed versions.
- **PowerShell won't run scripts.** Use `powershell -ExecutionPolicy Bypass -File scripts\build_windows.ps1`, or call `.venv\Scripts\python` directly rather than activating the venv.
- **`py` is not recognised, or `py -0` lists only "Python 3.13 (Store)".** The Microsoft Store Python has no `py` launcher. Install python.org 3.12 (`winget install Python.Python.3.12 --scope user`), then open a **new** terminal. Terminals and VS Code windows that were already open keep the old `PATH`.
- **SmartScreen blocks the built exe.** It's unsigned; see [Windows build](#windows-build).
- **Git shows `scripts/build_macos.sh` as modified (mode 100755 → 100644).** Run `git config core.filemode false` in the Windows working copy.
- **Qt "could not load the platform plugin".** Recreate `.venv` on that machine; it was probably copied from another one. On Linux you may also need the system XCB/EGL libraries (`libxcb-cursor0` etc.).
- **`codesign` fails with "timestamps differ by N seconds".** The keychain prompt asking for access to the signing key was left open too long. Click **Always Allow**, then rerun.
- **"Signing identity … not found in the keychain".** The certificate or its private key isn't in this Mac's login keychain, or `CODESIGN_IDENTITY` in `scripts/signing.local.env` has a typo. Check with `security find-identity -v -p codesigning`.
- **"No Keychain password item found for profile".** The notary profile hasn't been created on this machine. See step 4 of the signing setup.
- **Notarisation status `Invalid`.** The script prints Apple's JSON log; the `issues` array names each file and problem (usually an unsigned binary or one without the hardened runtime). Run `xcrun notarytool history --keychain-profile MIDI-Interchange-Notary` to see past submissions.
- **`hdiutil: create failed - Resource busy`.** This happens with `hdiutil create -srcfolder` straight after a build. The script avoids it by copying into a blank image. If you package by hand, do the same.
- **VS Code doesn't find the tests.** Check the selected interpreter is the project `.venv`, then run **Python: Configure Tests ▸ pytest ▸ tests**. Look in the Output panel under **Python Test Log**.
