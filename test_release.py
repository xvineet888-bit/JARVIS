from unittest.mock import MagicMock,patch
from pathlib import Path
from array import array
import unittest,tempfile,sys,json
import handsfree,local,actions,privacy,tuning,install,cloud
class Release(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home=Path(folder.name)
        self.actions=actions.Actions(self.home)

    def test_meter(self):
        self.assertEqual(tuning.db(bytes(100)),-96)
        self.assertEqual(tuning.db(array('h',[16384]*32).tobytes()),-6)
        self.assertEqual(tuning.db(array('h',[-32768]*64).tobytes()),0)

    def test_filter(self):
        self.assertEqual(tuning.threshold([-56]*30+[-5]),-49)
        for invalid in ([],[-96]*20,[-10]*20):
            self.assertRaises(ValueError,tuning.threshold,invalid)

    def test_phrase(self):
        alias=tuning.alias('Work time','start coding',self.actions)
        result=tuning.resolve(alias,self.actions,{alias:'start coding'})
        self.assertIsInstance(self.actions.plan(result),actions.Routine)
        self.assertEqual(tuning.resolve('hello',self.actions,{}),'hello')

    def test_refuse_invalid_alias(self):
        for name in ['yes','no','microphone off','hey jarvis','open paint','wake up','sleep']:
            self.assertRaises(ValueError,tuning.alias,name,'date',self.actions)
        self.assertRaises(ValueError,tuning.alias,'unusual','unknown',self.actions)
        self.assertRaises(ValueError,tuning.resolve,'missing',self.actions,{'missing':'open gone'})

    def test_migration(self):
        path=self.home/'voice4.json'
        orig={'active':'A','chats':{'A':[]},'voice4':dict(auto=True,cloud=True,tray=True)}
        path.write_text(json.dumps(orig))
        new=local.Store(self.home,[])
        self.assertFalse(new.data['voice4']['auto'])
        self.assertFalse(new.data['voice4']['cloud'])
        self.assertTrue(new.data['voice4']['review'])
        self.assertEqual(json.loads(path.read_text()),orig)
        self.assertEqual(new.path.name,'workspace41.dat')

    def test_win_storage(self):
        win=MagicMock()
        win.CryptProtectData.return_value=b'opaque'
        win.CryptUnprotectData.return_value=('description',b'{"sample":"private"}')
        with patch.dict(sys.modules,{'win32crypt':win}),patch('privacy.sys.platform','win32'):
            target=self.home/'file.dat'
            privacy.write(target,{'sample':'private'})
            self.assertNotIn(b'private',target.read_bytes())
            self.assertEqual(privacy.read(target),{'sample':'private'})
            win.CryptProtectData.side_effect=OSError()
            self.assertRaises(OSError,privacy.write,target,{'sample':'secret'})
            self.assertEqual(target.read_bytes(),privacy.SIGNATURE+b'opaque')

    def test_logging(self):
        with self.assertLogs('jarvis',level='ERROR') as result:
            privacy.record('ui',ValueError('private message'))
        self.assertNotIn('private',result.output[0])
        self.assertIn('ValueError',result.output[0])

    def test_cloud_confirm(self):
        v=handsfree.Voice.__new__(handsfree.Voice)
        v.a=MagicMock()
        v.a.actions=self.actions
        v.a.key='demo'
        v.cfg={'askcloud':True,'review':True}
        v.confirm=MagicMock()
        v.handle('explain loops')
        v.confirm.assert_called_once()
        v.a.work.assert_not_called()
        v.say=MagicMock()
        v.screen()
        v.a.capture.assert_called_once()
        v.a.submit.assert_not_called()

    def test_installer(self):
        root=Path(__file__).parent
        for f in install.FILES:
            self.assertTrue((root/f).is_file(),f)
            self.assertNotIn(Path(f).suffix,['.json','.dat','.log'])

    def test_monitor_does_not_dispatch(self):
        import speechio,phrases
        v=handsfree.Voice.__new__(handsfree.Voice)
        v.a=MagicMock()
        v.a.busy=False
        v.a.root.grab_current.return_value=None
        v.active=v.ready=v.monitor=True
        v.one=v.waiting=False
        v.audio=speechio.Audio(self.home)
        v.gate=phrases.Gate()
        v.handle=MagicMock()
        v.label=MagicMock()
        v.audio.events.put(('preview',0,(0,'hey jarvis open calculator',True)))
        v.audio.events.put(('heard',0,(0,'hey jarvis open calculator')))
        v.pump()
        self.assertEqual(v.test_text,'hey jarvis open calculator')
        v.handle.assert_not_called()
