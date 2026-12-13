JARVIS — AI-Powered Desktop Assistant
Choose Start voice on Home and wait for the microphone to be ready. Say “Hey Jarvis, open VS Code” to launch one app. Coding opens the app picker. Use the sliders at the top right for voice settings and Test mic.

Ctrl+1 opens Home, Ctrl+2 Chat, Ctrl+3 Workspace and Ctrl+4 System. Settings → Desktop → Legacy desktop opens the original desktop for controls mentioned in the 4.1 guide below. Ctrl+H returns Home. Close the old app before starting JARVIS as both versions use the same saved workspace.

Read README.md for installation. Use Settings > Test mic to preview speech
without running actions. See docs/COMMANDS.md for the voice reference.

JARVIS 4.1 RC3   /   WINDOWS 11
===========================
Close previous Jarvis versions. Extract this entire ZIP to a new writable
folder and double-click Start.bat. Keep the console open. Python 3.11+
with Tcl/Tk and the py launcher is recommended. The first start needs
internet for psutil, pywin32, pystray and Pillow in an isolated .venv.
For tests run .venv\Scripts\python.exe -m unittest -v from this folder.

VOICE FIRST   /   GET STARTED
Close old versions. Extract the full ZIP. Run Start.bat using 64-bit Python.
First launch installs desktop dependencies plus vosk and sounddevice.
1. Turn on Hey Jarvis. Allow microphone access for Windows desktop apps.
   Wait for Mic on. Each language downloads once from alphacephei.com/vosk/models
   into %LOCALAPPDATA%/JarvisDesktop/models. English is the default.
2. Say "Hey Jarvis, what time is it?" or "Hey Computer, what time is it?"
   If the name is misheard, use Hey Computer. Wait for the response to finish
   before speaking again. For 9 seconds you can use just the next command.
3. Under Settings > Voice options choose Test speaker, microphone, offline language,
   speaking voice, speed, follow-up duration, weather city and spoken alerts.
   Use a headset to avoid feedback. Listen starts a temporary session.
4. For daily use choose Listen on app launch, Hide to tray when mic ready,
   and Launch Jarvis at Windows sign-in separately. Disable any previous
   sign-in launcher first. These options are off until you enable them.
   Ctrl+Alt+J restores the window while Jarvis runs. X exits.

SAY THESE AFTER ACTIVATION
  Start coding               Say "only VS Code" then "yes", or cancel
  Open YouTube and play jazz Opens search results, not automatic playback
  Open my MealMate project   Register it in Projects first, then say yes
  I'm going to study         Saved study routine or VS Code and LeetCode
  What's using my RAM        CPU, RAM, battery, disk and largest processes
  Weather Delhi              Say "weather" alone after setting a city
  Read my tasks              Read incomplete tasks
  Remind me in five minutes to stretch
  Explain what's on my screen
  Stop talking               Interrupt output, or use Escape
  Go to sleep                Keep mic open, ignore requests until Wake up
  Microphone off             Release mic for this session. Re-enable manually

Voice mode uses local Vosk dictation and phrase matching. It does not verify
speaker identity. Background voices can trigger actions. Keep the mic off
when privacy matters. Audio is not recorded to disk by Jarvis. Sleep still
processes local audio. Turning off Speak replies disables hands-free mode.
A follow-up may be heard from anyone in range. Set follow-up to 0 to require
a wake phrase each time. Confirmations wait 15 seconds after speech ends.
Confirmation does not undo actions already launched. During spoken replies,
only interruption is recognized. The microphone button works at any time.

Recognition options: English, Indian English and Hindi, one active model at
a time for memory use. Say "Hey Computer, Hindi mode" to switch, or choose
Settings > Voice options. Try "हे कंप्यूटर यूट्यूब खोलो", "समय बताओ", "यूट्यूब खोल दो",
"कैलकुलेटर खोलो", "हाँ", "नहीं", "सो जाओ", "जाग जाओ", "इंग्लिश मोड".
Some mixed phrases work, such as "YouTube kholo" and "VS Code open karo".
This is limited phrase support, not universal bilingual transcription.
Speech uses installed Windows SAPI voices. Select an appropriate Hindi voice
if available. Many built-in replies are English. AI questions use short answers.
Models: vosk-model-small-en-us-0.15, vosk-model-small-en-in-0.4,
vosk-model-small-hi-0.22. Downloaded separately. https://alphacephei.com/vosk/models

PRIVACY
After activation, unmatched questions can go to the selected AI provider.
Gemini can be restored automatically only after saving a credential and
enabling that option. Audio stays local. Recognized text, AI profile, context
and selected attachments can go to Google. Screen analysis requires visual review by default. Turning that off permits
sending your primary screen after spoken approval.
Use the desktop Analyze screen button for a review step instead.
Private notes, reminders and tasks may be spoken aloud. Avoid shared spaces.
Weather and web searches use online services. No speaker authentication.
If the app cannot hear you, try the default input, check voice dependencies,
check Windows microphone permissions, reconnect the device and re-enable
Hey Jarvis. If the model download fails, check internet and retry.

DESKTOP FEATURES
The Toolbox button in the sidebar has tasks, notes, clipboard tools, search,
weather, news, AI preferences and startup. Use Ctrl+B or the menu icon to
collapse the sidebar. Theme switches the main view between light and dark.
Utility dialogs use the dark or Windows theme. CPU and RAM show up to 40
recent samples. The animated ring responds to activity and pauses when hidden.

Quick commands
  Could you open VS Code for me?
  add task Practice React hooks
  tasks                 mark complete, edit or delete
  notes                 create, edit and delete multiline local notes
  focus                 default 25 minutes, optional five-minute break
  clipboard             select a transform, preview, confirm replacement
  find file resume      pick a folder, then reveal a match in Explorer
  weather Delhi         fetch conditions for the first matching location
  technology news       choose a BBC headline to open in your browser

Only clipboard tools read copied text on request. No clipboard logging.
Filename search stops after 150 matches or about 12 seconds. It skips common
dependency folders. App names can be approximate with open followed by a
name. Always review suggested shortcuts. Command recognition uses local
phrase patterns. The AI cannot run commands. Tasks and notes stay local.
Timers stop on exit. Reminders persist. Weather sends a city and coordinates
to Open-Meteo on demand. Source https://open-meteo.com/ with GeoNames.
News reads public BBC RSS feeds for world, India, technology, business or
science on demand. Availability depends on the service and connection.

AI profile in Toolbox is optional. Any profile text you enter is stored in
plain text and included with future prompts to the selected AI, including
Gemini. Empty the profile to disable. Private notes are separate. Profile
changes reset model context. No cloud sync. Avoid secrets in preferences.

WINDOWS INTEGRATION
Tray hides the window. Double-click its icon or press Ctrl+Alt+J to restore.
The hotkey works while Jarvis runs if another application has not reserved
it. Check Toolbox for status. X exits. Voice mode, if on, can still listen
while minimized. Use one instance at a time. Launch at sign-in is optional.
Toolbox creates or removes Jarvis Desktop 41.lnk in your Startup folder.
Turn this off before moving the program or switching to an EXE.

OPTIONAL BUILD
With Jarvis closed, double-click Build-EXE.bat on Windows. It uses the local
venv, installs PyInstaller and produces dist/JarvisCinema.exe. No Python required
to run the built EXE. It is unsigned. Keep the source folder for updates.
This package contains source and build files, not a prebuilt executable.

TRY FIRST
1. Click Coding and select only the apps you need. Or type vs code.
2. Projects > Register a folder > Open or register. Pick a trusted local
   repo, give it a name such as MealMate, then type project MealMate.
   Confirm the folder. VS Code opens a new window. If needed point the
   vs code entry in Shortcuts to Code.exe. Launch counts sort the list.
3. Type remind me in 30 seconds to stretch. Keep Jarvis open. An alert
   and system bell appear. Overdue items appear when you reopen the app.
   Try remind me to practice DSA at 7 PM or tomorrow at 7 PM after a task.
   Times use the Windows local clock. Reminders are one-time, in-app only.
4. Press Tab to complete the first command suggestion. Use Find apps to
   search Start menu .lnk names or type open followed by an exact name.
   Discovery reads the user and shared Start menu at startup. Other apps
   can be registered manually through Shortcuts. Review links before opening.
5. Media controls sends Windows media key presses. Commands include mute
   (toggle), volume up, volume down, play pause, previous track, next track.
6. New chat, Rename, Delete and Clear history apply to Jarvis 4.1 only.
   Switching conversations resets model context. Chat text remains visible.
7. My preferences sets a display name, suggestions and private notes.
   Type remember I prefer Python or my notes. Notes are local, not AI prompts.
   Project counts and preferences persist. Utility feedback is temporary.

FILE ORGANIZER
Choose Organize files. Test with a folder containing copies of a few files.
Only recognized documents, media and archives directly inside the folder
are listed. It skips links, existing targets, hidden dot names and subfolders.
Review paths, use Ctrl or Shift for multiple rows, then Review selection
and confirm. Files move to type subfolders. Do not sort project folders.
Undo last batch is in Organize files until the next successful batch or exit.
It skips changed files and name conflicts and leaves empty folders in place.
No automatic cleanup, deletion or background organizing.

SCREEN, FILES AND AI
Gemini is optional. Use a key from https://aistudio.google.com/apikey only
in the masked dialog. Review billing and quotas. Saving in Windows Credential
Manager is optional. Forget key removes it for all versions using this account.
Analyze screen hides Jarvis for two seconds and previews the primary display.
Close sensitive windows first. Only Send to Gemini submits the full capture
(resized to fit 2400 x 1600), prompt and context. Original screenshots are
not saved by Jarvis. Use Analyze file for a cropped image, PDF, JPEG, WebP
or PNG up to 5 MiB, or UTF-8 text up to 128 KiB. Review for secrets.
Gemini sends unmatched prompts including voice prompts and up to ten recent
Gemini exchanges in the session. Reset context clears follow-up memory.
Local AI optionally uses Ollama at 127.0.0.1:11434 with qwen2.5-coder:3b
or JARVIS_MODEL, and up to ten recent local-mode exchanges. No automatic
cloud fallback. Search and play commands open external browser results.
Generated text does not execute commands.

SHORTCUTS AND VOICE
Shortcuts registers trusted local .exe paths, folders and HTTPS sites.
Select up to eight entries and save a named routine. Type its name to
choose a subset. Coding offers VS Code, XAMPP Control Panel and htdocs.
It does not explicitly start servers. Opening a folder uses File Explorer.
System report samples working sets that can include shared memory.
DATA
Read SECURITY.md and README.md before sharing the project. 4.1 stores an
encrypted workspace and shortcuts on Windows. Older plain JSON files remain.
