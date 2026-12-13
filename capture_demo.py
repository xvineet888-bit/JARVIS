"""Capture isolated sample data only. Render Tk windows off personal profiles."""
import tempfile,os
from pathlib import Path

def run():
    with tempfile.TemporaryDirectory() as tmp:
        os.environ['LOCALAPPDATA']=tmp
        import tkinter as tk
        from unittest.mock import patch
        from PIL import ImageGrab
        import main,preferences
        out=Path(__file__).parent/'docs/screenshots'
        out.mkdir(parents=True,exist_ok=True)
        root=tk.Tk()
        def sample():
            return [('CPU',12,'Demo sample'),('RAM',48,'Demo sample'),('BATTERY',91,'Plugged in'),('DISK USED',50,'Demo sample')],[('Example',128*2**20)]
        def save(widget,name):
            widget.update_idletasks()
            widget.lift()
            widget.update()
            x,y=widget.winfo_rootx(),widget.winfo_rooty()
            img=ImageGrab.grab(bbox=(x,y,x+widget.winfo_width(),y+widget.winfo_height()))
            if img.convert('L').getextrema()[1]<20:
                raise RuntimeError('No visible desktop. Run on Windows in an interactive session.')
            img.save(out/name)
        with patch('dashboard.snapshot',sample),patch('local.apps',return_value={}):
            app=main.Desktop(root)
            root.geometry('1100x700+0+0')
            root.update()
            app.draw(*sample())
            app.show('YOU','Hey Jarvis, what can you do?')
            app.show('JARVIS','Try “open calculator”, “start coding” or “weather Delhi”.')
            app.cinema.paint()
            root.update()
            save(root,'dashboard.png')
            preferences.dashboard(app.hands)
            save(app.hands.panel,'settings.png')
            app.shell.quit()
if __name__=='__main__':
    run()
