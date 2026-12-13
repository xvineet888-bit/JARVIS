import privacy
import os, re, json
from pathlib import Path
from urllib.parse import urlsplit
import tkinter as tk
from tkinter import filedialog
from panels import sd as simpledialog,mb as messagebox,Sheet,button,picker
import dashboard

HELP = """**Local shortcuts**
Type a shortcut name directly, like “vs code” or “VS Code and XAMPP”. Try “open Downloads”, “open VS Code”, “open XAMPP”, “open Gmail”, “open settings” or “open my projects”.
Choose Shortcuts to add a trusted app, folder or HTTPS site. Select items and save a routine, then type “coding”, “start coding” or “start my coding environment”.
Try “list shortcuts”, “why is my laptop slow?” or “what is using RAM?”."""
ALIASES={'visual studio code':'vs code','vscode':'vs code','code':'vs code','vs-code':'vs code',
         'xamp':'xampp','xampp control panel':'xampp','my projects':'projects',
         'file explorer':'explorer','my coding environment':'coding','coding environment':'coding'}
SITES={'gmail':'https://mail.google.com/','chatgpt':'https://chatgpt.com/',
       'leetcode':'https://leetcode.com/','vercel':'https://vercel.com/',
       'supabase':'https://supabase.com/','localhost':'http://localhost/'}

def normalize(text):
    s=' '.join(text.lower().strip(' .?!').split())
    return ALIASES.get(s,s)

def defaults():
    home=Path.home()
    root=Path(os.getenv('SystemRoot',r'C:\Windows'))
    pf=Path(os.getenv('ProgramFiles',r'C:\Program Files'))
    local=Path(os.getenv('LOCALAPPDATA',home/'AppData/Local'))
    code=[local/'Programs/Microsoft VS Code/Code.exe',pf/'Microsoft VS Code/Code.exe']
    data={name:['web',url] for name,url in SITES.items()}
    for name in ['Downloads','Documents','Desktop','Pictures','Music']:
        path=home/name
        if not path.is_dir() and name in ('Documents','Desktop','Pictures'):
            path=Path(os.getenv('OneDrive',home/'OneDrive'))/name
        data[name.lower()]=['folder',str(path)]
    data.update({'vs code':['app',str(next((p for p in code if p.is_file()),code[0]))],
                 'xampp':['app',r'C:\xampp\xampp-control.exe'],
                 'projects':['folder',r'C:\xampp\htdocs'],
                 'explorer':['app',str(root/'explorer.exe')],
                 'settings':['settings','ms-settings:']})
    for name,exe in [('calculator','calc.exe'),('notepad','notepad.exe'),('paint','mspaint.exe')]:
        data[name]=['app',str(root/'System32'/exe)]
    for name in ['google','github','youtube','wikipedia']:
        data[name]=['web','https://www.'+name+('.org/' if name=='wikipedia' else '.com/')]
    return data

def valid_url(url):
    try:
        u=urlsplit(url)
        return (u.scheme=='https' and bool(u.hostname) and not u.username and not u.password
                and not any(c.isspace() or c in '\\<>"' for c in url))
    except ValueError:
        return False

def launch(item):
    kind,value=item
    if kind=='settings' and value=='ms-settings:':
        os.startfile(value)
    elif kind=='web' and (valid_url(value) or value=='http://localhost/'):
        os.startfile(value)
    elif kind in ('folder','app'):
        p=Path(value)
        if not p.is_absolute() or value.startswith(('\\\\','//')):
            raise ValueError()
        if kind=='folder' and p.is_dir():
            os.startfile(str(p))
        elif kind=='app' and p.suffix.lower()=='.exe' and p.is_file():
            os.startfile(str(p))
        else:
            raise ValueError()
    else:
        raise ValueError()

def report():
    cards,apps=dashboard.snapshot()
    if not cards:
        return apps
    values={name:v for name,v,_ in cards}
    lines=[f"**{n}**  {v:.0f}% · {d}" if v is not None else n+' · '+d for n,v,d in cards]
    lines.append('**Largest working sets**\n'+'\n'.join(f'- {n}  {b/2**20:.0f} MiB' for n,b in apps))
    tips=[]
    if values['RAM']>=80:
        tips.append('Memory is tight. Save work and close unused browser tabs or editors. Leave Windows services running.')
    if values['CPU']>=80:
        tips.append('CPU use is high. Check Task Manager sorted by CPU if this continues.')
    if values['DISK USED']>=90:
        tips.append('Review large files under Settings → System → Storage.')
    lines.append(' '.join(tips) or 'No obvious pressure in this sample. Check Task Manager during the slowdown.')
    lines.append('This is a snapshot. Shared memory can count more than once.')
    return '\n'.join(lines)

class Routine(list):
    pass

class Actions:
    def __init__(self,home):
        self.path=home/'shortcuts41.dat'
        previous=home/'shortcuts.json'
        self.custom={}
        self.routines={'coding':['vs code','xampp','projects']}
        self.base=defaults()
        self.error=False
        if self.path.exists() or previous.exists():
            try:
                obj=privacy.read(self.path) if self.path.exists() else json.loads(previous.read_text(encoding='utf8'))
                custom,routines=obj['custom'],obj['routines']
                if not all(isinstance(i,list) and len(i)==2 and all(isinstance(x,str) for x in i) for i in custom.values()):
                    raise ValueError()
                if not all(isinstance(i,list) and 1<=len(i)<=8 and all(isinstance(x,str) for x in i) for i in routines.values()):
                    raise ValueError()
                self.custom,self.routines=custom,routines
                if not self.path.exists():
                    self.save(custom,routines)
            except (OSError,ValueError,KeyError,TypeError,AttributeError):
                self.error=True

    def save(self,custom,routines):
        if self.error:
            raise OSError(f'Move the unreadable file aside first: {self.path}')
        privacy.write(self.path,dict(custom=custom,routines=routines))
        self.custom,self.routines=custom,routines

    def plan(self,words):
        text=normalize(words)
        items=self.base|self.custom
        if text in ('why is my laptop slow','why is my pc slow','what is using ram','what is using my ram',
                    "what's using ram",'system status','system report','diagnose','ram usage'):
            return report
        if text in ('list shortcuts','list routines','show shortcuts'):
            return lambda:'**Open**  '+', '.join(sorted(items))+'\n**Start**  '+', '.join(sorted(self.routines))
        m=re.fullmatch(r'(?:please )?(open|launch|start) (.+)',text)
        name=text if not m or text in items or text in self.routines else normalize(m[2])
        if name in self.routines:
            return Routine((n,items.get(n)) for n in self.routines[name])
        if name in items:
            return [(name,items[name])]
        parts=list(dict.fromkeys(normalize(n) for n in re.split(r'\s+and\s+|\s*,\s*',name)))
        if 2<=len(parts)<=8 and all(n in items for n in parts):
            return Routine((n,items[n]) for n in parts)
        if m and (m[1]!='open' or text.startswith('please ')):
            return lambda:'Unknown shortcut. Use Shortcuts to add one.'
        return None

def run(plan):
    if callable(plan):
        return plan()
    lines=[]
    for name,item in plan:
        try:
            if not item:
                raise ValueError()
            launch(item)
            lines.append('Requested launch of '+name+'.')
        except (OSError,ValueError,TypeError):
            lines.append('Could not open '+name+'. Set its location in Shortcuts.')
    return '\n'.join(lines)

def manager(root,actions,reserved):
    win=Sheet(root,'Shortcuts')
    def label(t):
        tk.Label(win,text=t,bg='#100f15',fg='#e7d3c9',anchor='w').pack(fill='x',padx=16,pady=6)
    label('Select one or more items below to build a routine. Click again to deselect.')
    box=tk.Listbox(win,selectmode='multiple',exportselection=False,width=74,height=7,
                   bg='#201e27',fg='white',selectbackground='#634437',relief='flat',font=('Consolas',10))
    box.pack(fill='both',expand=True,padx=16)
    names=[]
    def refresh():
        names[:]=sorted(actions.base|actions.custom)
        box.delete(0,'end')
        for n in names:
            box.insert('end',f"{n:17} {(actions.base|actions.custom)[n][1]}")
        routines.delete(0,'end')
        for n,seq in actions.routines.items():
            routines.insert('end',n+'   →   '+', '.join(seq))
    def save(c,r):
        try:
            actions.save(c,r)
            refresh()
        except OSError as exc:
            messagebox.showerror('Cannot save',str(exc),parent=win)
    def change(kind):
        items=[names[i] for i in box.curselection()]
        if kind=='routine':
            if not 1<=len(items)<=8:
                return messagebox.showinfo('Select items','Select 1–8 shortcuts above.',parent=win)
        elif kind=='app':
            value=filedialog.askopenfilename(parent=win,title='Choose a trusted local app',filetypes=[('Windows programs','*.exe')])
        elif kind=='folder':
            value=filedialog.askdirectory(parent=win)
        else:
            value=simpledialog.askstring('Website','HTTPS address',parent=win)
            if value and not valid_url(value):
                return messagebox.showerror('Website','Enter a full HTTPS address.',parent=win)
        if kind!='routine' and not value:
            return
        name=simpledialog.askstring('Name','Name for “start …”' if kind=='routine' else 'Name for “open …”',
                                    parent=win,initialvalue=items[0] if len(items)==1 and kind!='routine' else '')
        if not name:
            return
        n=normalize(name)
        allitems=actions.base|actions.custom
        if not re.fullmatch(r'[\w -]{1,32}',n) or n in reserved or n in (allitems if kind=='routine' else actions.routines):
            return messagebox.showerror('Choose another name','Use a unique short name with letters, numbers, spaces or hyphens.',parent=win)
        if (n in allitems or n in actions.routines) and not messagebox.askyesno('Replace?',f'Replace {n}? This also affects routines that use it.',parent=win):
            return
        if kind=='routine':
            save(actions.custom,actions.routines|{n:items})
        else:
            save(actions.custom|{n:[kind,value]},actions.routines)
    def remove():
        selected={names[i] for i in box.curselection()} & actions.custom.keys()
        if selected and messagebox.askyesno('Remove custom targets?',', '.join(selected)+'\nBuilt-in defaults will return. Missing routine items will be skipped.',parent=win):
            save({n:v for n,v in actions.custom.items() if n not in selected},actions.routines)
    def edit(delete=False):
        if not routines.curselection():
            return
        n=list(actions.routines)[routines.curselection()[0]]
        if delete:
            if messagebox.askyesno('Remove routine?',n,parent=win):
                save(actions.custom,{k:v for k,v in actions.routines.items() if k!=n})
        else:
            box.selection_clear(0,'end')
            for i,k in enumerate(names):
                if k in actions.routines[n]:
                    box.selection_set(i)
    def row(buttons):
        f=tk.Frame(win,bg='#100f15')
        f.pack(pady=8)
        for title,fn in buttons:
            button(f,title,fn,side='left',padx=4)
    row([('App',lambda:change('app')),('Folder',lambda:change('folder')),('Website',lambda:change('web')),
         ('Remove custom',remove),('Save routine',lambda:change('routine'))])
    label('Routines   /   Load a selection, adjust it and save under the same name to replace it.')
    routines=tk.Listbox(win,height=4,exportselection=False,bg='#201e27',fg='#ffc492',relief='flat')
    routines.pack(fill='x',padx=16)
    row([('Load selection',edit),('Remove routine',lambda:edit(True)),('Done',win.destroy)])
    refresh()

def choose(root,plan):
    labels={'vs code':'VS Code','xampp':'XAMPP Control Panel','projects':'Projects'}
    rows=[labels.get(n,n)+'    ·    '+(str(t[1]) if t else 'Missing shortcut') for n,t in plan]
    _,ids=picker(root,'What would you like to open?',rows,True,('Open selected',),
                 disabled={i for i,(_,t) in enumerate(plan) if not t},index=0)
    return [plan[i] for i in ids if plan[i][1]]
