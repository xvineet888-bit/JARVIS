"""Cinematic desktop shell. The same layout drives the live view and preview."""
import os,math,time,datetime as dt
from pathlib import Path
from functools import lru_cache
import tkinter as tk
from PIL import Image,ImageDraw,ImageFont,ImageOps,ImageTk

ART=Path(__file__).parent/'art'
BG='#100f15'; FG='#fff6ea'; GOLD='#ffc492'; SUB='#c0b8bf'; PANEL='#201e27'
@lru_cache(80)
def font(kind,size):
    win={'book':'georgia','italic':'georgiai','bold':'georgiab','sans':'segoeui','medium':'seguisb'}
    test={'book':'Serif-Regular','italic':'Serif-Italic','bold':'Serif-Bold','sans':'Sans-Regular','medium':'Sans-Bold'}
    for path in [Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'/(win[kind]+'.ttf'),
                 Path('/usr/share/fonts/truetype/liberation')/('Liberation'+test[kind]+'.ttf')]:
        if path.exists():
            return ImageFont.truetype(str(path),size)
    return ImageFont.load_default(size=size)

@lru_cache(5)
def art(index):
    with Image.open(ART/('moon.png' if index<0 else 'scenes.png')) as src:
        if index<0:
            return src.convert('RGB')
        x,y=src.width//2,src.height//2
        l,t=index%2*x,index//2*y
        return src.crop((l+3,t+3,l+x-3,t+y-3)).convert('RGB')

@lru_cache(5)
def tile(index,w,h,r):
    img=ImageOps.fit(art(index),(w,h),method=Image.Resampling.LANCZOS,centering=(.78,.45) if index<0 else (.55,.48))
    mask=Image.new('L',(w,h))
    ImageDraw.Draw(mask).rounded_rectangle((0,0,w-1,h-1),r,fill=255)
    if index>=0:
        shade=Image.new('L',(1,h))
        shade.putdata([int(242*(y/h)**1.65) for y in range(h)])
        img.paste('#0d0b17',(0,0,w,h),shade.resize((w,h)))
    img.putalpha(mask)
    return img

class Layout:
    def __init__(self,w,h,page='home',name='there',when=None,status='Mic off',speaking=False,engine='On device',note='',chat='General',focus='Focus',hover='',metrics=(),light=False):
        now=when or dt.datetime.now()
        self.image=Image.new('RGB',(w,h),'#f7efe6' if light else BG)
        self.light=light
        self.fg='#2f2126' if light else FG
        self.sub='#66565d' if light else SUB
        self.panel='#fff9f3' if light else PANEL
        self.accent='#894325' if light else GOLD
        self.border='#dccfc4' if light else '#37323c'
        self.draw=ImageDraw.Draw(self.image)
        self.hits={}
        self.hover=hover
        self.u=u=min(w/1320,h/820)
        self.margin=m=round(w*.051)
        self.w=w;self.h=h
        self.head=head=round(88*u)
        self.header(page,engine)
        if page=='home':
            self.home(name,now,status,speaking,note,focus)
        elif page=='chat':
            self.chat(chat,status)
        elif page=='tools':
            self.tools(focus)
        elif page=='system':
            self.system(metrics)
    def text(self,x,y,s,size=16,color=None,kind='sans',anchor='lm',limit=None):
        n=max(12,round(self.u*size))
        f=font(kind,n)
        if limit:
            while len(s)>1 and f.getlength(s)>limit:
                s=s[:-2]+'…'
        self.draw.text((round(x),round(y)),s,font=f,fill=color or self.fg,anchor=anchor)
        return f.getlength(s)
    def rect(self,b,r,fill,edge=None):
        self.draw.rounded_rectangle(tuple(round(n) for n in b),round(r),fill,edge,max(1,round(self.u)))
    def hit(self,key,b):
        self.hits[key]=tuple(map(round,b))
    def icon(self,x,y,style,color,z=1):
        u=self.u*z
        d=self.draw
        def line(*points):
            d.line([(x+a*u,y+b*u) for a,b in points],color,max(1,round(2*u)),joint='curve')
        def circle(r):
            d.ellipse((x-r*u,y-r*u,x+r*u,y+r*u),outline=color,width=max(1,round(u*1.8)))
        if style=='mic':
            d.rounded_rectangle((x-4*u,y-11*u,x+4*u,y+2*u),4*u,outline=color,width=max(1,round(2*u)))
            d.arc((x-8*u,y-9*u,x+8*u,y+6*u),0,180,color,max(1,round(2*u)))
            line((0,6),(0,10));line((-4,10),(4,10))
        elif style=='wave':
            for j,height in enumerate((5,11,17,8,14,8,4)):
                xx=x+(j-3)*5*u
                self.rect((xx-1.55*u,y-height*u,xx+1.55*u,y+height*u),2*u,color)
        elif style=='settings':
            for j,k in enumerate((-4,5,-2)):
                yy=y+(j-1)*7*u
                d.line((x-10*u,yy,x+10*u,yy),color,max(1,round(1.5*u)))
                d.ellipse((x+(k-2.6)*u,yy-2.6*u,x+(k+2.6)*u,yy+2.6*u),color)
        elif style=='arrow':
            line((-6,6),(6,-6));line((-5,-6),(6,-6),(6,5))
        elif style=='code':
            line((-5,-6),(-11,0),(-5,6));line((5,-6),(11,0),(5,6));line((2,-9),(-2,9))
        elif style=='timer':
            circle(9);line((0,-5),(0,0),(4,2));line((-3,-12),(3,-12))
        elif style=='bell':
            line((-9,5),(-7,2),(-6,-5),(-3,-8),(0,-9),(3,-8),(6,-5),(7,2),(9,5),(-9,5));line((-2,9),(2,9))
        elif style=='screen':
            self.rect((x-11*u,y-8*u,x+11*u,y+5*u),2*u,None,color)
            line((0,5),(0,10));line((-5,10),(5,10))
        elif style=='tray':
            line((-9,3),(-9,8),(9,8),(9,3));line((0,-10),(0,3));line((-5,-2),(0,3),(5,-2))
        elif style=='stop':
            self.rect((x-7*u,y-7*u,x+7*u,y+7*u),2*u,color)
    def pill(self,key,x,y,width,title,bright=False,icon='',height=44):
        u=self.u
        b=(x,y-height*u/2,x+width*u,y+height*u/2)
        self.hit(key,b)
        fill=('#ffe2c5' if key==self.hover else GOLD) if bright else ('#494050' if key==self.hover else '#25222d')
        self.rect(b,height*u/2,fill,None if bright else '#544855')
        color='#2d1d21' if bright else FG
        if icon:
            self.icon(x+25*u,y,icon,color)
        self.text(x+(width/2+(13 if icon else 0))*u,y,title,16,color,'medium','mm')
    def header(self,page,engine):
        u=self.u;m=self.margin;w=self.w;cy=self.head*.50
        self.icon(m+18*u,cy,'wave',self.accent)
        self.text(m+48*u,cy-1*u,'Jarvis',34,self.fg,'bold')
        self.hit('homeLogo',(m,0,m+155*u,self.head))
        for i,(key,title) in enumerate([('home','Home'),('chat','Chat'),('tools','Workspace'),('system','System')]):
            cx=w*.49+(-170,-69,51,185)[i]*u
            active=key==page
            self.hit(key,(cx-50*u,cy-21*u,cx+50*u,cy+21*u))
            self.text(cx,cy,title,17,self.accent if active or key==self.hover else self.sub,'medium','mm')
            if active:
                self.rect((cx-13*u,cy+20*u,cx+13*u,cy+22*u),u,self.accent)
        self.pill('provider',w-m-242*u,cy,143,engine,height=38)
        for j,key in enumerate(['tray','settings']):
            cx=w-m-(65-48*j)*u
            self.hit(key,(cx-20*u,cy-20*u,cx+20*u,cy+20*u))
            self.icon(cx,cy,key,self.accent if key==self.hover else self.fg)
    def picture(self,index,b,r,key=''):
        x,y,x2,y2=map(round,b)
        pic=tile(index,x2-x,y2-y,round(r))
        self.image.paste(pic,(x,y),pic)
        self.rect((x,y,x2-1,y2-1),r,None,GOLD if key and key==self.hover else '#4a3942')
    def home(self,name,now,status,speaking,note,focus):
        m=self.margin;w=self.w;h=self.h;u=self.u
        width=w-2*m
        top=self.head
        height=min(h*.524,width*.407)
        bottom=top+height
        self.picture(-1,(m,top,w-m,bottom),26*u)
        x=m+width*.053
        period='morning' if now.hour<12 else 'afternoon' if now.hour<17 else 'evening'
        self.text(x,top+height*.163,now.strftime('%A   /   %d %B').upper(),14,GOLD,'medium')
        self.text(x,top+height*.33,'Good '+period+',',68,FG,'book',limit=width*.52)
        self.text(x,top+height*.50,(name or 'there')+'.',74,GOLD,'italic',limit=width*.48)
        off=status=='Mic off'
        self.text(x,top+height*.674,'What can I help you with?' if off else status,20,'#e2d5d5',limit=width*.51)
        cy=top+height*.827
        self.pill('mic',x,cy,180,'Start voice' if off else 'Mic off',True,'mic',53)
        self.pill('interrupt' if speaking else 'chatHero',x+194*u,cy,153,'Stop reply' if speaking else 'Open chat',False,'stop' if speaking else '',53)
        y=bottom+51*u
        self.text(m,y,'Quick actions',33,self.fg,'book')
        self.text(w-m-28*u,y,'View all',16,self.accent,'medium','rm')
        self.icon(w-m-10*u,y,'arrow',self.accent,.84)
        self.hit('all',(w-m-108*u,y-20*u,w-m,y+22*u))
        row=bottom+90*u
        gap=18*u
        cw=(width-gap*3)/4
        ch=min(cw*.68,h-row-72*u)
        for i,(key,title,icon) in enumerate([('coding','Coding','code'),('focus','Focus timer' if focus=='Focus' else focus,'timer'),('reminders','Reminders','bell'),('capture','Analyze screen','screen')]):
            left=m+i*(cw+gap)
            right=left+cw
            b=(left,row,right,row+ch)
            self.hit(key,b)
            self.picture(i,b,18*u,key)
            self.rect((left+16*u,row+14*u,left+54*u,row+52*u),19*u,'#191825')
            self.icon(left+35*u,row+33*u,icon,FG,.94)
            self.text(left+19*u,row+ch-31*u,title,25,FG,'book',limit=cw-56*u)
            self.icon(right-25*u,row+ch-31*u,'arrow',FG,.87)
        y=row+ch+34*u
        self.text(m,y,note or ('Microphone off' if off else status),15,self.sub,limit=width-245*u)
        self.text(w-m,y,'Voice settings',15,self.accent,'medium','rm')
        self.hit('voice',(w-m-150*u,y-19*u,w-m,y+19*u))
    def tools(self,focus):
        w=self.w;h=self.h;u=self.u;m=self.margin
        self.text(m,self.head+43*u,'Workspace',48,self.fg,'book')
        self.pill('voice',w-m-188*u,self.head+43*u,188,'Settings')
        groups=[('Work',[('coding','Coding routine'),('projects','Projects'),('apps','Find applications'),('shortcuts','Shortcuts'),('files','Find files'),('organize','Organize files')]),
                ('Personal',[('focus','Focus timer' if focus=='Focus' else focus),('tasks','Tasks'),('reminders','Reminders'),('notes','Notes'),('clip','Clipboard'),('personal','My preferences')]),
                ('Assistant',[('capture','Analyze screen'),('analyze','Analyze file'),('news','News'),('weather','Weather'),('media','Media controls'),('toolbox','All tools')])]
        cw=(w-2*m-40*u)/3
        top=self.head+105*u
        for i,(name,items) in enumerate(groups):
            x=m+i*(cw+20*u)
            self.picture(i,(x,top,x+cw,top+122*u),17*u)
            self.text(x+22*u,top+88*u,name,29,FG,'book')
            for j,(key,title) in enumerate(items):
                y=top+(145+j*65)*u
                b=(x,y,x+cw,y+55*u)
                self.rect(b,13*u,self.panel,self.accent if key==self.hover else self.border)
                self.text(x+20*u,y+27*u,title,17)
                self.icon(x+cw-25*u,y+27*u,'arrow',self.accent,.8)
                self.hit(key,b)
    def chat(self,chat,status):
        w=self.w;h=self.h;u=self.u;m=self.margin
        y=self.head+34*u
        self.text(m,y,chat,36,self.fg,'book',limit=w-2*m-625*u)
        for i,(key,title) in enumerate([('chats','History'),('new','New chat'),('analyze','Attach'),('mic','Voice' if status=='Mic off' else 'Mic off'),('options','More')]):
            self.pill(key,w-m-(5-i)*115*u,y,106,title,key=='new',height=39)
        self.chatbox=(m,self.head+80*u,w-m,h-117*u)
        self.rect(self.chatbox,20*u,self.panel,self.border)
        self.rect((m,h-95*u,w-m,h-28*u),34*u,self.panel,self.border)
        self.pill('send',w-m-108*u,h-62*u,96,'Send',True,height=46)
        self.input=(m+30*u,h-80*u,w-m-125*u,h-43*u)
    def system(self,metrics):
        w=self.w;m=self.margin;u=self.u
        self.text(m,self.head+44*u,'System',48,self.fg,'book')
        self.pill('all',w-m-196*u,self.head+43*u,196,'Workspace')
        top=self.head+116*u
        for i,(title,num,detail) in enumerate(metrics[0] if metrics else []):
            x=m+(i%2)*((w-2*m)/2+10*u);y=top+(i//2)*167*u
            right=x+(w-2*m)/2-10*u
            self.rect((x,y,right,y+146*u),18*u,self.panel,self.border)
            self.text(x+25*u,y+37*u,title,16,self.sub,'medium')
            self.text(right-25*u,y+37*u,'—' if num is None else f'{num:.0f}%',29,self.accent,'book','rm')
            points=metrics[2].get(title,()) if len(metrics)>2 else ()
            if len(points)>1:
                coords=[(x+25*u+(right-x-50*u)*j/(len(points)-1),y+(88-37*val/100)*u) for j,val in enumerate(points)]
                self.draw.line(coords,fill=self.accent,width=max(2,round(2*u)))
                self.text(x+25*u,y+113*u,detail,17,self.sub)
                continue
            self.rect((x+25*u,y+68*u,right-25*u,y+74*u),3*u,self.border)
            if num:
                points=metrics[2].get(title,()) if len(metrics)>2 else ()
            if len(points)>1:
                coords=[(x+25*u+(right-x-50*u)*j/(len(points)-1),y+(88-37*val/100)*u) for j,val in enumerate(points)]
                self.draw.line(coords,fill=self.accent,width=max(2,round(2*u)))
                self.text(x+25*u,y+113*u,detail,17,self.sub)
                continue
            self.rect((x+25*u,y+68*u,x+25*u+(right-x-50*u)*num/100,y+74*u),3*u,self.accent)
            self.text(x+25*u,y+105*u,detail,17,self.sub)
        self.text(m,top+365*u,'Memory usage' if metrics else 'Reading system status…',28,self.fg,'book')
        if metrics and metrics[0]:
            for j,(name,amount) in enumerate(metrics[1][:4]):
                self.text(m,top+(415+38*j)*u,name,17,self.sub)
                self.text(w-m,top+(415+38*j)*u,f'{amount/2**20:.0f} MiB',17,self.fg,'medium','rm')

class Cinema:
    def __init__(self,a,head):
        import studio
        self.a=a
        self.page=None
        self.view=None
        self.hover=''
        self.message=''
        self.expires=0
        self.metrics=()
        self.trends={"CPU":[],"RAM":[]}
        self.previous=None
        self.job=None
        self.wrapper=tk.Frame(a.body,bg=BG)
        self.canvas=tk.Canvas(self.wrapper,bg=BG,highlightthickness=0,takefocus=True)
        self.canvas.pack(fill='both',expand=True)
        self.picture=self.canvas.create_image(0,0,anchor='nw')
        self.input=tk.Entry(self.wrapper,relief='flat',font=('Segoe UI',12),bg=PANEL,fg=FG,insertbackground=GOLD)
        self.input.bind('<Return>',lambda e:self.send())
        self.canvas.bind('<Configure>',self.resize)
        self.canvas.bind('<Motion>',self.motion)
        self.canvas.bind('<Button-1>',self.click)
        self.canvas.bind('<Leave>',lambda e:self.motion(None))
        self.canvas.bind('<Tab>',self.tab)
        self.canvas.bind('<Return>',lambda e:self.activate(self.hover) if self.hover else None)
        self.canvas.bind('<space>',lambda e:self.activate(self.hover or 'mic'))
        a.root.bind('<Control-b>',lambda e:a.collapse() if self.page is None else self.navigate('home'))
        a.root.bind('<Control-h>',lambda e:self.navigate('home'))
        for num,key in enumerate(('home','chat','tools','system'),1):
            a.root.bind('<Control-'+str(num)+'>',lambda event,p=key:self.navigate(p))
        studio.btn(head,'Home',lambda:self.navigate('home'),True,side='right',padx=4)
        self.navigate('home')
        self.watch()

    def note(self,text):
        self.message=' '.join(text.replace('**','').replace('#','').replace('`','').split())
        self.expires=time.monotonic()+14

    def values(self):
        a=self.a
        status=a.hands.label.cget('text') or 'Mic off'
        if not a.hands.active:
            status='Mic off'
        if a.hands.active and not a.hands.ready:
            status='Preparing microphone…'
        engine='Gemini' if a.key else 'Ollama' if a.ai.get() else 'On device'
        return (self.page,a.data['name'],dt.datetime.now().strftime('%Y%m%d%H'),status,
                a.hands.audio.speaking,engine,self.message if time.monotonic()<self.expires else '',
                a.data['active'],a.clock.cget('text'),a.data['light'],self.hover,
                self.metrics if self.page=='system' else ())
    def watch(self):
        try:
            if self.page and self.wrapper.winfo_viewable() and self.values()!=self.previous and not self.job:
                self.paint()
        finally:
            self.a.root.after(300,self.watch)
    def resize(self,event=None):
        if self.job:
            self.a.root.after_cancel(self.job)
        self.job=self.a.root.after(65,self.paint)
    def paint(self):
        self.job=None
        w,h=self.canvas.winfo_width(),self.canvas.winfo_height()
        if not self.page or w<300 or h<300:
            return
        page,name,_,status,speaking,engine,note,chat,focus,light,hover,metrics=self.previous=self.values()
        self.view=v=Layout(w,h,page,name,None,status,speaking,engine,note,chat,focus,hover,metrics,light)
        self.photo=ImageTk.PhotoImage(v.image)
        v.image=v.draw=None
        self.canvas.itemconfig(self.picture,image=self.photo)
        if page=='chat':
            x,y,x2,y2=v.chatbox
            self.a.box.frame.place(in_=self.wrapper,x=x+14,y=y+14,width=x2-x-28,height=y2-y-28)
            self.a.box.frame.lift()
            x,y,x2,y2=v.input
            self.input.config(bg=v.panel,fg=v.fg,insertbackground=v.accent)
            self.input.place(x=x,y=y,width=x2-x,height=y2-y)
            self.input.lift()
    def navigate(self,page):
        if self.a.root.grab_current():
            return
        a=self.a
        self.hover=''
        if self.job:
            a.root.after_cancel(self.job)
            self.job=None
        self.input.place_forget()
        a.box.frame.place_forget()
        a.box.frame.pack_forget()
        self.page=page
        self.previous=None
        self.view=None
        if page is None:
            self.wrapper.place_forget()
            if not a.side.winfo_manager():
                a.side.pack(side='left',fill='y',before=a.body)
            a.box.vbar.pack(side='right',fill='y')
            a.box.frame.pack(fill='both',expand=True,padx=24,pady=6)
            a.box.config(bg='#ffffff' if a.data['light'] else '#122338')
            a.entry.focus_set()
            return
        a.side.pack_forget()
        self.wrapper.place(x=0,y=0,relwidth=1,relheight=1)
        self.wrapper.lift()
        if page=='chat':
            a.box.config(bg='#fff9f3' if a.data['light'] else PANEL,fg='#2f2126' if a.data['light'] else FG)
            light=a.data['light']
            a.box.vbar.pack_forget()
            a.box.config(highlightthickness=0,selectbackground='#765149',selectforeground=FG)
            for tag in ('JARVIS','YOU','inline','title'):
                a.box.tag_config(tag,foreground='#894325' if light else GOLD)
            a.box.tag_config('reply',background='#fff9f3' if light else PANEL)
            a.box.tag_config('mine',background='#f4dfca' if light else '#392c34')
            a.box.tag_config('code',background='#f6e9dc' if light else BG,foreground='#432c31' if light else FG)
            a.box.tag_config('title',font=('Georgia',16))
            self.input.focus_set()
            a.box.see('end')
        else:
            self.canvas.focus_set()
        self.resize()
    def key_at(self,e):
        if e and self.view:
            for key,(x,y,r,b) in self.view.hits.items():
                if x<=e.x<=r and y<=e.y<=b:
                    return key
        return ''
    def motion(self,e):
        key=self.key_at(e)
        if key!=self.hover:
            self.hover=key
            self.canvas.config(cursor='hand2' if key else '')
            self.resize()
    def tab(self,event):
        if self.view:
            names=list(self.view.hits)
            index=names.index(self.hover)+1 if self.hover in names else 0
            self.hover=names[index%len(names)]
            self.resize()
        return 'break'
    def click(self,e):
        key=self.key_at(e)
        if key:
            self.activate(key)
    def send(self):
        if not self.a.busy and self.input.get().strip():
            text=self.input.get().strip()
            self.input.delete(0,'end')
            self.a.submit(text)
    def activate(self,key):
        import workbench,preferences
        a=self.a
        key={'homeLogo':'home','chatHero':'chat','all':'tools','voice':'settings'}.get(key,key)
        if key in ('home','chat','tools','system'):
            return self.navigate(key)
        if key=='mic':
            if a.hands.active:
                a.hands.disable()
                self.note('Microphone off')
            else:
                a.hands.enable()
            return
        if key=='interrupt':
            return a.hands.stop()
        if key=='tray':
            return a.shell.hide()
        if a.busy:
            return self.note('One moment, Jarvis is working.')
        def pick(title,values):
            _,ids=workbench.picker(a.root,title,values,verbs=('Select',))
            return ids[0] if ids else None
        if key=='provider':
            selected=pick('Assistant mode',['On device · shortcuts only','Gemini · cloud AI','Ollama · local AI'])
            if selected is not None:
                if selected==0:
                    a.ai.set(False)
                    a.cloud_on.set(False)
                    a.select(a.cloud_on)
                elif selected==1 and not a.key:
                    a.cloud_on.set(True)
                    a.select(a.cloud_on)
                elif selected==2:
                    a.ai.set(True)
                    a.select(a.ai)
            return
        if key=='chats':
            values=list(a.data['chats'])
            i=pick('Conversations',values)
            if i is not None:
                a.change('Switch',values[i])
                self.navigate('chat')
            return
        if key=='options':
            i=pick('Conversation options',['Rename','Export as text','Reset context','Clear messages','Delete chat'])
            if i is not None:
                [lambda:a.change('Rename'),a.export,a.reset,a.clear,lambda:a.change('Delete')][i]()
            return
        if key=='send':
            return self.send()
        fn={'settings':lambda:preferences.dashboard(a.hands),'new':lambda:a.change('New'),
            'projects':a.projects,'apps':a.find_apps,'shortcuts':a.manage,'toolbox':a.tools_menu,
            'organize':a.organize,'files':a.search_files,'focus':a.focus,'tasks':a.tasklist,
            'notes':a.notes,'clip':a.clipboard,'reminders':a.reminders,'personal':a.preferences,
            'media':a.controls,'capture':a.capture,'analyze':a.analyze,'news':a.headlines,
            'weather':a.city,'coding':lambda:a.submit('start coding')}.get(key)
        if fn:
            a.guard(fn)
