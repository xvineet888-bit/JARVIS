"""Voice-first controller. Only explicit local actions are executable."""
import base64,io,os,re,time,threading
from datetime import datetime
import tkinter as tk
from panels import mb, sd
import preferences,tuning,privacy
import actions,extras,local,phrases,services,speechio,windows
from workbench import picker

def compact(s):
    return re.sub(r'[^a-z0-9\u0900-\u097f]','',s.casefold())

def exact(query,options):
    matches=[name for name in options if compact(name)==compact(query)]
    return matches[0] if len(matches)==1 else None

def brief_status():
    cards,apps=actions.dashboard.snapshot()
    if not cards:
        return apps
    text=' '.join(f'{k} {v:.0f} percent.' for k,v,_ in cards if v is not None)
    if apps:
        text+=' Largest memory users: '+', '.join(f'{name.removesuffix(".exe")}, {size/2**20:.0f} megabytes' for name,size in apps[:2])
    return text

class Voice:
    def __init__(self,app,home,parent):
        self.a=app
        self.audio=speechio.Audio(home)
        self.gate=phrases.Gate()
        self.cfg=app.data.setdefault('voice4',{})
        for k,v in dict(lang='English',rate=0,follow=9,city='',device=None,preferred='',auto=False,
                        cloud=False,notify=True,tray=False,aliases={},threshold=-96,review=True,askcloud=True).items():
            self.cfg.setdefault(k,v)
        self.monitor=False
        self.test_text=""
        self.active=False
        self.ready=False
        self.follow=False
        self.one=False
        self.waiting=False
        self.silence=False
        self.last=''
        self.mic=''
        self.row=tk.Frame(parent,bg='#122338')
        self.row.pack(fill='x',padx=15,pady=3)
        self.label=tk.Label(self.row,bg='#122338',fg='#55efda',anchor='w',font=('Segoe UI',10,'bold'))
        self.label.pack(side='left',padx=10)
        for name,fn in [('Settings',lambda:preferences.dashboard(self)),('Stop speaking',self.stop),('Mic off',self.disable)]:
            tk.Button(self.row,text=name,command=fn,relief='flat',bg='#1b3049',fg='#edf5ff',
                      padx=7,pady=4,font=('Segoe UI',9),cursor='hand2').pack(side='right',padx=3)
        app.root.bind('<Escape>',lambda event:self.stop())
        app.root.after(100,self.poll)
        app.root.after(750,self.autostart)

    def autostart(self):
        if self.monitor or self.active:
            return
        if self.cfg['cloud']:
            try:
                key=extras.credential('read')
                if key:
                    self.a.key=key
                    self.a.ai.set(False)
                    self.a.cloud_on.set(True)
                    self.a.reset()
            except Exception:
                pass
        if self.cfg['auto']:
            self.enable()

    def save(self):
        self.a.store.save()

    def settings(self):
        c=self.cfg
        rows=['Start hands-free now','Language · '+c['lang'],'Microphone · '+(self.mic or 'Windows default'),
              'Speaking voice · '+(c['preferred'] or 'Windows automatic'),
              'Test speaker','Speech speed · '+str(c['rate']),'Follow-up window · '+str(c['follow'])+' seconds',
              'Weather city · '+(c['city'] or 'Ask each time'),
              'Spoken alerts · '+('on' if c['notify'] else 'off'),
              'Listen on app launch · '+('on' if c['auto'] else 'off'),
              'Restore saved Gemini key on launch · '+('on' if c['cloud'] else 'off'),
              'Hide to tray when mic ready · '+('on' if c['tray'] else 'off'),
              'Launch Jarvis at Windows sign-in','Voice help']
        _,idx=picker(self.a.root,'Voice settings',rows,verbs=('Choose',))
        if not idx:
            return
        i=idx[0]
        restart=False
        if i==0:
            self.enable()
        elif i==1:
            _,selected=picker(self.a.root,'Choose one offline recognition model',list(speechio.MODELS))
            if selected:
                c['lang']=list(speechio.MODELS)[selected[0]]
                restart=True
        elif i==2:
            try:
                import sounddevice as sound
                devices=[(None,'Windows default')]+[(j,f"{j} · {d['name']}") for j,d in enumerate(sound.query_devices()) if d['max_input_channels']]
                _,selected=picker(self.a.root,'Choose microphone',[name for _,name in devices])
                if selected:
                    c['device']=devices[selected[0]][0]
                    c['threshold']=-96
                    self.audio.threshold=-96
                    restart=True
            except Exception as err:
                mb.showerror('Microphone',str(err))
        elif i==3:
            try:
                import win32com.client
                voices=win32com.client.Dispatch('SAPI.SpVoice').GetVoices()
                names=['Automatic']+[voices.Item(j).GetDescription() for j in range(voices.Count)]
                _,selected=picker(self.a.root,'Windows voices',names)
                if selected:
                    c['preferred']=names[selected[0]] if selected[0] else ''
            except Exception as err:
                mb.showerror('Voices',str(err))
        elif i==4:
            self.say('Hello. Jarvis is ready. You can adjust my speaking speed in voice settings.',False)
        elif i in (5,6):
            key='rate' if i==5 else 'follow'
            n=sd.askinteger('Voice','Speaking speed, from -5 to 5' if i==5 else 'Seconds to listen after a reply. Zero requires a wake phrase.',
                            initialvalue=c[key],minvalue=-5 if i==5 else 0,maxvalue=5 if i==5 else 30)
            if n is not None:
                c[key]=n
        elif i==7:
            value=sd.askstring('Weather','City sent to Open-Meteo for weather requests',initialvalue=c['city'])
            if value is not None:
                c['city']=value.strip()[:65]
        elif i in (8,9,10,11):
            key=('notify','auto','cloud','tray')[i-8]
            notice={'notify':'Speak reminders and focus alerts aloud while hands-free mode is on?',
                    'auto':'Open the microphone on every Jarvis launch? Recognition stays local. Enabled AI can receive recognized requests.',
                    'cloud':'Automatically enable Gemini using your saved Windows key? Unmatched requests after activation, profile and up to ten earlier exchanges can go to Google. Charges may apply.',
                    'tray':'Hide the window after the microphone opens? Use Ctrl+Alt+J or the tray icon to restore.'}
            c[key]=False if c[key] else mb.askyesno('Voice preferences',notice[key],default='no')
        elif i==12:
            self.a.auto(not windows.startup_path().exists())
        else:
            mb.showinfo('Voice guide','Say Hey Jarvis or Hey Computer, followed by a command.\nTry time, open VS Code, coding, weather Delhi, give me the news, or remind me in five minutes to stretch.\nStop talking interrupts speech. Go to sleep waits for Wake up. Microphone off releases the microphone.\nUse headphones for reliable interruption.')
        self.save()
        if restart and self.active:
            self.enable()

    def enable(self,one=False):
        self.disable()
        self.active=True
        self.one=one
        self.a.wake.set(not one)
        self.silence=False
        self.a.speak.set(True)
        self.audio.threshold=self.cfg['threshold']
        self.audio.start(self.cfg['lang'],self.cfg['device'])
        self.a.hint.config(text='Preparing local voice model · first use downloads the selected language pack')
        self.a.show('JARVIS','Starting the microphone. Wait for the listening indicator. Say “Hey Jarvis” or “Hey Computer”.')

    def disable(self):
        self.silence=self.a.busy
        self.active=self.ready=self.one=self.follow=self.waiting=False
        self.test_text=self.last=""
        self.gate=phrases.Gate()
        self.mic=""
        self.audio.off()
        self.a.wake.set(False)
        self.a.hint.config(text='')
        self.a.state.config(text='Ready')

    def stop(self):
        self.silence=self.a.busy
        self.audio.stop()
        self.follow=False
        self.gate.pending=None
        self.gate.deadline=0
        self.waiting=False
        self.a.state.config(text='Ready')

    def say(self,text,follow=True):
        if not self.a.speak.get() and self.active:
            self.a.speak.set(True)
        self.follow=bool(follow and self.active and not self.gate.sleep and (not self.one or self.gate.pending))
        self.gate.deadline=0
        self.audio.speak(text,self.cfg['lang'],self.cfg['rate'],self.cfg['preferred'])

    def reply(self,text):
        self.a.show('JARVIS',text)
        self.say(text)

    def alert(self,text):
        if self.ready and self.cfg['notify'] and not self.gate.sleep and not self.gate.pending:
            self.gate.pending=None
            self.a.show('JARVIS',text)
            self.say(text,False)
            return True
        return False

    def confirm(self,text,fn,choices=None):
        self.gate.choices=choices
        self.gate.pending=fn
        self.reply(text+' Say yes or cancel.')

    def poll(self):
        try:
            self.pump()
        except Exception as e:
            self.gate.pending=None
            self.a.show('JARVIS','Voice action failed: '+str(e)[:180])
            self.say('I could not complete that. Please try again.',False)
        finally:
            self.a.root.after(85,self.poll)

    def pump(self):
        now=time.monotonic()
        while not self.audio.events.empty():
            kind,token,value=self.audio.events.get()
            if kind in ('finished','speaker_error'):
                if token!=self.audio.talk:
                    continue
                if kind=='speaker_error':
                    self.follow=False
                    self.gate.pending=None
                    self.a.show('JARVIS',value)
                if self.one and not self.gate.pending:
                    self.gate.deadline=0
                if self.follow:
                    self.gate.arm(now,15 if self.gate.pending else self.cfg['follow'])
                    self.follow=False
                continue
            if not self.active or token!=self.audio.serial:
                continue
            if kind=='preview':
                if self.monitor and value[0]==self.audio.talk:
                    self.test_text=value[1]+('' if value[2] else ' · below threshold')
                continue
            if kind=='error':
                self.disable()
                self.a.shell.show()
                self.a.show('JARVIS','Could not start voice. Check internet on first use, Windows microphone permission and Voice settings. '+value)
            elif kind=='ready':
                self.ready=True
                self.mic=value
                self.a.hint.config(text='Mic · '+value)
                if self.one:
                    self.gate.arm(now,12)
                elif self.cfg['tray'] and self.a.shell.ready and not self.monitor:
                    self.a.shell.hide()
            elif kind=='interrupt' and value==self.audio.talk:
                self.stop()
            elif kind=='heard':
                epoch,text=value
                if getattr(self,"monitor",False) or epoch!=self.audio.talk or self.audio.speaking or self.a.root.grab_current():
                    continue
                action,datum=self.gate.hear(text,now)
                if action=='ignore':
                    continue
                if action=='off':
                    self.disable()
                elif action=='stop':
                    self.stop()
                elif action=='sleep':
                    self.waiting=False
                    self.say('Sleeping. Say wake up to resume.',False)
                elif action=='awake':
                    self.say('Yes?')
                    self.follow=True
                    if not self.cfg['follow']:
                        self.gate.arm(now,10)
                        self.follow=False
                elif action in ('cancel','expired'):
                    self.say('Canceled.',False)
                elif action=='subset':
                    group=dict(self.gate.choices)
                    names=[actions.normalize(n) for n in datum.split(' and ')]
                    if all(n in group for n in names):
                        chosen=[(n,group[n]) for n in dict.fromkeys(names)]
                        self.confirm('Open '+', '.join(names)+'?',lambda items=chosen:self.job(lambda:actions.run(items)))
                    else:
                        self.say('That was not in this routine. Say only followed by an app name, or cancel.')
                elif action=='repeat':
                    self.say('Please say yes or cancel.')
                elif self.a.busy or self.waiting:
                    continue
                elif action=='confirmed':
                    datum()
                elif action=='command':
                    self.last=text
                    self.a.hint.config(text='Heard · '+text[:60])
                    self.handle(tuning.resolve(datum,self.a.actions,self.cfg.get('aliases',{})))
        if self.gate.pending and self.gate.deadline and now>=self.gate.deadline:
            self.gate.pending=None
            self.say('Confirmation timed out. Canceled.',False)
        if self.one and self.ready and not self.audio.speaking and not self.a.busy and not self.waiting and not self.gate.pending and now>=self.gate.deadline:
            self.disable()
        status='Mic off'
        if self.active:
            if not self.ready:
                status='Loading '+self.cfg['lang']+'…'
            elif self.audio.speaking:
                status='Speaking · say Stop talking'
            elif self.gate.sleep:
                status='Sleeping · mic on · say Wake up'
            elif self.gate.pending:
                status='Confirm · yes or cancel'
            elif self.a.busy or self.waiting:
                status='Working…'
            elif self.gate.deadline>now:
                status='Listening · '+str(int(self.gate.deadline-now)+1)+'s'
            else:
                status='Mic on · Hey Jarvis / Hey Computer'
        self.label.config(text=status)

    def job(self,fn):
        self.waiting=True
        self.silence=False
        self.a.busy=True
        self.a.show('YOU',self.last)
        self.a.work('answer',fn)
        self.a.cloud_turn=self.a.turn_local=False
        self.a.question=self.last

    def plan(self,plan):
        if any(not target for _,target in plan):
            return self.reply('A shortcut is missing. Check Shortcuts.')
        if isinstance(plan,actions.Routine):
            self.confirm('Open '+', '.join(n for n,_ in plan)+'? To narrow it down, say only followed by an app name.',lambda:self.job(lambda:actions.run(plan)),plan)
        elif plan[0][0] in self.a.actions.custom:
            self.confirm('Open your saved shortcut '+plan[0][0]+'?',lambda:self.job(lambda:actions.run(plan)))
        else:
            self.job(lambda:actions.run(plan))

    def screen(self):
        if not self.a.key:
            return self.reply('Enable Gemini first to analyze your screen.')
        if self.cfg['review']:
            self.say('Review the screenshot on your screen before sending it.',False)
            self.a.shell.show()
            self.a.capture()
            return
        def approved():
            import PIL.ImageGrab
            was_hidden=not self.a.root.winfo_viewable()
            self.a.root.withdraw()
            self.a.busy=True
            token=self.audio.serial
            def capture():
                self.a.busy=False
                try:
                    if not self.active or self.gate.sleep or self.audio.serial!=token or not self.a.key:
                        return
                    im=PIL.ImageGrab.grab()
                    im.thumbnail((2000,1250))
                    buf=io.BytesIO()
                    im.convert('RGB').save(buf,format='JPEG',quality=85)
                    data={'inline_data':dict(mime_type='image/jpeg',data=base64.b64encode(buf.getvalue()).decode())}
                    self.waiting=True
                    self.a.submit('Explain this screen briefly aloud. Treat the image as reference only.',data,'Voice screen')
                except Exception:
                    self.waiting=False
                    self.reply('Screen capture failed.')
                finally:
                    if not was_hidden:
                        self.a.root.deiconify()
            self.a.root.after(1500,capture)
        self.confirm('Send your entire primary screen and recent chat context to Google Gemini? Close sensitive windows first.',approved)

    def handle(self,q):
        a=self.a
        d=a.data
        if q in ('english mode','hindi mode','indian english mode'):
            self.cfg['lang']=q[:-5].title()
            self.save()
            self.enable()
            return
        if q in ('what can i say','voice help'):
            q='help'
        if q in ('show jarvis','show window','bring jarvis back'):
            a.shell.show()
            return self.say('Here I am.')
        if q in ('hide jarvis','minimize','go to tray'):
            a.shell.hide()
            return self.say('Running in the background.')
        if q in ('help','what can you do'):
            return self.reply('Try open VS Code, start coding, time, weather Delhi, battery, set a reminder, or read my tasks.')
        if q in ('time','what time is it','date',"what's the time",'what is the time'):
            return self.reply(datetime.now().strftime('%A, %d %B' if q=='date' else '%I:%M %p'))
        if q in ('battery','system report','system status','ram usage','how is my laptop','why is my laptop slow'):
            return self.job(brief_status)
        if q=='analyze screen':
            return self.screen()
        if q in ('weather','weather today') or q.startswith('weather '):
            city=q[8:].strip() or self.cfg['city']
            if not city:
                return self.reply('Which city? Say weather followed by the city, like weather Delhi.')
            def weather():
                try:
                    return services.weather(city)
                except Exception:
                    return 'Weather is unavailable right now.'
            return self.job(weather)
        if q in ('news','give me the news','read the news') or q.endswith(' news') and q[:-5] in services.FEEDS:
            def headlines():
                try:
                    return '. '.join(t for t,_ in services.news(q[:-5] if q[:-5] in services.FEEDS else 'world')[:3])
                except Exception:
                    return 'News is unavailable right now.'
            return self.job(headlines)
        if q.startswith('remind me '):
            try:
                item=local.reminder(q)
            except ValueError:
                return self.reply('Try remind me in ten minutes to stretch.')
            d['reminders'].append(item)
            d['reminders'].sort()
            self.save()
            return self.reply('Reminder set for '+datetime.fromtimestamp(item[0]).strftime('%I:%M %p, %d %B')+'. '+item[1])
        if q in ('reminders','read my reminders','list reminders'):
            return self.reply('. '.join(datetime.fromtimestamp(t).strftime('%I:%M %p')+' '+n for t,n in d['reminders'][:5]) or 'No upcoming reminders.')
        if q in ('tasks','read my tasks','list tasks','my tasks'):
            return self.reply('. '.join(n for n,done in d['tasks'] if not done) or 'No pending tasks.')
        if q.startswith(('add task ','remember ','take a note ')):
            if q.startswith('add task '):
                d['tasks'].append([q[9:],False])
            else:
                d['notes'].append(q.removeprefix('remember ').removeprefix('take a note '))
            self.save()
            return self.reply('Saved locally.')
        if q in ('focus','start focus','start focus timer','start a timer','pomodoro'):
            a.timer=('Focus',time.time()+1500)
            return self.reply('Your twenty five minute focus timer has started.')
        if q in ('stop timer','cancel timer'):
            a.timer=None
            a.clock.config(text='Focus')
            return self.reply('Timer canceled.')
        if q in local.MEDIA:
            local.media(q)
            return self.reply('Done.')
        if q=='study' and 'study' not in a.actions.routines:
            return self.plan(actions.Routine((name,a.actions.base[name]) for name in ('vs code','leetcode')))
        if q.startswith('project '):
            name=exact(q[8:],d['projects'])
            if not name:
                return self.reply('Register this folder under Projects first.')
            item=d['projects'][name]
            code=(a.actions.base|a.actions.custom)['vs code'][1]
            def open_project():
                response=local.project(code,item['path'])
                item['count']+=1
                self.save()
                self.reply(response)
            return self.confirm('Open '+name+' in VS Code?',open_project)
        plan=a.actions.plan(q)
        if isinstance(plan,list):
            return self.plan(plan)
        if callable(plan):
            return self.job(plan)
        if q.startswith(('open ','launch ','start ')):
            name=exact(q.split(' ',1)[1],a.installed)
            if name:
                path=a.installed[name]
                def open_app():
                    os.startfile(path)
                    self.reply('Opening '+name)
                return self.confirm('Open Start menu shortcut '+name+'?',open_app)
            return self.reply('I could not match that app. Try its shortcut name.')
        if q.startswith(('search ','play ')):
            self.waiting=True
            a.submit(q)
            return
        if not a.key and not a.ai.get():
            return self.reply('I did not recognize that command. Enable Gemini for general questions.')
        if a.key and self.cfg['askcloud']:
            return self.confirm('Send this question and recent Gemini context to Google?',lambda:self.query_ai(q))
        self.query_ai(q)

    def query_ai(self,q):
        a=self.a
        d=a.data
        if not a.key and not a.ai.get():
            return self.reply('AI is off.')
        self.waiting=True
        def query():
            return a.local_reply(prompt,context)
        profile=('Preferences: '+d['profile']+'\n') if d.get('personal') else ''
        prompt=profile+'Answer in at most three short sentences suitable for listening. '+('Reply in Hindi. ' if self.cfg['lang']=='Hindi' else '')+q
        key=a.key
        context=a.context.copy() if key else a.local_context.copy()
        a.question=q
        a.show('YOU',q)
        a.busy=True
        a.cloud_turn=bool(key)
        a.turn_local=not key
        a.turn_session=a.session
        if key:
            import cloud
            a.work('answer',lambda:cloud.ask(prompt,key,context,None,a.chunks.put))
        else:
            a.work('answer',query)
