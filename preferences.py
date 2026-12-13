import time
import tkinter as tk
from tkinter import ttk
from panels import mb,sd,Sheet,button as pill
import tuning,windows
from workbench import btn,BG,FG,MINT,SLATE,picker

def dashboard(voice):
    a=voice.a
    if a.busy:
        return mb.showinfo('Settings','Finish the current request first.')
    if getattr(voice,'panel',None) and voice.panel.winfo_exists():
        voice.panel.layer.lift()
        return
    voice.stop()
    voice.monitor=True
    voice.audio.diagnostics=True
    audio=voice.audio
    c=voice.cfg
    parent=a.root
    w=voice.panel=Sheet(parent,'Voice & privacy')
    def label(frame,text,color=FG,size=10):
        widget=tk.Label(frame,text=text,wraplength=550,bg=BG,fg=color,justify='left',anchor='w',
                        font=('Segoe UI',size))
        widget.pack(fill='x',pady=4)
        return widget
    style=ttk.Style(w)
    style.theme_use('clam')
    style.configure('Cinema.TNotebook',background=BG,borderwidth=0)
    style.configure('Cinema.TNotebook.Tab',background=SLATE,foreground=FG,padding=(13,8),font=('Segoe UI',-15))
    style.map('Cinema.TNotebook.Tab',background=[('selected',MINT)],foreground=[('selected',BG)])
    style.configure('Horizontal.TProgressbar',background=MINT,troughcolor=SLATE)
    label(w,'Voice commands pause while this panel is open. Test phrases here without running them.')
    book=ttk.Notebook(w,style='Cinema.TNotebook')
    book.pack(fill='both',expand=True,pady=10)
    def tab(text):
        f=tk.Frame(book,bg=BG,padx=16,pady=12)
        book.add(f,text=' '+text+' ')
        return f
    sound=tab('Microphone')
    teach=tab('Phrases')
    account=tab('Privacy')
    general=tab('Desktop')
    def row(frame):
        f=tk.Frame(frame,bg=BG)
        f.pack(fill='x',pady=5)
        return f
    def button(f,t,fn,strong=False):
        return pill(f,t,fn,strong,side='left',padx=3)
    status=label(sound,'Mic off',MINT,11)
    meter=ttk.Progressbar(sound,maximum=96,length=500)
    meter.pack(fill='x',pady=3)
    level=label(sound,'Input level')
    heard=label(sound,'Last heard · waiting for speech',FG,11)
    calibration=label(sound,'Calibrate in a quiet room. The first voice download requires internet.')
    test_only=[False]
    measure=[None]
    seen=[audio.sample_id]
    values=[]
    def nested(fn):
        try:
            fn()
        except Exception as e:
            mb.showerror('Settings',str(e),parent=w)
        finally:
            if w.winfo_exists():
                w.layer.grab_set()
                refresh()
    def mic():
        if voice.active:
            voice.disable()
            test_only[0]=False
        else:
            test_only[0]=True
            voice.enable()
        measure[0]=None
    def begin():
        if not voice.ready or audio.speaking:
            return mb.showinfo('Calibration','Start the microphone and wait until it is ready and silent.',parent=w)
        measure[0]=time.monotonic()+4
        values.clear()
    def reset():
        c['threshold']=-96
        audio.threshold=-96
        measure[0]=None
        voice.save()
        calibration.config(text='Filter disabled.')
    r=row(sound)
    toggle=button(r,'Test mic',mic,True)
    button(r,'Calibrate · 4 s',begin)
    button(r,'Reset filter',reset)
    button(r,'Test speaker',lambda:voice.say('Hello. Your speaker is working.',False))
    r=row(sound)
    button(r,'Voice & language options',lambda:nested(voice.settings))
    def start():
        test_only[0]=False
        if not voice.active:
            voice.enable()
        close()
    button(r,'Use hands-free mode',start,True)
    label(sound,'Test mic switches off when you close settings. Select Use hands-free mode to keep listening.',color='#e7d3c9')
    def loop():
        if not w.winfo_exists():
            return
        toggle.rename('Mic off' if voice.active else 'Test mic')
        value=audio.level if voice.ready else -96
        meter['value']=96+value
        status.config(text=(voice.mic if voice.ready else 'Loading model…' if voice.active else 'Mic off')+' · '+c['lang'])
        level.config(text=f"Input {value} dBFS    /    Phrase threshold "+(str(c['threshold'])+' dBFS' if c['threshold']>-96 else 'off'))
        heard.config(text='Last heard · '+(voice.test_text[:110] or 'waiting for speech'))
        if measure[0] is not None:
            left=measure[0]-time.monotonic()
            if seen[0]!=audio.sample_id:
                seen[0]=audio.sample_id
                values.append(value)
            if left>0:
                calibration.config(text=f'Stay quiet for {left:.1f} seconds…')
            else:
                measure[0]=None
                try:
                    c['threshold']=audio.threshold=tuning.threshold(values)
                    voice.save()
                    calibration.config(text='Saved. Try a command now. Reset the filter if your voice is too quiet.')
                except ValueError as e:
                    calibration.config(text=str(e))
        w.after(120,loop)
    label(teach,'Add a phrase such as “work time” and choose a shortcut or saved routine. Say it after the wake phrase.')
    names=tk.Listbox(teach,bg=SLATE,fg=FG,height=7,relief='flat',exportselection=False)
    names.pack(fill='both',expand=True)
    def refresh():
        names.delete(0,'end')
        for n,t in c['aliases'].items():
            names.insert('end',n+'   →   '+t)
    def create():
        text=sd.askstring('Phrase','What will you say? Skip “Hey Jarvis”.',initialvalue=voice.test_text[:60],parent=w)
        if not text:
            return
        opts=sorted(tuning.targets(a.actions))
        _,ids=picker(w,'Choose an existing action',opts,verbs=('Assign',))
        if ids:
            target=opts[ids[0]]
            n=tuning.alias(text,target,a.actions)
            if n in c['aliases'] and not mb.askyesno('Replace?',n,parent=w):
                return
            c['aliases'][n]=target
            voice.save()
    def remove():
        if names.curselection():
            del c['aliases'][list(c['aliases'])[names.curselection()[0]]]
            voice.save()
            refresh()
    r=row(teach)
    button(r,'Add phrase',lambda:nested(create),True)
    button(r,'Remove selected',remove)
    label(teach,'Use Test mic first to prefill a phrase from the latest local transcript. Existing launch confirmations stay in place.')
    def check(frame,key,title):
        var=tk.BooleanVar(w,value=c[key])
        def change():
            c[key]=var.get()
            voice.save()
        b=tk.Checkbutton(frame,text=title,variable=var,command=change,bg=BG,fg=FG,selectcolor=SLATE,
                         activebackground=BG,activeforeground=MINT)
        b.var=var
        b.pack(anchor='w',pady=5)
    label(account,'These options apply to voice requests. Voice recognition runs locally. Audio is never written to the error log.')
    check(account,'review','Require on-screen review for screenshot sharing')
    check(account,'askcloud','Ask before sending each voice question to Gemini')
    check(account,'notify','Read reminders and focus alerts aloud')
    label(account,'Windows account encryption protects the new workspace. Older files and exported text remain separate. Anyone nearby can speak a command.')
    r=row(account)
    button(r,'Forget key',lambda:nested(a.forget))
    button(r,'AI profile',lambda:nested(a.personalize))
    button(r,'Reset context',a.reset)
    label(general,'Customize startup, appearance, voice and local preferences.')
    for pairs in [[('Voice options',voice.settings),('Personal preferences',a.preferences)],
                  [('Toggle theme',a.theme),('Windows sign-in',lambda:a.auto(not windows.startup_path().exists()))],
                  [('Manage shortcuts',lambda:(close(),a.manage())),('Toolbox',a.tools_menu)]]:
        r=row(general)
        for t,fn in pairs:
            button(r,t,lambda f=fn:nested(f))
    button(row(general),'Legacy desktop  ·  4.1',lambda:(close(),a.cinema.navigate(None)))
    label(general,'Error log · %LOCALAPPDATA%\\JarvisDesktop\\errors.log\nRecords timestamps, component and exception type only.')
    def close():
        if test_only[0]:
            voice.disable()
        voice.test_text=''
        voice.monitor=False
        audio.diagnostics=False
        audio.stop()
        if w.winfo_exists():
            w.destroy()
    w.dismiss=close
    pill(w,'Done',close,True,side='right')
    refresh()
    loop()
