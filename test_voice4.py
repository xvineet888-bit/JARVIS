import unittest,tempfile,time,json,io,zipfile,queue
from unittest.mock import MagicMock,patch
from pathlib import Path
import handsfree,phrases,local,actions,speechio

class SpeechTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name)
        self.g=phrases.Gate()

    def test_wake(self):
        for command in ('Hey Jarvis, open VS Code','hey computer open v s code','jarvis open visual studio code'):
            action,q=self.g.hear(command,6)
            self.assertEqual(action,'command')
            self.assertEqual(actions.Actions(self.home).plan(q)[0][0],'vs code')
        self.assertEqual(self.g.hear('what is my password',7)[0],'ignore')
        self.assertEqual(self.g.hear('hey jarvis',7)[0],'awake')

    def test_window(self):
        self.g.arm(10,9)
        self.assertEqual(self.g.hear('open calculator',18)[0],'command')
        self.g.arm(20,9)
        self.assertEqual(self.g.hear('open calculator',29)[0],'ignore')

    def test_sleep(self):
        self.g.hear('go to sleep',1)
        self.assertEqual(self.g.hear('hey jarvis open youtube',2)[0],'ignore')
        self.assertEqual(self.g.hear('wake up',5)[0],'awake')
        self.assertEqual(self.g.hear('stop talking',7)[0],'stop')
        self.assertEqual(self.g.hear('turn off microphone',8)[0],'off')

    def test_cancel(self):
        for value in ['no','cancel','नहीं','go to sleep']:
            g=phrases.Gate()
            g.pending=MagicMock()
            g.arm(10,15)
            g.hear(value,14)
            self.assertIsNone(g.pending)
            self.assertNotEqual(g.hear('yes',15)[0],'confirmed')

    def test_expired(self):
        self.g.pending=MagicMock()
        self.g.arm(10,15)
        self.assertEqual(self.g.hear('yes',25)[0],'expired')
        self.assertIsNone(self.g.pending)

    def test_yes_once(self):
        self.g.pending=MagicMock()
        self.g.arm(10,15)
        self.assertEqual(self.g.hear('yes and run paint',11)[0],'repeat')
        self.assertEqual(self.g.hear('yes',12)[0],'confirmed')
        self.assertEqual(self.g.hear('yes',13)[0],'ignore')

    def test_hindi(self):
        for q in ['हे जार्विस यूट्यूब खोलो','hey jarvis youtube kholo','हे कंप्यूटर यूट्यूब खोल दो']:
            self.assertEqual(self.g.hear(q,5),('command','open youtube'))
        self.assertEqual(phrases.parse('मुझे पांच मिनट बाद पानी की याद दिलाना'),'remind me in 5 minutes to पानी')

    def test_voice_english(self):
        for raw,want in [('open youtube and play Arijit Singh','play arijit singh'),('what’s using my ram','system report'),
                         ('remind me to exercise in thirty minutes','remind me to exercise in 30 minutes'),
                         ('open my Meal Mate project','project meal mate'),('what’s the weather today','weather')]:
            self.assertEqual(phrases.parse(raw),want)

    def test_archive(self):
        def zipped(name):
            data=io.BytesIO()
            with zipfile.ZipFile(data,'w') as z:
                z.writestr(name,b'x')
            data.seek(0)
            return data
        with patch('speechio.urlopen',return_value=zipped('../bad')):
            with self.assertRaises(ValueError):
                speechio.model_path(self.home,'English')
        with patch('speechio.urlopen',return_value=zipped(speechio.MODELS['English']+'/am/final.mdl')) as request:
            for _ in range(2):
                self.assertTrue(speechio.model_path(self.home,'English').exists())
            request.assert_called_once()

    def test_routine_selection(self):
        v=handsfree.Voice.__new__(handsfree.Voice)
        v.a=MagicMock()
        v.a.busy=False
        v.a.root.grab_current.return_value=None
        v.a.actions=actions.Actions(self.home)
        v.ready=v.active=True
        v.waiting=v.one=False
        v.audio=speechio.Audio(self.home)
        v.gate=self.g
        v.label=MagicMock()
        v.reply=MagicMock()
        v.job=MagicMock()
        v.handle('coding')
        for response in ('only v s code','yes'):
            self.g.arm(time.monotonic(),15)
            v.audio.events.put(('heard',0,(0,response)))
            v.pump()
        with patch('actions.launch') as launch:
            v.job.call_args.args[0]()
            launch.assert_called_once_with(v.a.actions.base['vs code'])

    def test_legacy_data(self):
        old=self.home/'studio3.json'
        original=json.dumps(dict(chats={'General':[]},active='General',name='Example'))
        old.write_text(original)
        store=local.Store(self.home,[])
        store.data['name']='test'
        store.save()
        self.assertEqual(old.read_text(),original)
        self.assertEqual(store.path.name,'workspace41.dat')

class StreamTest(unittest.TestCase):
    def test_stream_lifetime(self):
        import sys,threading
        done=threading.Event()
        sd,vosk=MagicMock(),MagicMock()
        sd.query_devices.return_value={'default_samplerate':48000,'name':'test mic'}
        def stream(**kw):
            device=MagicMock()
            device.__enter__.side_effect=lambda:kw['callback'](b'frames',0,None,None)
            device.__exit__.side_effect=lambda *args:done.set()
            return device
        sd.RawInputStream.side_effect=stream
        decoder=vosk.KaldiRecognizer.return_value
        decoder.AcceptWaveform.return_value=True
        decoder.Result.return_value=json.dumps({'text':'hey computer time'})
        with patch.dict(sys.modules,{'sounddevice':sd,'vosk':vosk}),patch('speechio.model_path',return_value='model'),patch('speechio.time.monotonic',return_value=100):
            audio=speechio.Audio(None)
            audio.quiet_until=0
            with patch.object(audio,'off'):
                audio.start('English')
                self.assertEqual(audio.events.get(timeout=2)[0],'ready')
                event=audio.events.get(timeout=2)
            self.assertEqual(event[2][1],'hey computer time')
            audio.off()
            self.assertTrue(done.wait(2))

    def test_stale_output(self):
        a=speechio.Audio(None)
        seq=a.talk
        a.stop()
        self.assertNotEqual(a.talk,seq)
        self.assertFalse(a.speaking)
