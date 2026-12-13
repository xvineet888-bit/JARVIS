import cinema
import privacy
import handsfree
import studio, services
import workbench, local
import actions
import extras
import dashboard, cloud
from panels import sd as simpledialog,mb as messagebox
import ctypes, datetime, json, os, queue, re, shutil, subprocess, threading
import tkinter as tk
from tkinter import filedialog, scrolledtext
from pathlib import Path
from urllib.parse import quote_plus
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

HOME = Path(os.getenv("LOCALAPPDATA", str(Path.home()))) / "JarvisDesktop"
LOG = HOME / "chat.json"
WIN = Path(os.getenv("SystemRoot", r"C:\Windows")) / "System32"
SITES = dict(google="https://www.google.com", youtube="https://www.youtube.com",
             wikipedia="https://www.wikipedia.org", github="https://github.com")
APPS = {"calculator":"calc.exe", "notepad":"notepad.exe", "paint":"mspaint.exe"}
HELP = """Try “open calculator”, “open notepad”, “open paint”, “open GitHub”, “open Wikipedia”, “search CSS grid”, “play jazz”, “what time is it”, “date” or “system status”.
Use Music to select an audio file. Choose Gemini for cloud chat or Local AI for Ollama. With wake mode on, say “Hey Jarvis” followed by your command in one sentence."""
HELP += "\n**Workspace** · find apps, project NAME, reminders, remind me in 10 minutes to stretch, analyze screen, organize downloads, volume up, mute, play pause, my notes, remember TEXT.\n"
HELP += "\n"+actions.HELP
HELP += "\n**Toolbox** · tasks, add task NAME, notes, focus, clipboard, find file NAME, weather Delhi, technology news, toggle theme. Ctrl+B hides the sidebar."
MODEL = os.getenv("JARVIS_MODEL", "qwen2.5-coder:3b")


def status():
    memory = (ctypes.c_uint32 * 16)()
    memory[0] = ctypes.sizeof(memory)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory)):
        raise OSError("Memory unavailable")
    free = shutil.disk_usage(Path.home()).free / 2**30
    return f"RAM {memory[1]}% in use    /    {free:.1f} GB free    /    {os.cpu_count()} logical CPUs"


def ask(prompt, history):
    messages = [{"role":"system","content":"You are Jarvis, a concise desktop and programming assistant. You cannot execute actions. Give practical code examples when asked."}]
    for question, answer in history[-10:]:
        messages.extend([{"role":"user","content":question}, {"role":"assistant","content":answer}])
    messages.append({"role":"user","content":prompt})
    data = json.dumps(dict(model=MODEL, messages=messages, stream=False)).encode()
    request = Request("http://127.0.0.1:11434/api/chat", data, {"Content-Type":"application/json"})
    with urlopen(request, timeout=120) as response:
        return json.load(response)["message"]["content"]


def command(raw, ai, history, key=None, remote=None, profile=""):
    q = raw.lower().strip().rstrip("?.!")
    now = datetime.datetime.now()
    if q in ("help","commands","hello","hi"):
        return HELP
    if q in ("time","the time","what time is it","what is the time","what's the time"):
        return now.strftime("It's %I:%M %p.")
    if q in ("date","today's date","what is today's date"):
        return now.strftime("%A, %d %B %Y")
    if q == "system status":
        return status()
    if q.startswith("open "):
        name = q[5:].replace("you tube","youtube").replace("git hub","github")
        if name in APPS:
            subprocess.Popen([str(WIN / APPS[name])])
        elif name in SITES:
            os.startfile(SITES[name])
        else:
            return "That shortcut isn't configured. Type help for available commands."
        return f"Opening {name}."
    for prefix, link in (("search ","https://www.google.com/search?q="),
                         ("play ","https://www.youtube.com/results?search_query=")):
        if q.startswith(prefix):
            os.startfile(link + quote_plus(raw[len(prefix):]))
            return "Opened search results in your browser."
    if key:
        return remote() if remote else cloud.ask(raw,key)
    if ai:
        return ask(profile+raw, history)
    return "I don't recognize that shortcut. Type help or choose Gemini or Local AI for open-ended questions."


def wake_command(words):
    match = re.fullmatch(r"hey[, ]+jarvis[,.! ]+(.+)", words, re.I)
    return match[1].strip() if match else ""


def load():
    if LOG.exists():
        rows = json.loads(LOG.read_text(encoding="utf8"))
        if not isinstance(rows,list) or not all(isinstance(r,list) and len(r)==2 and
                all(isinstance(x,str) for x in r) for r in rows):
            raise ValueError()
        return rows[-100:]
    return []


BG, CARD, INK, CYAN, MUTED = "#08121f","#122338","#eef6ff","#55efda","#a2b7cf"


class Desktop(workbench.Workspace,studio.Studio):
    def __init__(self, root):
        self.root = root
        root.title("JARVIS — AI-Powered Desktop Assistant")
        root.geometry(f"{min(root.winfo_screenwidth()-40,1380)}x{min(root.winfo_screenheight()-90,860)}")
        root.minsize(940,580)
        root.configure(bg=BG)
        root.option_add("*Font", "{Segoe UI} 11")
        self.events = queue.Queue()
        self.busy = False
        self.listening = False
        self.generation = 0
        self.setup(HOME,[] if any((HOME/f).exists() for f in ('workbench.json','studio3.json','voice4.json','workspace41.dat')) else load())
        self.body=body=tk.Frame(root,bg=BG)
        body.pack(side="left",fill="both",expand=True)
        self.actions=actions.Actions(HOME)
        self.ai, self.speak, self.wake = [tk.BooleanVar() for _ in range(3)]
        def bar(bottom=False):
            frame = tk.Frame(body,bg=BG)
            frame.pack(side="bottom" if bottom else "top",fill="x",padx=15,pady=4)
            return frame

        def button(frame,text,fn,accent=False):
            tk.Button(frame,text=text,command=fn,bg=CYAN if accent else CARD,
                      fg=BG if accent else INK,activebackground=MUTED, relief="flat",
                      cursor="hand2",font=("Segoe UI",10),padx=8,pady=5).pack(side="left",padx=(0,6))

        head = bar()
        studio.btn(head,"☰",self.collapse,side="left",padx=3)
        self.orb=tk.Canvas(head,width=48,height=48,bg=BG,highlightthickness=0)
        self.orb.pack(side="left")
        tk.Label(head,text="J A R V I S",bg=BG,fg=CYAN,font=("Segoe UI",22,"bold")).pack(side="left")
        self.state = tk.Label(head,text="Ready",bg=BG,fg=INK)
        self.state.pack(side="right")
        self.greeting=tk.Label(head,text="Welcome back, "+self.data["name"],bg=BG,fg=MUTED)
        self.greeting.pack(side="left",padx=20)
        self.draw = dashboard.render(bar())
        self.samples = queue.Queue()
        self.key = None
        self.local_context = []
        self.context = []
        self.chunks = queue.SimpleQueue()
        self.streaming = False
        self.cloud_turn = False
        self.session = 0
        self.cloud_on = tk.BooleanVar()
        control = bar()
        for name,var in [("Gemini",self.cloud_on),("Local AI",self.ai),("Speak replies",self.speak),("Hey Jarvis",self.wake)]:
            tk.Checkbutton(control,text=name,variable=var,selectcolor=CARD,bg=BG,
                fg=INK,activebackground=BG,activeforeground=CYAN,
                command=lambda v=var:self.select(v)).pack(side="left",padx=5)
        button(control,"Clear history",self.clear)
        button(control,"Save chat",self.export)
        self.hands=handsfree.Voice(self,HOME,body)
        tools = bar(True)
        button(tools,"Analyze file",self.analyze)
        button(tools,"Reset context",self.reset)
        button(tools,"Forget key",self.forget)
        self.mode=tk.Label(tools,text="Shortcuts only",bg=BG,fg=CYAN)
        self.mode.pack(side="right")
        line = bar(True)
        self.entry = tk.Entry(line,fg=INK,bg=CARD,insertbackground=CYAN,relief="flat")
        self.entry.pack(side="left",expand=True,fill="x",ipady=10,padx=(0,8))
        self.entry.bind("<Return>",lambda e:self.submit())
        button(line,"Listen",self.listen)
        button(line,"Send  →",self.submit,True)
        self.hint=tk.Label(body,bg=BG,fg=CYAN,anchor="w",font=("Segoe UI",9),width=1)
        self.hint.pack(side="bottom",fill="x",padx=16)
        self.entry.bind("<KeyRelease>",self.suggest)
        self.entry.bind("<Tab>",self.complete)
        shortcuts = bar(True)
        for label,cmd in [("Help","help"),("YouTube","open youtube"),("GitHub","open github"),
                          ("Notepad","open notepad"),("Calculator","open calculator")]:
            button(shortcuts,label,lambda c=cmd:self.submit(c))
        button(shortcuts,"Music",self.music)
        button(shortcuts,"Shortcuts",self.manage,True)
        button(shortcuts,"Coding",lambda:self.submit("start coding"))
        self.box = scrolledtext.ScrolledText(body,bg=CARD,fg=INK,wrap="word",relief="flat",
            padx=20,pady=14,spacing3=5,font=("Segoe UI",12))
        self.box.pack(fill="both",expand=True,padx=24,pady=6)
        for role,color in [("YOU",MUTED),("JARVIS",CYAN)]:
            self.box.tag_config(role,foreground=color,font=("Consolas",10,"bold"))
        extras.style(self.box)
        self.box.tag_config("reply",lmargin1=14,lmargin2=14,rmargin=44,background="#152c43")
        self.box.tag_lower("reply")
        self.box.tag_config("mine",lmargin1=60,lmargin2=60,rmargin=16,spacing1=10,spacing3=10)
        self.box.tag_config("JARVIS",spacing1=7)
        self.box.tag_config("YOU",spacing1=7)
        if not self.history:
            self.show("JARVIS","How can I help? Try “open VS Code” or choose Start voice on Home.")
        for q,a in self.history:
            self.show("YOU",q)
            self.show("JARVIS",a)
        self.mount(head,body)
        self.local_reply=ask
        self.entry.focus_set()
        self.cinema=cinema.Cinema(self,head)
        root.cinema_enabled=True
        def back(event):
            layer=root.grab_current()
            if hasattr(layer,'dismiss'):
                layer.dismiss()
            elif not layer:
                self.hands.stop()
            return 'break'
        root.bind('<Escape>',back)
        self.refresh()
        self.poll()

    def select(self,var):
        if var is self.wake:
            if var.get():
                self.hands.enable()
            else:
                self.hands.disable()
        elif var is self.speak and not var.get():
            if self.hands.active:
                self.hands.disable()
                self.hint.config(text='Voice mode paused. Spoken replies are required for hands-free confirmations.')
            else:
                self.hands.stop()
        elif var is self.ai and var.get():
            self.key = None
            self.cloud_on.set(False)
            self.toggle()
        elif var is self.cloud_on:
            self.toggle()
            self.key = None
            if var.get():
                try:
                    key=extras.credential('read')
                except Exception:
                    key=None
                notice=("Google receives unmatched prompts and up to ten previous Gemini exchanges "
                        "from this session, plus your optional AI profile. Charges may apply.")
                if key:
                    if not messagebox.askokcancel("Use saved Gemini key?",notice):
                        key=None
                else:
                    key=simpledialog.askstring("Gemini",notice+"\nEnter your API key from aistudio.google.com/apikey",
                                               show="*",parent=self.root)
                    if key and key.strip() and key.strip().isascii() and key.strip().isprintable():
                        key=key.strip()
                        if messagebox.askyesno("Remember key?","Save in Windows Credential Manager for this Windows account?",default="no"):
                            try:
                                extras.credential('save',key)
                            except Exception:
                                messagebox.showwarning("Session only","Windows storage unavailable. Using this key for this session only.")
                    else:
                        key=None
                self.key=key
                var.set(bool(key))
                if key:
                    self.ai.set(False)
            self.toggle()
        if var is self.ai or var is self.cloud_on:
            self.reset()

    def reset(self):
        self.local_context.clear()
        self.context.clear()
        self.session+=1
        self.mode.config(text="Gemini  •  fresh context" if self.key else
                         "Ollama  •  local history" if self.ai.get() else "Shortcuts only")


    def forget(self):
        if not messagebox.askyesno("Forget Gemini key","Disable Gemini and remove its saved Windows credential?"):
            return
        self.cloud_on.set(False)
        self.hands.cfg["cloud"]=False
        self.hands.save()
        self.select(self.cloud_on)
        try:
            extras.credential('delete')
        except Exception:
            messagebox.showwarning("Check Windows storage","Could not verify removal. Check JarvisDesktop/Gemini in Credential Manager.")

    def analyze(self):
        if self.busy:
            return
        if not self.key:
            return messagebox.showinfo("File analysis","Enable Gemini first.")
        path=filedialog.askopenfilename(title="Select a PDF, image or UTF-8 file")
        if not path:
            return
        try:
            data=extras.attachment(path)
        except (ValueError,OSError) as exc:
            return messagebox.showerror("Cannot attach",str(exc))
        prompt=simpledialog.askstring("Send file to Gemini?",
            f"Google will receive {Path(path).name}, your instructions and recent Gemini context.\n"
            "Check for private data and secrets first. Press OK to send.",
            initialvalue=self.entry.get().strip() or "Summarize this file and explain the key points.")
        if prompt and prompt.strip() and self.key:
            self.entry.delete(0,'end')
            self.submit(prompt.strip(),data,Path(path).name)

    def refresh(self):
        def sample():
            try:
                self.samples.put(dashboard.snapshot())
            except Exception:
                self.samples.put(([], "Metrics unavailable. Retrying…"))
        def check():
            try:
                sample=self.samples.get_nowait()
                for title,value,_ in sample[0]:
                    if title in self.cinema.trends and value is not None:
                        points=self.cinema.trends[title]
                        points.append(value)
                        del points[:-40]
                self.cinema.metrics=(*sample,{k:tuple(v) for k,v in self.cinema.trends.items()})
                self.draw(*sample)
            except queue.Empty:
                self.root.after(150,check)
                return
            self.root.after(4000 if self.root.winfo_viewable() else 16000,self.refresh)
        threading.Thread(target=sample,daemon=True).start()
        check()

    def show(self,role,words):
        if role=="JARVIS" and hasattr(self,"cinema"):
            self.cinema.note(words)
        self.box.config(state="normal")
        self.box.insert("end",role+"\n",role)
        if role=="YOU":
            self.box.insert("end",words+"\n","mine")
        else:
            start=self.box.index("end-1c")
            extras.markdown(self.box,words)
            self.box.tag_add("reply",start,"end-1c")
        self.box.insert("end","\n")
        self.box.config(state="disabled")
        self.box.see("end")

    def work(self,kind,fn):
        token = self.generation
        def run():
            try:
                event = (kind,fn(),token,False)
            except Exception as exc:
                privacy.record("request",exc)
                if kind in ("listen","wake","speak"):
                    msg = "Voice unavailable. Check Windows speech language, microphone access and PowerShell settings. See README."
                elif isinstance(exc,cloud.CloudError):
                    msg = str(exc)
                elif isinstance(exc,(URLError,TimeoutError,KeyError,ValueError)):
                    msg = f"Check that Ollama is running with {MODEL}. See README."
                else:
                    msg = "Could not finish that action. "+str(exc)
                event = (kind,msg,token,True)
            self.events.put(event)
        threading.Thread(target=run,daemon=True).start()

    def manage(self):
        if self.busy:
            return
        self.toggle()
        actions.manager(self.root,self.actions,set(SITES)|set(APPS))

    def submit(self,words=None,filedata=None,filename=None):
        if self.busy:
            return
        typed=words is None
        if words is None:
            words = self.entry.get().strip()
            self.entry.delete(0,"end")
        if not words:
            return
        if not filedata:
            words=services.intent(words)
            self.hint.config(text="")
            self.toggle()
            try:
                if self.route(words):
                    return
            except (ValueError,OSError,ImportError) as exc:
                self.show("JARVIS",str(exc))
                return
        self.generation += 1
        self.busy = True
        plan=None if filedata else self.actions.plan(words)
        if isinstance(plan,list) and (isinstance(plan,actions.Routine) or any(n in self.actions.custom for n,_ in plan)):
            if isinstance(plan,actions.Routine):
                plan=actions.choose(self.root,plan)
            else:
                details="\n".join(n+"  →  "+item[1] for n,item in plan)
                if not messagebox.askyesno("Open this shortcut?",details,default="no",parent=self.root):
                    plan=[]
            if not plan:
                self.busy=False
                self.state.config(text="Canceled")
                if typed:
                    self.entry.insert(0,words)
                return
        self.question = words if not filename else f"[{filename}] {words}"
        self.show("YOU",self.question)
        self.state.config(text="Working…")
        ai, key = self.ai.get(), self.key
        self.turn_local=ai and plan is None
        local=self.local_context.copy()
        context=self.context.copy()
        self.turn_session=self.session
        self.cloud_turn=False
        profile=("User preferences: "+self.data['profile']+"\n\n") if self.data.get('personal') else ""
        def remote():
            self.cloud_turn=True
            return cloud.ask(profile+words,key,context,filedata,self.chunks.put)
        if plan:
            self.work("answer",lambda:actions.run(plan))
        else:
            self.work("answer",remote if filedata else lambda:command(words,ai,local,key,remote,profile))

    def preview(self,finish=False):
        pieces=[]
        while not self.chunks.empty():
            pieces.append(self.chunks.get())
        if finish and self.streaming:
            self.box.config(state="normal")
            self.box.delete("draft","end-1c")
            self.box.mark_unset("draft")
            self.streaming=False
            self.box.config(state="disabled")
        elif pieces and not finish:
            self.box.config(state="normal")
            if not self.streaming:
                self.box.mark_set("draft","end-1c")
                self.box.mark_gravity("draft","left")
                self.box.insert("end","JARVIS\n","JARVIS")
                self.streaming=True
                self.state.config(text="Receiving…")
            self.box.insert("end","".join(pieces))
            self.box.config(state="disabled")
            self.box.see("end")

    def toggle(self):
        self.generation += 1
        if not self.busy:
            self.state.config(text="Ready")

    def listen(self):
        if not self.busy:
            if self.hands.ready:
                self.hands.gate.sleep=False
                self.hands.gate.arm(__import__('time').monotonic(),12)
            else:
                self.hands.enable(True)

    def poll(self):
        self.preview()
        try:
            kind,value,token,error = self.events.get_nowait()
        except queue.Empty:
            pass
        else:
            if kind=="answer":
                self.preview(True)
            self.busy = False
            self.state.config(text="Ready")
            if error:
                if self.hands.waiting:
                    self.hands.say(value)
                    self.hands.waiting=False
                self.show("JARVIS",value)
            elif kind=="answer":
                self.show("JARVIS",value)
                if self.cloud_turn and self.turn_session==self.session and self.key:
                    self.context=(self.context+[(self.question,value)])[-10:]
                    self.mode.config(text=f"Gemini  •  {len(self.context)}/10 exchanges")
                if self.turn_local and self.turn_session==self.session:
                    self.local_context=(self.local_context+[(self.question,value)])[-10:]
                self.history.append([self.question,value])
                del self.history[:-100]
                try:
                    self.store.save()
                except OSError:
                    self.show("JARVIS","Could not save local history.")
                if self.speak.get() and not self.hands.gate.sleep and not self.hands.silence:
                    self.hands.say(value,self.hands.waiting)
                self.hands.waiting=False
            self.hands.silence=False
        self.root.after(150,self.poll)

    def clear(self):
        if self.busy:
            return messagebox.showinfo("Jarvis","Wait for the current reply to finish.")
        if messagebox.askyesno("Clear chat","Clear this conversation in JARVIS?"):
            self.history.clear()
            self.store.save()
            self.reset()
            self.box.config(state="normal")
            for child in self.box.winfo_children():
                child.destroy()
            self.box.delete("1.0","end")
            self.show("JARVIS","History cleared.")

    def export(self):
        path = filedialog.asksaveasfilename(defaultextension=".txt",initialfile="Jarvis-chat.txt")
        if path:
            Path(path).write_text("\n\n".join(f"You: {q}\nJarvis: {a}" for q,a in self.history),encoding="utf8")

    def music(self):
        path = filedialog.askopenfilename(filetypes=[("Audio","*.mp3 *.wav *.flac *.m4a")])
        if path and Path(path).suffix.lower() in (".mp3",".wav",".flac",".m4a"):
            os.startfile(path)


if __name__ == "__main__":
    import sys
    if sys.argv[1:]==['--verify-bundle']:
        import vosk,sounddevice,win32crypt,panels
        probe=tk.Tk()
        probe.withdraw()
        cinema.Layout(960,600)
        panels.banner('Coding',760)
        probe.destroy()
        raise SystemExit(0)
    privacy.setup(HOME)
    root = tk.Tk()
    if os.name=='nt':
        import win32event,win32api
        lock=win32event.CreateMutex(None,False,r'Local\JarvisVoice41')
        if win32api.GetLastError()==183:
            root.withdraw()
            messagebox.showinfo('Jarvis','Jarvis is already running. Restore it from the tray or press Ctrl+Alt+J.')
            root.destroy()
            raise SystemExit(0)
    def report(kind,err,tb):
        privacy.record('ui',err)
        messagebox.showerror("Jarvis","An action failed. See errors.log in your JarvisDesktop data folder.")
    root.report_callback_exception=report
    try:
        app = Desktop(root)
    except Exception as exc:
        privacy.record("startup",exc)
        messagebox.showerror("Jarvis",f"Check your Windows account and access to {HOME}. Back up the folder before troubleshooting.")
        raise
    root.mainloop()
