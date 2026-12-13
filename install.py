"""Install a dedicated, user-local source distribution. No admin privileges."""
from pathlib import Path
import sys,shutil,subprocess,os

RUNTIME='panels cinema actions cloud dashboard extras handsfree local main phrases preferences privacy services speechio studio tuning windows workbench'.split()
FILES=['art/moon.png','art/scenes.png']+[n+'.py' for n in RUNTIME]+['jarvis.ico','Start.bat','requirements.txt','README.txt','README.md','SECURITY.md']

def install():
    if sys.platform!='win32' or sys.maxsize<2**32 or sys.version_info<(3,11):
        raise SystemExit('Requires 64-bit Windows Python 3.11 or later.')
    dest=Path(os.environ['LOCALAPPDATA'])/'Programs/JarvisCinema'
    source=Path(__file__).resolve().parent
    dest.mkdir(parents=True,exist_ok=True)
    for name in FILES:
        (dest/name).parent.mkdir(exist_ok=True,parents=True)
        shutil.copy2(source/name,dest/name)
    interpreter=dest/'.venv/Scripts/python.exe'
    if not interpreter.exists():
        subprocess.run([sys.executable,'-m','venv',str(dest/'.venv')],check=True)
    subprocess.run([str(interpreter),'-m','pip','install','-r','requirements.txt'],cwd=dest,check=True)
    subprocess.run([str(interpreter),'-c','import win32crypt, win32com.client, main, sounddevice, vosk, pystray'],cwd=dest,check=True)
    subprocess.run([str(interpreter),str(Path(__file__).resolve()),'--shortcut'],cwd=dest,check=True)
    print('Installed. Open Jarvis Cinema from the Windows Start menu.')

def shortcut():
    import win32com.client
    dest=Path.cwd()
    path=Path(os.environ['APPDATA'])/'Microsoft/Windows/Start Menu/Programs/Jarvis Cinema.lnk'
    path.parent.mkdir(exist_ok=True,parents=True)
    link=win32com.client.Dispatch('WScript.Shell').CreateShortcut(str(path))
    link.TargetPath=str(dest/'.venv/Scripts/pythonw.exe')
    link.Arguments=subprocess.list2cmdline([str(dest/'main.py')])
    link.WorkingDirectory=str(dest)
    link.IconLocation=str(dest/'jarvis.ico')
    link.Save()

if __name__=='__main__':
    shortcut() if sys.argv[1:]==['--shortcut'] else install()
