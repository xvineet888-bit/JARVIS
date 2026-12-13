import math,os,time,threading,queue,subprocess
import tkinter as tk
from tkinter import filedialog as fd
from panels import mb,sd,Sheet,button
from pathlib import Path
import services,windows
from workbench import picker,btn,BG,FG,MINT,SLATE

LIGHT={'#08121f':'#edf3f8','#0d1b2d':'#e0eaf3','#122338':'#ffffff','#1b3049':'#cedfeb',
       '#1c3950':'#d2eaef','#eef6ff':'#142b3d','#edf5ff':'#12283a','#a2b7cf':'#405d73',
       '#98b2ce':'#42627c','#2a4055':'#c9d9e8','#55efda':'#007d75','#081625':'#e3edf8',
       '#ceecff':'#123050','#86e8ff':'#074880','#8feada':'#07554e','#214661':'#125260',
       '#23545f':'#125260','#152c43':'#e5ecf6'}

def tint(widget,light):
    colors=LIGHT if light else {v:k for k,v in LIGHT.items()}
    def apply(w):
        try:
            if isinstance(w,tk.Toplevel):
                return
            keys=w.keys()
            for key in ('background','foreground','insertbackground','selectcolor','activebackground','activeforeground'):
                if key in keys:
                    value=str(w.cget(key)).lower()
                    if value in colors:
                        w.configure(**{key:colors[value]})
            if isinstance(w,tk.Button) and str(w.cget('bg')) in ('#007d75',MINT):
                w.config(fg='white' if light else BG)
            if isinstance(w,tk.Text):
                for tag in w.tag_names():
                    if tag=='sel':
                        continue
                    for opt in ('foreground','background'):
                        val=str(w.tag_cget(tag,opt)).lower()
                        if val in colors:
                            w.tag_config(tag,**{opt:colors[val]})
            for child in w.winfo_children():
                apply(child)
        except tk.TclError:
            pass
    apply(widget)

class Studio:
    def mount(self,head,body):
        self.body=body
        self.online=queue.SimpleQueue()
        self.running_job=False
        self.shell=windows.Shell(self)
        self.timer=None
        self.data.setdefault('tasks',[])
        self.data.setdefault('light',False)
        self.data.setdefault('profile','')
        self.data.setdefault('personal',False)
        btn(head,'Tray',self.shell.hide,side='right',padx=3)
        btn(head,'Theme',self.theme,side='right',padx=3)
        self.clock=btn(head,'Focus',lambda:self.guard(self.focus),side='right',padx=3)
        self.root.bind('<Control-b>',lambda e:self.collapse())
        if self.data['light']:
            tint(self.root,True)
        self.root.after(200,self.pulse)
        self.root.after(200,self.receive)
        self.root.after(900,self.timer_tick)

    def collapse(self):
        if self.side.winfo_manager():
            self.side.pack_forget()
        else:
            self.side.pack(side='left',fill='y',before=self.body)

    def theme(self):
        self.data['light']=not self.data['light']
        tint(self.root,self.data['light'])
        self.store.save()

    def pulse(self):
        if (self.orb.winfo_viewable() and not getattr(getattr(self,'cinema',None),'page',None)):
            c=self.orb
            c.delete('all')
            t=time.monotonic()
            color='#05796b' if self.data['light'] else MINT
            for radius,speed,col in [(20,75,color),(15,-100,'#519df6')]:
                c.create_arc(24-radius,24-radius,24+radius,24+radius,start=t*speed%360,
                             extent=270,width=2,style='arc',outline=col)
            r=7+(3 if self.busy else 1.5)*math.sin(t*(6 if self.busy else 2))
            c.create_oval(24-r,24-r,24+r,24+r,fill=color,outline='')
        self.root.after(90 if (self.orb.winfo_viewable() and not getattr(getattr(self,'cinema',None),'page',None)) else 800,self.pulse)

    def timer_tick(self):
        try:
            if self.timer:
                kind,end=self.timer
                left=max(0,math.ceil(end-time.time()))
                self.clock.config(text=f'{kind} {left//60:02}:{left%60:02}')
                if left==0 and not self.root.grab_current():
                    self.timer=None
                    self.clock.config(text='Focus')
                    if self.hands.alert(kind+" session completed."):
                        return
                    self.shell.show()
                    self.root.bell()
                    if kind=='Focus' and mb.askyesno('Session complete','Start a five-minute break?'):
                        self.timer=('Break',time.time()+300)
                    elif kind=='Break':
                        mb.showinfo('Break complete','Ready for your next session.')
        finally:
            self.root.after(950,self.timer_tick)

    def focus(self):
        if self.timer:
            if mb.askyesno('Timer','Stop this timer?'):
                self.timer=None
                self.clock.config(text='Focus')
            return
        mins=sd.askinteger('Focus session','Minutes of uninterrupted work',initialvalue=25,minvalue=1,maxvalue=180)
        if mins:
            self.timer=('Focus',time.time()+60*mins)

    def tasklist(self):
        tasks=self.data['tasks']
        rows=['＋ Add a task']+[('✓  ' if done else '○  ')+label for label,done in tasks]
        verb,ids=picker(self.root,'Tasks · select a row',rows,verbs=('Add or toggle','Edit','Delete'))
        if not ids:
            return
        i=ids[0]-1
        if i<0 or verb=='Edit':
            label=sd.askstring('Task','Task description',initialvalue='' if i<0 else tasks[i][0])
            if label and label.strip():
                if i<0:
                    tasks.append([label.strip(),False])
                else:
                    tasks[i][0]=label.strip()
        elif verb=='Delete':
            if mb.askyesno('Delete task',tasks[i][0]+'?',default='no'):
                tasks.pop(i)
        else:
            tasks[i][1]=not tasks[i][1]
        self.store.save()

    def notes(self):
        notes=self.data['notes']
        verb,idx=picker(self.root,'Local notes',['＋ New note']+[n[:90] for n in notes],verbs=('View or edit','Delete'))
        if not idx:
            return
        i=idx[0]-1
        if verb=='Delete':
            if i>=0 and mb.askyesno('Delete note','Remove this note?',default='no'):
                notes.pop(i)
                self.store.save()
            return
        w=Sheet(self.root,'Local note')
        w.configure(bg=BG)
        text=tk.Text(w,width=62,height=14,bg=SLATE,fg=FG,insertbackground=MINT,wrap='word')
        text.pack(padx=12,pady=12)
        if i>=0:
            text.insert('1.0',notes[i])
        def save():
            value=text.get('1.0','end-1c').strip()
            if value:
                if i<0:
                    notes.append(value)
                else:
                    notes[i]=value
                self.store.save()
                w.destroy()
        button(w,'Save locally',save,True,side='right',padx=12,pady=8)
        button(w,'Cancel',w.destroy,side='right',pady=8)
        text.focus_set()

    def clipboard(self):
        action,ids=picker(self.root,'Clipboard · text only',['Trim lines','Unique lines','UPPERCASE','lowercase','Title case'],verbs=('Preview',))
        if not ids:
            return
        try:
            raw=self.root.clipboard_get()
        except tk.TclError:
            return mb.showinfo('Clipboard','Copy some plain text first.')
        output=services.clip(raw,['Trim lines','Unique lines','UPPERCASE','lowercase','Title case'][ids[0]])
        if mb.askyesno('Replace clipboard?',output[:500]+('…' if len(output)>500 else ''),default='no'):
            self.root.clipboard_clear()
            self.root.clipboard_append(output)

    def personalize(self):
        info='Only this profile is included with future AI questions. It goes to Google when Gemini is on. Keep secrets out. Leave empty to turn off.'
        value=sd.askstring('AI profile',info,initialvalue=self.data['profile'])
        if value is not None:
            self.data['profile']=value.strip()[:800]
            self.data['personal']=bool(self.data['profile'])
            self.reset()
            self.store.save()

    def tools_menu(self):
        try:
            auto=windows.startup_path().exists()
        except KeyError:
            auto=False
        menu=[('Tasks',self.tasklist),('Notes',self.notes),('Focus timer',self.focus),
              ('Clipboard tools',self.clipboard),('Find files',self.search_files),
              ('Weather',self.city),('News',self.headlines),
              ('AI profile · '+('on' if self.data['personal'] else 'off'),self.personalize),
              ('Launch at sign-in · '+('on' if auto else 'off'),lambda:self.auto(not auto)),
              ('Ctrl + Alt + J · '+('active' if self.shell.hot else 'unavailable'),self.keyinfo)]
        _,ids=picker(self.root,'Toolbox · type to filter',[label for label,fn in menu],verbs=('Choose',))
        if ids:
            menu[ids[0]][1]()

    def keyinfo(self):
        mb.showinfo('Keyboard','Ctrl + Alt + J brings Jarvis forward while running. If unavailable, check for another copy or shortcut conflict. Ctrl + B toggles the sidebar.')

    def auto(self,on):
        if mb.askyesno('Windows sign-in',('Start Jarvis on sign-in?' if on else 'Remove the Jarvis sign-in shortcut?'),default='no'):
            try:
                windows.startup(on)
            except Exception:
                return mb.showerror('Startup','Could not change the Windows startup shortcut.')
            mb.showinfo('Windows sign-in','Enabled.' if on else 'Disabled.')

    def submit_job(self,title,fn,done):
        if self.running_job:
            return mb.showinfo('Jarvis','Another lookup is in progress.')
        self.running_job=True
        self.hint.config(text=title+'…')
        def worker():
            try:
                self.online.put((done,fn(),None))
            except Exception as exc:
                self.online.put((None,None,title+' failed. Check the input or connection and retry. ('+type(exc).__name__+')'))
        threading.Thread(target=worker,daemon=True).start()

    def receive(self):
        try:
            if not self.online.empty() and not self.busy and not self.root.grab_current():
                done,data,error=self.online.get()
                self.running_job=False
                self.hint.config(text='')
                if error:
                    mb.showerror('Jarvis',error)
                else:
                    done(data)
        except OSError as exc:
            mb.showerror('Could not open item',str(exc))
        finally:
            self.root.after(250,self.receive)

    def city(self,name=None):
        name=name or sd.askstring('Weather · Open-Meteo','City to look up')
        if name:
            self.submit_job('Weather',lambda:services.weather(name),lambda value:mb.showinfo('Weather · Open-Meteo',value.replace('## ','').replace('**','')))

    def headlines(self,topic=None):
        if topic not in services.FEEDS:
            _,ids=picker(self.root,'BBC News · section',list(services.FEEDS))
            if not ids:
                return
            topic=list(services.FEEDS)[ids[0]]
        def display(items):
            _,idx=picker(self.root,'BBC News · '+topic,[row[0] for row in items],verbs=('Read in browser',))
            if idx:
                os.startfile(items[idx[0]][1])
        self.submit_job('BBC News',lambda:services.news(topic),display)

    def search_files(self,query=None):
        query=query or sd.askstring('Find files','Part of the filename')
        if not query or not query.strip():
            return
        folder=fd.askdirectory(title='Choose the folder to search')
        if not folder:
            return
        def show(result):
            paths,limited=result
            if not paths:
                return mb.showinfo('Files','No matches found in scanned folders.')
            _,ids=picker(self.root,'Matching files'+(' · partial results' if limited else ''),paths,verbs=('Show in Explorer',))
            if ids:
                subprocess.Popen([str(Path(os.environ['SystemRoot'])/'explorer.exe'),'/select,',paths[ids[0]]])
        self.submit_job('Searching filenames',lambda:services.files(folder,query.strip()),show)

    def studio_route(self,raw):
        q=raw.lower().strip().rstrip('?.!')
        menu={'tasks':self.tasklist,'notes':self.notes,'clipboard':self.clipboard,'focus':self.focus,
              'pomodoro':self.focus,'weather':self.city,'news':self.headlines,'find files':self.search_files,
              'toolbox':self.tools_menu,'toggle theme':self.theme,'toggle sidebar':self.collapse}
        if q.startswith('weather ') and len(q)>90:
            self.show('JARVIS','Use weather followed by a short city name.')
            return True
        if q in menu:
            self.guard(menu[q])
        elif q.startswith('add task '):
            self.data['tasks'].append([raw[9:].strip(),False])
            self.store.save()
            self.show('JARVIS','Added to Tasks.')
        elif q.startswith('weather '):
            self.city(q[8:])
        elif q.endswith(' news') and q[:-5] in services.FEEDS:
            self.headlines(q[:-5])
        elif q.startswith('find file '):
            self.search_files(raw[10:])
        elif q.startswith('open ') and self.actions.plan(q) is None and q[5:] not in self.installed:
            matches=services.ranked(q[5:],list(self.installed))
            if not matches:
                return False
            _,ids=picker(self.root,'Possible apps · choose one',matches)
            if ids:
                self.show('JARVIS',self.open_link(matches[ids[0]]))
        else:
            return False
        return True
