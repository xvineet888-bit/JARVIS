import privacy
import os,sys,subprocess,threading,queue
from pathlib import Path
ICON=Path(__file__).with_name('jarvis.ico')

def startup_path():
    return Path(os.environ['APPDATA'])/'Microsoft/Windows/Start Menu/Programs/Startup/Jarvis Desktop 41.lnk'

def startup(enable):
    path=startup_path()
    if not enable:
        path.unlink(missing_ok=True)
        return
    import win32com.client
    path.parent.mkdir(exist_ok=True,parents=True)
    shortcut=win32com.client.Dispatch('WScript.Shell').CreateShortcut(str(path))
    exe=Path(sys.executable)
    if getattr(sys,'frozen',False):
        shortcut.TargetPath=str(exe)
        shortcut.Arguments=''
    else:
        shortcut.TargetPath=str(exe.with_name('pythonw.exe'))
        shortcut.Arguments=subprocess.list2cmdline([str(Path(__file__).with_name('main.py'))])
    shortcut.WorkingDirectory=str(exe.parent)
    shortcut.Save()

class Shell:
    def __init__(self,app):
        self.app=app
        self.tray=None
        self.hot=False
        self.ready=False
        self.requests=queue.SimpleQueue()
        root=app.root
        root.protocol('WM_DELETE_WINDOW',self.quit)
        if os.name=='nt':
            try:
                root.iconbitmap(str(ICON))
                import win32gui,win32api,ctypes
                self.gui=win32gui
                wc=win32gui.WNDCLASS()
                wc.lpszClassName='JarvisDesktop'+str(os.getpid())
                wc.hInstance=win32api.GetModuleHandle(None)
                wc.lpfnWndProc=self.wndproc
                atom=win32gui.RegisterClass(wc)
                self.hwnd=win32gui.CreateWindow(atom,'JarvisKey',0,0,0,0,0,0,0,wc.hInstance,None)
                self.user=ctypes.windll.user32
                self.hot=bool(self.user.RegisterHotKey(ctypes.c_void_p(self.hwnd),1,0x4003,ord('J')))
            except Exception as exc:
                privacy.record("hotkey",exc)
                self.hot=False
            try:
                import pystray
                from PIL import Image
                def restore(icon,item):
                    self.requests.put('show')
                def exit_app(icon,item):
                    self.requests.put('quit')
                self.tray=pystray.Icon('JarvisDesktop',Image.open(ICON),'Jarvis Cinema 2',
                    pystray.Menu(pystray.MenuItem('Show Jarvis',restore,default=True),pystray.MenuItem('Exit',exit_app)))
                def on_ready(icon):
                    icon.visible=True
                    self.ready=True
                threading.Thread(target=self.tray.run,args=(on_ready,),daemon=True).start()
            except Exception as exc:
                privacy.record("tray",exc)
                self.tray=None
        root.after(180,self.dispatch)

    def wndproc(self,hwnd,msg,w,l):
        if msg==0x0312:
            self.requests.put('show')
            return 0
        return self.gui.DefWindowProc(hwnd,msg,w,l)

    def dispatch(self):
        r=self.app.root
        if not self.requests.empty() and not r.grab_current() and not self.app.busy:
            action=self.requests.get()
            if action=='quit':
                self.quit()
                return
            self.show()
        r.after(180,self.dispatch)

    def show(self):
        r=self.app.root
        r.deiconify()
        r.lift()
        ui=getattr(self.app,'cinema',None)
        if ui and ui.page:
            (ui.input if ui.page=='chat' else ui.canvas).focus_force()
        else:
            self.app.entry.focus_force()

    def hide(self):
        if self.ready:
            self.app.root.withdraw()
        else:
            self.app.root.iconify()

    def quit(self):
        self.app.hands.audio.off()
        if self.hot:
            import ctypes
            self.user.UnregisterHotKey(ctypes.c_void_p(self.hwnd),1)
        if hasattr(self,'hwnd'):
            self.gui.DestroyWindow(self.hwnd)
        if self.ready:
            self.tray.stop()
        self.app.root.destroy()
