"""Local state and tools. No network access or AI execution."""
import privacy
import os, re, json, subprocess, ctypes, stat
from datetime import datetime, timedelta
from pathlib import Path


class Store:
    def __init__(self,home,legacy):
        self.path=home/'workspace41.dat'
        previous=home/'voice4.json'
        if not previous.exists():
            previous=home/'studio3.json'
        if not previous.exists():
            previous=home/'workbench.json'
        if previous.exists() and not self.path.exists():
            old=json.loads(previous.read_text(encoding='utf8'))
            if not isinstance(old,dict) or not isinstance(old.get('chats'),dict) or old.get('active') not in old['chats']:
                raise ValueError('Invalid previous workspace')
            self.data=old
            if 'voice4' in old:
                old['voice4'].update(auto=False,cloud=False,tray=False,review=True,askcloud=True)
            self.save()
        if self.path.exists():
            self.data=privacy.read(self.path)
            if not isinstance(self.data,dict) or not isinstance(self.data.get('chats'),dict) or self.data.get('active') not in self.data['chats']:
                raise ValueError('Invalid workspace')
        else:
            self.data=dict(chats={'General':legacy},active='General',name='there',projects={},
                           reminders=[],notes=[],recent=[],suggest=True)
            self.save()

    def save(self):
        privacy.write(self.path,self.data)

    def chat(self,action,name=None):
        d=self.data
        chats=d['chats']
        now=d['active']
        if action in ('New','Rename'):
            name=(name or '').strip()
            if not name or len(name)>48 or name in chats:
                raise ValueError('Choose a unique title of 1–48 characters.')
            chats[name]=[] if action=='New' else chats.pop(now)
        elif action=='Delete':
            del chats[now]
            if not chats:
                chats['General']=[]
            name=next(iter(chats))
        elif name not in chats:
            raise ValueError('Unknown conversation')
        d['active']=name
        self.save()
        return chats[name]


def reminder(text,now=None):
    now=now or datetime.now()
    text=re.sub(r'^remind me\s+(?:to\s+)?','',text.strip(),flags=re.I)
    rel=r'in\s+(\d{1,5})\s*(seconds?|secs?|minutes?|mins?|hours?|hrs?|days?)'
    absolute=r'(tomorrow\s+)?at\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)?'
    for pattern in (rel,absolute):
        m=re.fullmatch(r'(.+?)\s+'+pattern,text,re.I)
        if m:
            task,*fields=m.groups()
        else:
            m=re.fullmatch(pattern+r'\s+(?:to\s+)?(.+)',text,re.I)
            if not m:
                continue
            *fields,task=m.groups()
        if pattern==rel:
            num,unit=fields
            if int(num)<1:
                break
            due=now+timedelta(seconds=int(num)*dict(s=1,m=60,h=3600,d=86400)[unit[0].lower()])
        else:
            tomorrow,h,minute,ampm=fields
            h=int(h)
            if ampm:
                if not 1<=h<=12:
                    break
                h=h%12+12*(ampm.lower()=='pm')
            if h>23 or int(minute or 0)>59:
                break
            due=now.replace(hour=h,minute=int(minute or 0),second=0,microsecond=0)
            if tomorrow or due<=now:
                due+=timedelta(days=1)
        return [due.timestamp(),task.strip()]
    raise ValueError('Try “remind me to practice DSA at 7 PM” or “remind me in 10 minutes to stretch”.')


MEDIA={'volume up':175,'volume down':174,'mute':173,'toggle mute':173,
       'play pause':179,'pause music':179,'next track':176,'previous track':177}
def media(command):
    code=MEDIA[command]
    ctypes.windll.user32.keybd_event(code,0,0,0)
    ctypes.windll.user32.keybd_event(code,0,2,0)
    return 'Media key sent · '+command


def apps():
    # Read Start menu display names without running shortcuts during discovery.
    found={}
    for env in ('APPDATA','ProgramData'):
        if not os.getenv(env):
            continue
        folder=Path(os.environ[env])/'Microsoft/Windows/Start Menu/Programs'
        for path in folder.rglob('*.lnk'):
            if path.is_file() and not re.search('uninstall|remove|unins',path.stem,re.I):
                found.setdefault(path.stem.lower(),str(path))
    return found


def project(code,folder):
    exe=Path(code)
    if not exe.is_file() or exe.name.lower() not in ('code.exe','code - insiders.exe'):
        raise ValueError('Set VS Code to Code.exe in Shortcuts first.')
    if not Path(folder).is_dir() or not Path(folder).is_absolute():
        raise ValueError('Project folder unavailable. Select it again.')
    subprocess.Popen([str(exe),'--new-window',str(folder)])
    return 'Sent this folder to VS Code.'


GROUPS={'Documents':'pdf doc docx odt txt rtf ppt pptx xls xlsx csv',
        'Images':'png jpg jpeg gif webp bmp heic','Audio':'mp3 wav flac m4a ogg',
        'Videos':'mp4 mkv mov avi webm','Archives':'zip rar 7z tar gz'}
TYPES={'.'+ext:k for k,v in GROUPS.items() for ext in v.split()}

def linked(p):
    return p.is_symlink() or bool(getattr(p.lstat(),'st_file_attributes',0)&stat.FILE_ATTRIBUTE_REPARSE_POINT)

def stamp(p):
    s=p.stat()
    return s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns

def preview(folder):
    base=Path(folder)
    if linked(base):
        raise ValueError('Choose a regular local folder.')
    rows=[]
    for src in base.iterdir():
        group=TYPES.get(src.suffix.lower())
        if group and not src.name.startswith(('.', '~')) and src.is_file() and not linked(src):
            dest=base/group/src.name
            if os.path.lexists(dest.parent) and (linked(dest.parent) or not dest.parent.is_dir()):
                continue
            if not os.path.lexists(dest):
                rows.append((src,dest,stamp(src)))
    return sorted(rows)

def move(rows,undo=False):
    moved=[]
    skipped=[]
    for src,dest,identity in rows:
        try:
            if undo:
                src,dest=dest,src
            base=dest.parent if undo else src.parent
            if linked(base) or linked(src.parent) or linked(src) or stamp(src)!=identity:
                raise ValueError()
            dest.parent.mkdir(exist_ok=True)
            if linked(dest.parent) or os.path.lexists(dest):
                raise ValueError()
            if os.name=='nt':
                os.rename(src,dest)  # Windows refuses existing targets
            else:
                os.link(src,dest)
                src.unlink()
            moved.append((src,dest,identity))
        except (ValueError,OSError):
            skipped.append(src.name)
    return moved,skipped
