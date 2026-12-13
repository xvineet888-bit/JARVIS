"""Exact controls and a bounded conversation window."""
import re
import services
from speechio import STOP

WAKE=r'(?:(?:hey|hi|okay|ok|हे|हेलो|हाय) )?(?:hey computer|हे कंप्यूटर|जार्विस|jarvis|jar vis|jar vice|जार्विस|जारविस|जारविस्|जार्विस्|जार विस)(?: |$)'
RESUME={'wake up','wake up jarvis','जाग जाओ','उठ जाओ','जागो','jaag jao'}
SLEEP={'go to sleep','sleep','sleep mode','सो जाओ','so jao','सो जा'}
YES={'yes','yes please','confirm','do it','haan','han','हां','हाँ','कर दो','जी हां'}
NO={'cancel','no','no thanks','नहीं','नही','रद्द करो','nahin','nahi'}
MUTE={'turn off microphone','microphone off','turn off the microphone','माइक बंद करो','mic off'}
WORDS={'one':1,'two':2,'three':3,'four':4,'five':5,'six':6,'seven':7,'eight':8,'nine':9,'ten':10,
       'fifteen':15,'twenty':20,'twenty five':25,'thirty':30,'forty five':45,'sixty':60,
       'एक':1,'दो':2,'तीन':3,'पांच':5,'पाँच':5,'दस':10,'पंद्रह':15,'बीस':20,'तीस':30}
def digits(t):
    return re.sub(r'(?<!\S)('+'|'.join(sorted(WORDS,key=len,reverse=True))+r')(?= (?:seconds?|minutes?|hours?|मिनट|सेकंड|घंटे|am|pm)\b)',lambda m:str(WORDS[m[0]]),t)

def simplify(s):
    return ' '.join(s.lower().replace('’',"'").replace(',',' ').strip(' .?!।').split())

def parse(raw):
    q=simplify(raw)
    for a,b in [('v s code','vs code'),('वी एस कोड','vs code'),('वीएस कोड','vs code'),('you tube','youtube'),
                ('यू ट्यूब','youtube'),('यूट्यूब','youtube'),('कैलकुलेटर','calculator'),('गूगल','google'),
                ('नोटपैड','notepad'),('git hub','github'),('एक्स एम पी','xampp'),('a m','am'),('p m','pm')]:
        q=re.sub(r'(?<!\S)'+re.escape(a)+r'(?!\S)',b,q)
    aliases={'time kya hai':'time','kya time hai':'time','समय बताओ':'time','कितने बजे हैं':'time','टाइम क्या है':'time',
        'कितना बजा है':'time','आज की तारीख':'date','आवाज बढ़ाओ':'volume up','आवाज कम करो':'volume down',
        'आवाज़ कम करो':'volume down','मौसम बताओ':'weather','आज का मौसम कैसा है':'weather',
        "what's the weather today":'weather','what is the weather today':'weather','weather today':'weather',
        "what's using my ram":'system report','what is using my ram':'system report','what is using ram':'system report',
        'मेरी स्क्रीन समझाओ':'analyze screen',"explain what's on my screen":'analyze screen','explain my screen':'analyze screen',
        'explain what is on my screen':'analyze screen','screen samjhao':'analyze screen',
        "i'm going to study":'study','i am going to study':'study','study mode':'study','पढ़ाई शुरू करो':'study',
        'आज की खबरें':'news','tell me the time':'time','how much battery is left':'battery',
        'battery percentage':'battery','what time is it now':'time','switch to hindi':'hindi mode','हिंदी में बात करो':'hindi mode','इंग्लिश में बात करो':'english mode','अंग्रेज़ी में बात करो':'english mode',
        'अंग्रेजी में बात करो':'english mode','इंग्लिश मोड':'english mode','switch to english':'english mode'}
    q=aliases.get(q,q)
    q=q.replace(' and open ',' and ')
    q=re.sub(r'^(.+?) (?:kholo|khol do|open karo|खोलो|खोल दो|ओपन करो)$',r'open \1',q)
    q=re.sub(r'^(.+?) (?:का मौसम बताओ|ka mausam batao)$',r'weather \1',q)
    q=re.sub(r'^open (?:my )?(.+) project$',r'project \1',q)
    q=re.sub(r'^(?:open )?youtube (?:and )?(?:play|search for) (.+)$',r'play \1',q)
    q=re.sub(r'^play (.+) on youtube$',r'play \1',q)
    q=re.sub(r'^youtube (?:पर|pe) (.+) (?:चलाओ|chalao)$',r'play \1',q)
    q=re.sub(r'^(?:set a reminder|set reminder) (.+)$',r'remind me \1',q)
    if q.startswith('remind me ') or 'बाद' in q:
        q=digits(q)
        m=re.fullmatch(r'(?:मुझे )?(\d+) (मिनट|सेकंड|घंटे) बाद (.+?) (?:की |के लिए )?याद दिलाना',q)
        if m:
            unit={'मिनट':'minutes','सेकंड':'seconds','घंटे':'hours'}[m[2]]
            q=f'remind me in {m[1]} {unit} to {m[3]}'
    return services.intent(q)

class Gate:
    def __init__(self):
        self.deadline=0
        self.sleep=False
        self.pending=None
        self.choices=None
    def arm(self,now,seconds):
        self.deadline=now+seconds if seconds else 0
    def hear(self,raw,now):
        s=simplify(raw)
        s=re.sub(r"^(?:hey computer|हे कंप्यूटर|हे कम्प्यूटर)(?= |$)","hey jarvis",s)
        m=re.match(WAKE,s)
        if m:
            s=s[m.end():].strip()
        if s in MUTE:
            return 'off',''
        if self.sleep:
            if s in RESUME:
                self.sleep=False
                return 'awake',''
            return 'ignore',''
        if s in STOP:
            return 'stop',''
        if s in SLEEP:
            self.sleep=True
            self.deadline=0
            self.pending=None
            return 'sleep',''
        if self.pending is not None:
            if now>=self.deadline:
                self.pending=None
                return 'expired',''
            if s in YES:
                fn=self.pending
                self.pending=None
                self.deadline=0
                return 'confirmed',fn
            if s in NO:
                self.pending=None
                self.deadline=0
                return 'cancel',''
            if self.choices and s.startswith(('only ','just ','सिर्फ ')):
                return 'subset',parse(s.split(' ',1)[1])
            return 'repeat',''
        if not m and now>=self.deadline:
            return 'ignore',''
        if not s or s in RESUME:
            return 'awake',''
        self.deadline=0
        return 'command',parse(s)
