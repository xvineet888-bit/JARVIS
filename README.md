# Jarvis Cinema 2 · Windows

[Windows releases](https://github.com/xvineet888-bit/Jarvis-Cinema/releases) · [Privacy](SECURITY.md) · [Voice commands](docs/COMMANDS.md)

Download Jarvis-Cinema-Setup.exe from Releases when available. The Windows 11 x64 installer includes Python. For a source checkout follow the Quick start section below.

![Home preview](docs/screenshots/home.jpg)

Choose Start voice on Home and wait for the microphone to be ready. Say “Hey Jarvis, open VS Code” to launch one app. Coding opens the app picker. Use the sliders at the top right for voice settings and Test mic.

Ctrl+1 opens Home, Ctrl+2 Chat, Ctrl+3 Workspace and Ctrl+4 System. Settings → Desktop → Legacy desktop opens the original desktop for controls mentioned in the 4.1 guide below. Ctrl+H returns Home. Close the old app before starting Cinema as both versions use the same saved workspace.

## Desktop 4.1 guide

A voice-first Windows assistant built with Python, Tkinter and Vosk. Launch a project, set a reminder, or check your laptop's memory with a spoken command. Local commands work without an AI key after the first language download.

**Release status** · Windows testing is pending for real microphones, speech output, tray integration, startup and installer builds. This is an unsigned release candidate.

## Quick start

1. Close earlier versions. If you enabled launch at sign-in, turn it off in the previous version first.
2. Install 64-bit [Python for Windows](https://www.python.org/downloads/windows/) with Tcl/Tk. Python 3.11 or 3.12 is recommended.
3. Extract the ZIP. Run **Start.bat** to use the folder directly, or **Install.bat** for a per-user installation with a Start menu shortcut. Choose one. The first run downloads dependencies.
4. Open **Settings → Microphone → Test mic**. The first run downloads a compact speech model. Wait for the input meter, select **Calibrate**, then stay quiet for four seconds.
5. Say “Hey Jarvis, open calculator.” In this panel the text appears without launching an app. Select **Use hands-free mode**, then repeat the command to run it. “Hey Computer” is an alternate wake phrase.

Use **Settings → Phrases** to assign words like “work time” to an existing action. Choose **start coding** to retain the routine's app selection and confirmation. Use **Settings → Privacy** to manage cloud confirmations, screen review and spoken alerts.

## What you can say

| Request | Result |
|---|---|
| Hey Jarvis, start coding | Offers your saved work routine |
| Only VS Code | Narrows a pending routine before confirmation |
| Remind me in ten minutes to stretch | Creates a local reminder |
| What's using my RAM? | Summarizes memory use |
| Go to sleep | Waits for “wake up” with the microphone on |
| Microphone off | Ends microphone capture for this session |

See the [command reference](docs/COMMANDS.md), [detailed guide](README.txt), [Windows test plan](docs/WINDOWS-CHECKS.md) and [privacy notes](SECURITY.md).

## How it works

```mermaid
flowchart TD
    A[Microphone] --> B[Local Vosk recognition]
    B --> C{Diagnostics open?}
    C -->|Yes| D[Meter and preview only]
    C -->|No| E[Wake and follow-up checks]
    E --> F[Phrase matching]
    F --> G[Local commands and confirmations]
    F --> H[Optional AI request]
    H --> I[Chat and Windows speech]
    G --> I
    I --> J[Protected workspace]
```

The UI stays on the Tk main thread. Workers load the speech model, read audio, fetch network data and play speech. The voice controller rejects stale events after microphone shutdown and checks the confirmation window before running a pending action.

## Modules

| Files | Responsibility |
|---|---|
| main.py, studio.py, workbench.py | Desktop UI, chat and productivity |
| speechio.py, phrases.py, handsfree.py | Audio input, phrase parsing, wake state and speech |
| preferences.py, tuning.py | Settings, microphone checks, calibration and aliases |
| local.py, privacy.py, actions.py | Storage, logging, local tools and routines |
| cloud.py, services.py, extras.py | AI, external lookups, credential access and formatting |
| windows.py, dashboard.py | Tray, hotkey and performance monitoring |

## Verification and release

From PowerShell in the extracted folder, run

```powershell
.\Start.bat setup
.\.venv\Scripts\python.exe -m unittest -v
```

**Build-EXE.bat** builds dist/JarvisCinema.exe. **Build-Installer.bat** also builds dist/Jarvis-Cinema-Setup.exe with [Inno Setup 6](https://jrsoftware.org/isinfo.php). These are local Windows builds. No compiled binaries ship with this source archive.

[Capture dashboard and settings screenshots](docs/screenshots/README.md) on a Windows desktop with sample data. Manual workflow runs build test artifacts only. Pushing the v4.1.0-rc2 tag runs Windows checks and publishes an unsigned GitHub prerelease on success. Review screenshots before sharing.

## Credits

Originally inspired by the supplied [JarvisAI tutorial](https://youtu.be/Z3ZAJoi4x6Q). Voice packs are downloaded from [Vosk](https://alphacephei.com/vosk/models). Weather data comes from [Open-Meteo](https://open-meteo.com/) and GeoNames. Headlines use BBC RSS. External providers and dependencies have their own terms. Review redistribution rights before public release.
