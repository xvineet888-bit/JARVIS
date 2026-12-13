# Windows screenshot capture

Run this from a clean Windows desktop after setup. Close private windows and notifications. Keep the app unobstructed. The script uses sample chats, simulated readings, an isolated temporary workspace and a disabled microphone. It captures visible window rectangles, so overlapping content can appear. Inspect each PNG before publication.

```powershell
.\.venv\Scripts\python.exe capture_demo.py
```

The outputs are dashboard.png and settings.png. Real screenshots are pending a Windows session. Add the reviewed files to the project README using relative paths. Never commit personal chat history or API key dialogs.
