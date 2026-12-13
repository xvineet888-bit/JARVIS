"""Windows CI only. No device access, external commands or personal data."""
from pathlib import Path
import tempfile,os
from unittest.mock import patch

def run():
    with tempfile.TemporaryDirectory() as tmp:
        os.environ['LOCALAPPDATA']=tmp
        import tkinter as tk
        import main,preferences,panels
        failures=[]
        root=tk.Tk()
        root.report_callback_exception=lambda kind,value,tb:failures.append(str(value))
        with patch('dashboard.snapshot',return_value=([], 'Testing')),patch('local.apps',return_value={}):
            app=main.Desktop(root)
            try:
                root.update()
                for page in ('home','chat','tools','system','home'):
                    app.cinema.navigate(page)
                    root.update()
                    app.cinema.paint()
                    root.update()
                    assert app.cinema.view.hits
                preferences.dashboard(app.hands)
                root.update()
                app.hands.panel.dismiss()
                for fn in (app.focus,app.reminders,lambda:panels.picker(root,'Coding',['VS Code','XAMPP'],True)):
                    root.after(350,lambda:root.grab_current().dismiss())
                    fn()
                    root.update()
                    assert not root.grab_current()
                if failures:
                    raise RuntimeError(failures)
            finally:
                app.shell.quit()
if __name__=='__main__':
    run()
