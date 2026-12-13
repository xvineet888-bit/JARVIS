import os,io,base64,threading,time
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import filedialog as fd
from panels import mb,sd,picker,Sheet,button
import local

BG='#100f15'
FG='#fff6ea'
MINT='#ffc492'
SLATE='#292531'
DIM='#c0b8bf'

def btn(parent,text,fn,accent=False,**pack):
    b=tk.Button(parent,text=text,command=fn,bg=MINT if accent else SLATE,fg=BG if accent else FG,
                activebackground='#99deeb',relief='flat',cursor='hand2',font=('Segoe UI',10),
                padx=9,pady=5,anchor='w')
    b.pack(**pack)
    return b

class Workspace:
    def setup(self,home,legacy):
        self.store=local.Store(home,legacy)
        self.data=self.store.data
        self.history=self.data['chats'][self.data['active']]
        self.last_moves=[]
        self.installed={}
        self.scanned=False
        def scan():
            try:
                self.installed=local.apps()
            finally:
                self.scanned=True
        threading.Thread(target=scan,daemon=True).start()
        self.side=tk.Frame(self.root,bg=BG,width=195)
        self.side.pack(side='left',fill='y')
        self.side.pack_propagate(False)
        def title(text):
            tk.Label(self.side,text=text,bg=BG,fg=DIM,font=('Segoe UI',9,'bold')).pack(anchor='w',padx=14,pady=7)
        title('PERSONAL   /   04')
        btn(self.side,'＋   New chat',lambda:self.change('New'),True,fill='x',padx=10)
        self.chats=tk.Listbox(self.side,bg=BG,fg=FG,selectbackground='#23545f',relief='flat',
                              exportselection=False,height=3,font=('Segoe UI',10))
        self.chats.pack(fill='both',expand=True,padx=10,pady=6)
        self.chats.bind('<<ListboxSelect>>',self.switch)
        row=tk.Frame(self.side,bg=BG)
        row.pack()
        for action in ('Rename','Delete'):
            btn(row,action,lambda v=action:self.change(v),side='left',padx=2)
        btn(self.side,'◆   Toolbox',lambda:self.guard(self.tools_menu),True,fill='x',padx=10,pady=6)
        for label,fn in [('Projects',self.projects),('Find apps',self.find_apps),('Reminders',self.reminders),
                         ('Organize files',self.organize),('Analyze screen',self.capture),
                         ('Media controls',self.controls),('My preferences',self.preferences)]:
            btn(self.side,label,lambda f=fn:self.guard(f),fill='x',padx=10,pady=2)

        self.sync()
        self.root.after(1200,self.tick)

    def guard(self,fn):
        if self.busy:
            return
        self.toggle()
        try:
            fn()
        except (ValueError,OSError,ImportError) as exc:
            mb.showerror('Jarvis',str(exc))

    def sync(self):
        self.chats.delete(0,'end')
        for n in self.data['chats']:
            self.chats.insert('end','  '+n)
        i=list(self.data['chats']).index(self.data['active'])
        self.chats.selection_set(i)
        self.chats.see(i)

    def switch(self,event):
        selected=self.chats.curselection()
        if selected:
            n=list(self.data['chats'])[selected[0]]
            if n!=self.data['active']:
                self.change('Switch',n)

    def change(self,action,n=None):
        if self.busy:
            self.sync()
            return
        self.toggle()
        if action in ('New','Rename'):
            n=sd.askstring(action,'Chat title')
            if not n:
                return
        if action=='Delete' and not mb.askyesno('Delete chat','Delete “'+self.data['active']+'” from Jarvis Cinema?',default='no'):
            return
        try:
            self.history=self.store.chat(action,n)
        except (OSError,ValueError) as exc:
            mb.showerror('Chat',str(exc))
            return
        self.sync()
        self.reset()
        self.entry.delete(0,'end')
        self.hint.config(text='')
        self.box.config(state='normal')
        for widget in self.box.winfo_children():
            widget.destroy()
        self.box.delete('1.0','end')
        if not self.history:
            self.show('JARVIS','New conversation · '+self.data['active'])
        for q,a in self.history:
            self.show('YOU',q)
            self.show('JARVIS',a)
        self.entry.focus_set()

    def suggest(self,event=None):
        text=self.entry.get().lower().strip()
        options=['open '+n for n in self.actions.base|self.actions.custom]
        options+=list(self.actions.routines)+['project '+n for n in self.data['projects']]
        options+=['tasks','add task ','notes','focus','clipboard','weather ','news','find file ','toolbox']
        options+=list(local.MEDIA)+['remind me to ','reminders','organize downloads','analyze screen','find apps','system report','why is my laptop slow','remember ','my notes']
        if text.startswith('open ') and len(text)>6:
            options+=['open '+n for n in self.installed]
        self.matches=[n for n in dict.fromkeys(options) if text and n.startswith(text) and n!=text][:3] if self.data['suggest'] else []
        self.hint.config(text=('Tab  →  '+'    ·    '.join(self.matches)) if self.matches else '')

    def complete(self,event):
        self.suggest()
        if self.matches:
            self.entry.delete(0,'end')
            self.entry.insert(0,self.matches[0])
            self.suggest()
            return 'break'

    def preferences(self):
        d=self.data
        rows=['Display name · '+d['name'],'Command suggestions · '+('On' if d['suggest'] else 'Off'),
              'Add a private note']+['Remove · '+n for n in d['notes']]
        _,ids=picker(self.root,'Preferences and local memory',rows,verbs=('Change',))
        if not ids:
            return
        i=ids[0]
        if i==0:
            v=sd.askstring('Display name','How should Jarvis greet you?')
            if v and v.strip():
                d['name']=v.strip()[:24]
                self.greeting.config(text='Welcome back, '+d['name'])
        elif i==1:
            d['suggest']=not d['suggest']
            self.suggest()
        elif i==2:
            v=sd.askstring('Local note','Save a preference or note. This stays on this PC.')
            if v:
                d['notes'].append(v)
        elif mb.askyesno('Remove note','Remove the selected note from preferences?'):
            d['notes'].pop(i-3)
        self.store.save()

    def projects(self):
        projects=self.data['projects']
        names=sorted(projects,key=lambda n:-projects[n]['count'])
        rows=['＋ Register a folder']+[f"{n}   ·   {projects[n]['count']} launches   ·   {projects[n]['path']}" for n in names]
        verb,ids=picker(self.root,'Projects   /   VS Code',rows,verbs=('Open or register','Forget'))
        if not ids:
            return
        if ids[0]==0:
            if verb=='Forget':
                return
            path=fd.askdirectory(title='Choose a trusted project folder')
            if path:
                n=sd.askstring('Project','Shortcut name',initialvalue=Path(path).name)
                if n and n.strip():
                    n=n.strip().lower()
                    if n in projects and not mb.askyesno('Replace project',n+' already exists. Replace?'):
                        return
                    projects[n]=dict(path=path,count=0)
                    self.store.save()
                    self.show('JARVIS','Saved. Type “project '+n+'” to open it in VS Code.')
        else:
            n=names[ids[0]-1]
            if verb=='Forget':
                if mb.askyesno('Forget project','Remove this shortcut? The folder stays untouched.'):
                    del projects[n]
                    self.store.save()
            else:
                self.submit('project '+n)

    def find_apps(self):
        if not self.installed:
            return mb.showinfo('Apps','No Start menu links found.' if self.scanned else 'Still scanning. Try again shortly.')
        names=sorted(self.installed)
        _,ids=picker(self.root,'Start menu   /   search by name',names)
        if ids:
            self.open_link(names[ids[0]])

    def open_link(self,name):
        path=self.installed[name]
        if mb.askyesno('Launch Start menu shortcut?',path,default='no'):
            os.startfile(path)
            return 'Requested launch of '+name
        return 'Canceled.'

    def controls(self):
        _,ids=picker(self.root,'Windows media keys',list(local.MEDIA),verbs=('Send key',))
        if ids:
            self.submit(list(local.MEDIA)[ids[0]])

    def reminders(self):
        entries=self.data['reminders']
        rows=['＋ Add reminder']+[datetime.fromtimestamp(t).strftime('%d %b %Y · %I:%M %p')+'  '+n for t,n in entries]
        _,ids=picker(self.root,'Reminders   /   local time',rows,verbs=('Add or remove',))
        if ids:
            if ids[0]==0:
                v=sd.askstring('New reminder','Example: practice DSA at 7 PM')
                if v:
                    self.submit('remind me '+v)
            elif mb.askyesno('Cancel reminder',rows[ids[0]]+'?'):
                entries.pop(ids[0]-1)
                self.store.save()

    def tick(self):
        try:
            entries=self.data['reminders']
            if not self.root.grab_current() and entries and entries[0][0]<=time.time():
                item=entries[0]
                if not self.hands.alert('Reminder. '+item[1]):
                    self.shell.show()
                    self.root.bell()
                    mb.showinfo('Jarvis reminder',item[1],parent=self.root)
                entries.remove(item)
                self.store.save()
        finally:
            self.root.after(1500,self.tick)

    def organize(self,downloads=False):
        undo=False
        if downloads:
            folder=(self.actions.base|self.actions.custom)['downloads'][1]
        else:
            choices=['Preview Downloads','Choose another local folder']
            if self.last_moves:
                choices.append('Undo last batch · '+str(len(self.last_moves))+' files')
            _,ids=picker(self.root,'Organize files by type',choices,verbs=('Preview',))
            if not ids:
                return
            if ids[0]==0:
                return self.organize(True)
            undo=ids[0]==2
            folder=None if undo else fd.askdirectory()
        if not undo and not folder:
            return
        rows=self.last_moves if undo else local.preview(folder)
        if not rows:
            return mb.showinfo('Organizer','No eligible files. Existing destinations and links are skipped.')
        labels=[f'{b.parent.name}/{b.name} → {a.name}' if undo else f'{a.name} → {b.parent.name}/' for a,b,_ in rows]
        _,ids=picker(self.root,('Restore to ' if undo else 'Move within ')+str(rows[0][0].parent),
                     labels,True,('Review selection',))
        if not ids:
            return
        batch=[rows[i] for i in ids]
        if not mb.askyesno('Confirm moves',f'Move {len(batch)} selected files? No existing files will be replaced.',default='no'):
            return
        done,skipped=local.move(batch,undo)
        if undo:
            restored={target for _,target,_ in done}
            self.last_moves=[row for row in rows if row[0] not in restored]
        elif done:
            self.last_moves=done
        mb.showinfo('Organizer',f'Moved {len(done)}. Skipped {len(skipped)}.\n'+'\n'.join(skipped[:10]))

    def capture(self):
        if not self.key:
            return mb.showinfo('Analyze screen','Enable Gemini first. You can preview or cancel before sending.')
        from PIL import ImageGrab,ImageTk
        if not mb.askokcancel('Capture primary display','Jarvis will hide for two seconds. Close private windows first. Nothing is sent until you approve the preview.'):
            return
        def take():
            try:
                image=ImageGrab.grab()
                image.thumbnail((2400,1600))
                buf=io.BytesIO()
                image.convert('RGB').save(buf,format='JPEG',quality=90)
            except Exception as e:
                mb.showerror('Capture failed',str(e))
                return
            finally:
                self.root.deiconify()
                self.busy=False
            win=Sheet(self.root,'Review before sending to Gemini')
            image.thumbnail((min(780,self.root.winfo_width()-150),int(self.root.winfo_screenheight()*.52)))
            photo=ImageTk.PhotoImage(image)
            win.preview=photo
            tk.Label(win,image=photo).pack(padx=10,pady=8)
            tk.Label(win,text='Send the full capture, prompt and recent Gemini context to Google?',bg=BG,fg=FG).pack()
            e=tk.Entry(win,bg=SLATE,fg=FG,insertbackground=MINT,relief='flat')
            e.insert(0,'Explain the visible issue and suggest next steps.')
            e.pack(fill='x',padx=12,pady=8)
            def send():
                question=e.get().strip()
                if question and self.key:
                    win.destroy()
                    payload={'inline_data':{'mime_type':'image/jpeg','data':base64.b64encode(buf.getvalue()).decode()}}
                    self.submit(question,payload,'Screen')
            button(win,'Cancel',win.destroy,side='left',padx=12,pady=8)
            button(win,'Send to Gemini',send,True,side='right',padx=12)
            win.bind('<Escape>',lambda e:win.destroy())
            self.root.wait_window(win)
        self.busy=True
        self.root.withdraw()
        self.root.after(2000,take)

    def route(self,raw):
        q=raw.strip().lower().rstrip('.?!')
        d=self.data
        if self.studio_route(raw):
            return True
        menus={'reminders':self.reminders,'list reminders':self.reminders,'find apps':self.find_apps,
               'organize downloads':lambda:self.organize(True),'organize files':self.organize,
               'analyze screen':self.capture,'my projects list':self.projects,'preferences':self.preferences,
               'media controls':self.controls}
        if q in menus:
            self.guard(menus[q])
            return True
        if q in local.MEDIA:
            result=local.media(q)
        elif q.startswith('remind me '):
            item=local.reminder(raw)
            d['reminders'].append(item)
            d['reminders'].sort()
            self.store.save()
            result=datetime.fromtimestamp(item[0]).strftime('Reminder set for %d %b · %I:%M:%S %p')+' — '+item[1]
        elif q.startswith('remember '):
            d['notes'].append(raw[9:])
            self.store.save()
            result='Saved in My preferences on this PC.'
        elif q=='my notes':
            result='\n'.join(d['notes']) or 'No notes saved.'
        elif q.startswith('project '):
            n=q[8:].strip()
            if n not in d['projects']:
                result='Register that folder using Projects first.'
            else:
                item=d['projects'][n]
                code=(self.actions.base|self.actions.custom)['vs code'][1]
                if not mb.askyesno('Open in VS Code?',item['path'],default='no'):
                    return True
                result=local.project(code,item['path'])
                item['count']+=1
                self.store.save()
        elif q.startswith('open ') and self.actions.plan(q) is None and q[5:] in self.installed:
            result=self.open_link(q[5:])
        else:
            return False
        self.show('JARVIS',result)
        return True
