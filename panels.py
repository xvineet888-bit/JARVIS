"""In-window Cinema sheets. Keep nested requests modal for voice and keyboard."""
import tkinter as tk
from tkinter import simpledialog as native_input, messagebox as native_message
from PIL import ImageTk, Image,ImageDraw
from cinema import BG,FG,GOLD,PANEL,SUB,font,tile

def scene(title):
    t=title.lower()
    for i,words in enumerate([('cod','app','project','file','shortcut','open'),('focus','timer','break','voice'),('remind','task','note','weather')]):
        if any(word in t for word in words):
            return i
    return 3

def banner(title,width,index=None):
    im=Image.new('RGB',(width,106),BG)
    pic=tile(scene(title) if index is None else index,width,106,19)
    im.paste(pic,(0,0),pic)
    d=ImageDraw.Draw(im)
    d.text((23,25),'J A R V I S    /    D E S K T O P',font=font('medium',12),fill=GOLD,anchor='lm')
    f=font('book',29)
    while len(title)>1 and f.getlength(title)>width-45:
        title=title[:-2]+'…'
    d.text((22,67),title,font=f,fill=FG,anchor='lm',stroke_width=1,stroke_fill='#211521')
    return im

def button(parent,label,fn,primary=False,**pack):
    f=font('medium',15)
    width=int(f.getlength(label))+38
    b=tk.Canvas(parent,width=width,height=40,highlightthickness=0,bg=parent.cget('bg'),cursor='hand2',takefocus=True)
    def paint(active=False):
        im=Image.new('RGB',(width,40),b.cget('bg'))
        d=ImageDraw.Draw(im)
        fill=('#ffe0be' if active else GOLD) if primary else ('#453946' if active else '#292531')
        d.rounded_rectangle((0,0,width-1,39),19,fill,GOLD if active else fill)
        d.text((width//2,19),label,font=f,anchor='mm',fill=BG if primary else FG)
        b.photo=ImageTk.PhotoImage(im)
        b.delete('all')
        b.create_image(0,0,image=b.photo,anchor='nw')
    def rename(name):
        nonlocal label
        if name!=label:
            label=name
            paint()
    b.rename=rename
    paint()
    for key in ('<Enter>','<FocusIn>'):
        b.bind(key,lambda e:paint(True))
    for key in ('<Leave>','<FocusOut>'):
        b.bind(key,lambda e:paint())
    for key in ('<Button-1>','<Return>','<space>'):
        b.bind(key,lambda e:fn())
    b.pack(**pack)
    return b

class Sheet(tk.Frame):
    def __init__(self,parent,title,index=None):
        root=parent.winfo_toplevel()
        self.old=root.grab_current()
        self.last=root.focus_get()
        self.layer=tk.Frame(root,bg=BG)
        self.layer.place(x=0,y=0,relwidth=1,relheight=1)
        self.layer.lift()
        # A root shutdown may already be destroying the layer.
        self.layer.closing=False
        original=self.layer.destroy
        def close_layer():
            self.layer.closing=True
            original()
        self.layer.destroy=close_layer
        self.dismiss=self.destroy
        self.content_width=width=min(820,max(660,root.winfo_width()-100))
        top=tk.Frame(self.layer,bg=BG)
        top.pack(fill='x',padx=28,pady=(10,4))
        button(top,'‹  Back',lambda:self.dismiss(),side='left')
        self.scroll=c=tk.Canvas(self.layer,bg=BG,highlightthickness=0)
        c.pack(fill='both',expand=True)
        super().__init__(c,bg=BG)
        art=tk.Label(self,bg=BG,bd=0)
        art.photo=ImageTk.PhotoImage(banner(title,width,index))
        art.config(image=art.photo)
        art.pack(fill='x',pady=(0,14))
        window=c.create_window(0,0,anchor='n',window=self,width=width)
        def adjust(e):
            c.coords(window,c.winfo_width()//2,0)
            c.config(scrollregion=c.bbox('all'))
        self.bind('<Configure>',adjust)
        def track(first,last):
            if float(last)-float(first)<.999:
                if not rail.winfo_manager(): rail.place(relx=1,rely=0,anchor='ne',relheight=1)
                rail.set(first,last)
            else: rail.place_forget()
        rail=tk.Scrollbar(self.layer,command=c.yview)
        c.config(yscrollcommand=track)
        c.bind('<Configure>',adjust)
        def wheel(e):
            if root.grab_current()==self.layer and self.winfo_height()>c.winfo_height() and not isinstance(e.widget,(tk.Text,tk.Listbox)):
                c.yview_scroll(-1 if e.delta>0 else 1,'units')
                return 'break'
        self.wheel=root.bind('<MouseWheel>',wheel,add='+')
        self.layer.dismiss=lambda:self.dismiss()
        self.layer.grab_set()
        self.layer.focus_set()
    def destroy(self):
        if not self.winfo_exists(): return
        root=self.winfo_toplevel()
        root.unbind('<MouseWheel>',self.wheel)
        super().destroy()
        if self.layer.closing: return
        if self.layer.winfo_exists(): self.layer.destroy()
        if self.old and self.old.winfo_exists(): self.old.grab_set()
        if self.last and self.last.winfo_exists(): self.last.focus_set()

def label(parent,text,color=SUB):
    w=tk.Label(parent,text=text,bg=BG,fg=color,anchor='w',justify='left',wraplength=630,font=('Segoe UI',-17))
    w.pack(fill='x',pady=5)
    return w

def field(parent,initial='',show=''):
    e=tk.Entry(parent,bg=PANEL,fg=FG,insertbackground=GOLD,relief='flat',font=('Segoe UI',-18),
               highlightthickness=1,highlightcolor=GOLD,highlightbackground='#443948',show=show)
    e.insert(0,str(initial))
    e.pack(fill='x',ipady=10,pady=8)
    e.focus_set()
    return e

def prompt(kind,title,message,parent=None,initialvalue='',show='',minvalue=None,maxvalue=None,**kw):
    root=parent if parent is not None else tk._default_root
    win=Sheet(root,title)
    result=[]
    label(win,str(message),FG)
    def finish(value):
        result.append(value)
        win.destroy()
    foot=tk.Frame(win,bg=BG)
    if kind.startswith('ask') and kind in ('askinteger','askstring'):
        e=field(win,initialvalue,show)
        e.selection_range(0,'end')
        if title=='Focus session':
            bar=tk.Frame(win,bg=BG)
            bar.pack(anchor='w',pady=5)
            def set_time(n):
                e.delete(0,'end')
                e.insert(0,str(n))
            for n in (15,25,45,60):
                button(bar,str(n)+' min',lambda v=n:set_time(v),side='left',padx=3)
        error=label(win,'',GOLD)
        def accept():
            val=e.get()
            if kind=='askinteger':
                try:
                    val=int(val)
                    if (minvalue is not None and val<minvalue) or (maxvalue is not None and val>maxvalue):
                        raise ValueError
                except ValueError:
                    error.config(text=f'Enter a whole number from {minvalue} to {maxvalue}.')
                    return
            finish(val)
        e.bind('<Return>',lambda e:accept())
        button(foot,'Start timer' if title=='Focus session' else 'OK',accept,True,side='right')
    elif kind.startswith('ask'):
        button(foot,'Yes' if kind=='askyesno' else 'Continue',lambda:finish(True),True,side='right')
    else:
        button(foot,'Done',lambda:finish('ok'),True,side='right')
    if kind.startswith('ask'):
        button(foot,'Cancel',win.destroy,side='right',padx=8)
    foot.pack(fill='x',pady=12)
    root.wait_window(win)
    return result[0] if result else (False if kind in ('askyesno','askokcancel') else None)

class Dialogs:
    def __init__(self,native):
        self.native=native
    def __getattr__(self,key):
        fn=getattr(self.native,key)
        def run(*args,**kwargs):
            if not getattr(tk._default_root,'cinema_enabled',False):
                return fn(*args,**kwargs)
            return prompt(key,*args,**kwargs)
        return run

mb=Dialogs(native_message)
sd=Dialogs(native_input)

def picker(root,title,rows,multi=False,verbs=('Open',),disabled=(),index=None):
    win=Sheet(root,title,index)
    rows=list(rows)
    if len(title)>38: label(win,title)
    ids=[]
    result=[]
    query=field(win) if len(rows)>7 or 'search' in title.lower() else None
    hint=label(win,'')
    box=tk.Listbox(win,height=min(7,max(2,len(rows))),bg=PANEL,fg=FG,font=('Segoe UI',-18),
                   relief='flat',highlightthickness=0,selectbackground='#634437',selectforeground=FG,
                   selectmode='multiple' if multi else 'browse',exportselection=False,activestyle='none')
    cards=[]
    compact=not query and len(rows)<=7 and all(font('medium',17).getlength(row)<win.content_width-80 for row in rows)
    if not compact:
        box.pack(fill='both',expand=True,pady=5)
    if not compact:
        scroll=tk.Scrollbar(win,orient='horizontal',command=box.xview)
        box.config(xscrollcommand=scroll.set)
        scroll.pack(fill='x')
    def selected():
        return [ids[i] for i in box.curselection() if ids[i] not in disabled]
    def update(*_):
        for i in box.curselection():
            if ids[i] in disabled: box.selection_clear(i)
        for i,b in enumerate(cards):
            b.show(i in box.curselection())
        hint.config(text=(('Type above to filter   ·   ' if query else '')+
                    (f'{len(selected())} selected   ·   Choose any combination' if multi else 'Choose one option')) if ids else 'No matches')
    def refresh(*_):
        ids.clear()
        box.delete(0,'end')
        for i,row in enumerate(rows):
            if not query or query.get().casefold() in row.casefold():
                ids.append(i)
                box.insert('end','   '+row)
                if i in disabled: box.itemconfig('end',fg='#9c93a0')
        update()
    def finish(verb):
        if selected():
            result.extend([verb,selected()])
            win.destroy()
        else:
            hint.config(text='Select an available item first.',fg=GOLD)
    def choose(i):
        if ids[i] in disabled:
            return
        if multi and box.selection_includes(i):
            box.selection_clear(i)
        else:
            if not multi: box.selection_clear(0,'end')
            box.selection_set(i)
        update()
    def card(i):
        n=ids[i]
        width=win.content_width
        b=tk.Canvas(win,width=width,height=53,bg=BG,highlightthickness=0,takefocus=n not in disabled,cursor='arrow' if n in disabled else 'hand2')
        b.pack(fill='x',pady=3)
        b.active=False
        def show(on):
            b.on=on
            im=option_image(width,rows[n],on,n in disabled,b.active)
            b.photo=ImageTk.PhotoImage(im)
            b.delete('all')
            b.create_image(0,0,image=b.photo,anchor='nw')
        b.show=show
        def hover(active):
            b.active=active
            show(b.on)
        for key in ('<Enter>','<FocusIn>'):
            b.bind(key,lambda e:hover(True))
        for key in ('<Leave>','<FocusOut>'):
            b.bind(key,lambda e:hover(False))
        for key in ('<Button-1>','<Return>','<space>'):
            b.bind(key,lambda e:choose(i))
        cards.append(b)
        show(False)
    refresh()
    if compact and not query:
        for i in range(len(ids)): card(i)
    if query: query.bind('<KeyRelease>',refresh)
    elif cards: cards[0].focus_set()
    else: box.focus_set()
    box.bind('<<ListboxSelect>>',update)
    box.bind('<Return>',lambda e:finish(verbs[0]))
    bar=tk.Frame(win,bg=BG)
    bar.pack(fill='x',pady=13)
    if multi:
        button(bar,'Select visible',lambda:(box.selection_set(0,'end'),update()),side='left')
        button(bar,'Clear',lambda:(box.selection_clear(0,'end'),update()),side='left',padx=6)
    for verb in reversed(verbs):
        button(bar,verb,lambda v=verb:finish(v),verb==verbs[0],side='right',padx=3)
    root.wait_window(win)
    return result or (None,[])

def option_image(width,text,on=False,disabled=False,hover=False):
    im=Image.new('RGB',(width,53),BG)
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((0,0,width-1,52),15,'#37272c' if on else PANEL,GOLD if on or hover else '#38313e')
    d.ellipse((18,16,38,36),GOLD if on else BG,outline=GOLD if on else '#756873')
    if on: d.line([(23,26),(27,30),(34,22)],BG,2)
    f=font('medium',17)
    if f.getlength(text)>width-80: f=font('sans',13)
    d.text((54,26),text,font=f,fill=SUB if disabled else FG,anchor='lm')
    return im
