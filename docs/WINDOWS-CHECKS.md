# Windows acceptance checks

All real-device checks below remain pending until performed on Windows.

- [ ] Close older versions. Launch Start.bat and confirm General or your imported conversation appears. Confirm the microphone and automatic cloud restore are off.
- [ ] Open Settings, Test mic and wait for model loading. Verify the meter changes and a spoken “open calculator” appears as text without opening an app.
- [ ] Stay quiet during calibration. Test normal speech and a quiet command. Reset the filter if recognition gets worse. Switch microphones and verify the filter resets.
- [ ] Use hands-free mode. Test both wake phrases. Check a follow-up within the listening window, then repeat after it expires.
- [ ] Add “work time” for start coding. Test cancel, timeout, only VS Code and yes. Confirm no other app launches.
- [ ] Test Stop talking, Sleep, Wake up and Mic off. Verify Windows releases the mic and no command runs while off.
- [ ] Test all three language models and local speaker voices relevant to your machine. Check the threshold again in a noisy room.
- [ ] Enable Gemini only if desired. Cancel a voice question and a screen preview. Confirm the cloud key is absent from logs and exports.
- [ ] Check startup, tray restore, timer, reminders, offline behavior and a second launch. Test file moves on disposable copies only.
- [ ] Run unit tests and build both Windows outputs. Verify start, close, relaunch, installation and uninstall with a separate test account.

## Removing the app

Disable sign-in launch and close Jarvis first. For the source installer, remove the JARVIS shortcut in the Start menu and the dedicated %LOCALAPPDATA%\Programs\JarvisCinema folder. The standalone setup registers a Windows uninstaller. Both leave personal data and credentials in place. Forget key affects older versions too.
