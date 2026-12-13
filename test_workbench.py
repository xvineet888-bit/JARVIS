import unittest,tempfile,os
from datetime import datetime
from pathlib import Path
from unittest.mock import patch, MagicMock
import local,workbench,main

class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base=Path(temp.name)

    def test_history(self):
        a=local.Store(self.base,[['old','answer']])
        a.chat('New','Prep').append(['new','answer'])
        a.chat('Rename','Interview')
        self.assertEqual(a.chat('Switch','General'),[['old','answer']])
        a.chat('Delete')
        b=local.Store(self.base,[])
        self.assertEqual(b.data['chats'],{'Interview':[['new','answer']]})
        self.assertRaises(ValueError,b.chat,'New','Interview')
        b.chat('Delete')
        self.assertEqual(b.data['chats'],{'General':[]})

    def test_clock(self):
        now=datetime(2026,12,13,20)
        for phrase,day,hour in [('to learn React at 7 PM',14,19),('at 9 PM to learn React',13,21),
                                ('to learn React tomorrow at 12 AM',14,0),('in 2 hours to learn React',13,22)]:
            t,name=local.reminder('remind me '+phrase,now)
            self.assertEqual(datetime.fromtimestamp(t),datetime(2026,12,day,hour))
            self.assertEqual(name,'learn React')
        for phrase in ['eat at 25:30','run at 0 PM','run in 0 minutes','lunch']:
            self.assertRaises(ValueError,local.reminder,phrase,now)

    def test_undo(self):
        p=self.base/'a.pdf'
        p.write_bytes(b'abc')
        (self.base/'leave.exe').touch()
        rows=local.preview(self.base)
        self.assertEqual(len(rows),1)
        moved,errors=local.move(rows)
        self.assertFalse(errors)
        self.assertFalse(p.exists())
        self.assertTrue((self.base/'Documents/a.pdf').exists())
        local.move(moved,True)
        self.assertEqual(p.read_bytes(),b'abc')

    def test_conflicts(self):
        p=self.base/'b.txt'
        p.touch()
        rows=local.preview(self.base)
        p.write_text('changed')
        self.assertEqual(local.move(rows)[1],['b.txt'])
        rows=local.preview(self.base)
        dest=self.base/'Documents/b.txt'
        dest.parent.mkdir()
        dest.write_text('other')
        self.assertEqual(local.move(rows)[1],['b.txt'])
        self.assertEqual(dest.read_text(),'other')
        self.assertEqual(local.preview(self.base),[])

    def test_undo_collision(self):
        p=self.base/'a.png'
        p.write_text('first')
        moved,_=local.move(local.preview(self.base))
        p.write_text('second')
        self.assertEqual(local.move(moved,True)[1],['a.png'])
        self.assertEqual(p.read_text(),'second')

    def test_project(self):
        code=self.base/'Code.exe'
        code.touch()
        with patch.object(local.subprocess,'Popen') as start:
            local.project(code,self.base)
            start.assert_called_once_with([str(code),'--new-window',str(self.base)])
            self.assertRaises(ValueError,local.project,self.base/'other.exe',self.base)

    def test_discovery(self):
        d=self.base/'Microsoft/Windows/Start Menu/Programs'
        d.mkdir(parents=True)
        (d/'Editor.lnk').touch()
        (d/'Uninstall Editor.lnk').touch()
        with patch.dict(os.environ,{'APPDATA':str(self.base),'ProgramData':''}):
            self.assertEqual(local.apps(),{'editor':str(d/'Editor.lnk')})

    def test_private(self):
        app=main.Desktop.__new__(main.Desktop)
        app.store=local.Store(self.base,[])
        app.data=app.store.data
        app.show=MagicMock()
        app.busy=False
        app.generation=0
        app.hint=app.state=MagicMock()
        app.work=MagicMock()
        app.submit('remember I prefer Python')
        app.submit('remind me in 15 minutes to rest')
        app.work.assert_not_called()
        d=local.Store(self.base,[]).data
        self.assertEqual(d['notes'],['I prefer Python'])
        self.assertEqual(d['reminders'][0][1],'rest')

    def test_complete(self):
        app=main.Desktop.__new__(main.Desktop)
        app.entry=MagicMock()
        app.entry.get.return_value='open vs'
        app.hint=MagicMock()
        app.actions=main.actions.Actions(self.base)
        app.installed={}
        app.data=local.Store(self.base,[]).data
        app.complete(None)
        app.entry.insert.assert_called_once_with(0,'open vs code')

    def test_media(self):
        with patch.object(local.ctypes,'windll',create=True) as dll:
            local.media('mute')
            self.assertEqual(dll.user32.keybd_event.call_count,2)
