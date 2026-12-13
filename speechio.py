"""One local microphone stream. The UI receives final transcripts, never audio."""
import tuning,privacy
import json,os,queue,threading,time,zipfile,tempfile,shutil,re
from pathlib import Path
from urllib.request import urlopen

MODELS={'English':'vosk-model-small-en-us-0.15','Indian English':'vosk-model-small-en-in-0.4','Hindi':'vosk-model-small-hi-0.22'}
STOP={'stop talking','stop speaking','be quiet','quiet please','चुप हो जाओ','बोलना बंद करो','चुप रहो'}

def model_path(home,language):
    base=home/'models'
    name=MODELS[language]
    final=base/name
    if (final/'am/final.mdl').is_file():
        return final
    base.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=base) as temp:
        archive=Path(temp)/'voice.zip'
        with urlopen('https://alphacephei.com/vosk/models/'+name+'.zip',timeout=45) as source,archive.open('wb') as out:
            while True:
                block=source.read(262144)
                if not block:
                    break
                out.write(block)
                if out.tell()>90000000:
                    raise ValueError('Oversized model')
        with zipfile.ZipFile(archive) as z:
            if sum(x.file_size for x in z.infolist())>250000000:
                raise ValueError('Invalid model size')
            for f in z.namelist():
                if not f.startswith(name+'/') or '..' in f or ':' in f or chr(92) in f:
                    raise ValueError('Invalid model path')
            z.extractall(temp)
        extracted=Path(temp)/name
        if not (extracted/'am/final.mdl').is_file():
            raise ValueError('Invalid package')
        extracted.rename(final)
    return final

def clean(text):
    text=re.sub(r'```.*?```',' Code is in the chat. ',text,flags=re.S)
    text=re.sub(r'https?://\S+','link in chat',text)
    return ' '.join(re.sub(r'[*#`_]+',' ',text).split())[:800]

class Audio:
    def __init__(self,home):
        self.home=home
        self.events=queue.SimpleQueue()
        self.serial=0
        self.level=-96
        self.threshold=-96
        self.sample_id=0
        self.diagnostics=False
        self.talk=0
        self.speaking=False
        self.quiet_until=0
        self.session=threading.Lock()
        self.voice_lock=threading.Lock()

    def stop(self):
        self.talk+=1
        self.speaking=False
        self.quiet_until=time.monotonic()+.35

    def off(self):
        self.serial+=1
        self.level=-96
        self.stop()

    def speak(self,words,lang,rate,preferred=''):
        self.stop()
        token=self.talk
        text=clean(words)
        if not text:
            return
        self.speaking=True
        def reader():
            with self.voice_lock:
                if self.talk!=token:
                    return
                try:
                    import pythoncom,win32com.client
                    pythoncom.CoInitialize()
                    try:
                        s=win32com.client.Dispatch('SAPI.SpVoice')
                        s.Rate=int(rate)
                        voices=s.GetVoices()
                        for i in range(voices.Count):
                            v=voices.Item(i)
                            if (preferred and v.GetDescription()==preferred) or (not preferred and lang=='Hindi' and '439' in v.GetAttribute('Language')):
                                s.Voice=v
                                break
                        if token==self.talk:
                            s.Speak(text,1|16)
                            while not s.WaitUntilDone(40):
                                if token!=self.talk:
                                    s.Speak('',1|2|16)
                                    break
                        del s
                    finally:
                        pythoncom.CoUninitialize()
                except Exception as exc:
                    privacy.record('speaker',exc)
                    self.events.put(('speaker_error',token,'Windows speech output unavailable. Check the selected SAPI voice and speakers.'))
                finally:
                    if self.talk==token:
                        self.quiet_until=time.monotonic()+.4
                        self.speaking=False
                        self.events.put(('finished',token,''))
        threading.Thread(target=reader,daemon=True).start()

    def start(self,lang,device=None):
        self.off()
        token=self.serial
        def listen():
            with self.session:
                if token!=self.serial:
                    return
                try:
                    import sounddevice as sd,vosk
                    vosk.SetLogLevel(-1)
                    folder=model_path(self.home,lang)
                    if token!=self.serial:
                        return
                    model=vosk.Model(str(folder))
                    info=sd.query_devices(device,'input')
                    rate=int(info['default_samplerate'])
                    rec=vosk.KaldiRecognizer(model,rate)
                    chunks=queue.Queue(maxsize=18)
                    def capture(data,frames,timing,status):
                        try:
                            chunks.put_nowait((bytes(data),self.speaking,self.talk))
                        except queue.Full:
                            pass
                    if token!=self.serial:
                        return
                    with sd.RawInputStream(samplerate=rate,device=device,channels=1,dtype='int16',
                                           blocksize=int(rate*.09),callback=capture):
                        self.events.put(('ready',token,info['name']))
                        old=None
                        while token==self.serial:
                            try:
                                block,talking,epoch=chunks.get(timeout=.4)
                            except queue.Empty:
                                continue
                            if self.diagnostics or self.threshold>-96:
                                self.level=tuning.db(block)
                                self.sample_id+=1
                            if epoch!=self.talk or (not talking and time.monotonic()<self.quiet_until):
                                continue
                            if old!=(talking,epoch):
                                rec.Reset()
                                old=(talking,epoch)
                                peak=-96
                            peak=max(peak,self.level)
                            final=rec.AcceptWaveform(block)
                            if talking:
                                value=json.loads(rec.Result() if final else rec.PartialResult()).get('text' if final else 'partial','')
                                if any(value.endswith(x) for x in STOP):
                                    self.events.put(('interrupt',token,epoch))
                            elif final:
                                value=json.loads(rec.Result()).get('text','').strip()
                                loud=peak>=self.threshold
                                peak=-96
                                if value and self.diagnostics:
                                    self.events.put(('preview',token,(epoch,value,loud)))
                                elif value and loud:
                                    self.events.put(('heard',token,(epoch,value)))
                except Exception as e:
                    privacy.record('recognition',e)
                    self.events.put(('error',token,f'{type(e).__name__}: {str(e)[:190]}'))
        threading.Thread(target=listen,daemon=True).start()
