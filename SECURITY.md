# Privacy and release notes

## Local data

The supported platform is Windows. Jarvis uses Windows user-scoped DPAPI for workspace41.dat and shortcuts41.dat in %LOCALAPPDATA%\JarvisDesktop. They contain chat history, reminders, notes, preferences, project paths and shortcut definitions. Losing access to the Windows profile may prevent recovery. Other programs running as the same Windows user may have access. See [Microsoft's DPAPI documentation](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata).

The non-Windows storage format is for isolated tests only and is unencrypted. Never run this version against personal data on another platform.

First run imports earlier data once. Older JSON files, exported text and copies on disk remain readable. Deleting a 4.1 chat does not erase earlier versions. If migrating, verify the new workspace before deciding what to do with prior files. Removing the encrypted workspace can trigger reimport on the next start.

The optional Gemini credential is shared with older versions in Windows Credential Manager. Forget key removes that saved credential. Avoid sharing the Windows account. The error log stores timestamps, component names and exception types with two rotating backups. It intentionally excludes raw messages, transcripts, paths, prompts and tracebacks.

## Voice and cloud boundaries

- The microphone is off on first launch. Enable hands-free startup and automatic Gemini restore separately if desired. Sleep keeps the microphone active. Mic off stops the current session. Anyone nearby may trigger actions. Voice confirmation does not verify identity.
- The settings preview suppresses voice actions. The current recognized phrase is transient until you deliberately save an alias. Diagnosis uses the same stream as command recognition.
- Gemini receives recognized questions when enabled and approved. Up to ten recent exchanges and an optional profile may accompany a request. The per-question switch applies to spoken AI questions. Typed chat has its own Gemini toggle. Web search, weather, and news requests use their respective internet services.
- Spoken screen analysis defaults to visual review. Disabling review permits a spoken confirmation to share the full primary screen. Keep review on around sensitive material. File uploads also require confirmation.
- Aliases select existing actions only. AI output is displayed or spoken, never used as a shell command. Choose trusted executables, shortcuts, project folders and websites. Review changes to saved routines.
- The model installer checks archive size, directory layout and traversal before extraction. Downloads use HTTPS. Model files are not pinned by a published checksum.
- Only run one version at a time. A same-session lock prevents duplicate 4.1 instances. Close the app before backing up, moving, updating or uninstalling it.

## Reporting

Use a private channel to report problems to the project maintainer. Include the app version, Windows build, selected language and minimal reproduction steps. Never attach real credentials, voice data, private screenshots or the local workspace folder. No independent security audit or Windows certification has been performed.
