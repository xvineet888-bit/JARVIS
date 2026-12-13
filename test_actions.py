import tempfile,unittest
from pathlib import Path
from unittest.mock import patch,MagicMock
import actions, main

class Work(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name)
        self.a=actions.Actions(self.home)

    def test_routine(self):
        plan=self.a.plan('Start my coding environment!')
        self.assertEqual([k for k,v in plan],['vs code','xampp','projects'])
        with patch('actions.launch',side_effect=[None,OSError(),None]) as start:
            result=actions.run(plan)
            self.assertEqual(start.call_count,3)
            self.assertIn('Could not open xampp',result)

    def test_persistence(self):
        self.a.save({'meal mate':['folder',str(self.home)]},{'study':['meal mate']})
        a=actions.Actions(self.home)
        with patch.object(actions.os,'startfile',create=True) as launch:
            actions.run(a.plan('start study'))
            launch.assert_called_once_with(str(self.home))
        self.assertEqual(a.plan('Please open meal mate.'),a.plan('start study'))

    def test_reject(self):
        for item in [('app',str(self.home/'script.bat')),('web','file:///x'),('web','https://a@b.com'),('settings','bad')]:
            with self.assertRaises(ValueError):
                actions.launch(item)
        self.assertIsNone(self.a.plan('explain closures'))
        self.assertIsNone(self.a.plan('open unknown'))

    def test_diagnostics(self):
        with patch.object(actions.dashboard,'snapshot',return_value=([('RAM',90,'low'),('CPU',5,'ok'),('DISK USED',60,'ok')],[('editor',1048576)])):
            answer=actions.run(self.a.plan('Why is my laptop slow?'))
            self.assertIn('Memory is tight',answer)
            self.assertIn('editor',answer)

    def test_dispatch(self):
        app=MagicMock()
        app.route.return_value=False
        app.actions=self.a
        app.busy=False
        with patch.object(actions,'choose',return_value=[]):
            main.Desktop.submit(app,'start coding')
            app.work.assert_not_called()
        with patch.object(actions,'launch') as launch:
            main.Desktop.submit(app,'Open VS Code')
            app.work.call_args.args[1]()
            launch.assert_called_once()

    def test_bare_routine(self):
        for phrase in ['coding','Coding!','start coding','coding environment']:
            plan=self.a.plan(phrase)
            self.assertIsInstance(plan,actions.Routine)
            self.assertEqual(plan,self.a.plan('start coding'))
        self.assertIsNone(self.a.plan('coding interview tips'))
        self.a.save({}, {**self.a.routines, 'study':['github']})
        self.assertEqual(self.a.plan('study'),self.a.plan('start study'))
        app=MagicMock()
        app.route.return_value=False
        app.actions=self.a
        app.busy=False
        with patch.object(actions,'choose',return_value=[]) as confirm:
            main.Desktop.submit(app,'coding')
            confirm.assert_called_once()
            app.work.assert_not_called()

    def test_subset(self):
        app=MagicMock()
        app.route.return_value=False
        app.actions=self.a
        app.busy=False
        plan=self.a.plan('coding')
        with patch.object(actions,'choose',return_value=plan[1:2]),patch.object(actions,'launch') as launch:
            main.Desktop.submit(app,'coding')
            app.work.call_args.args[1]()
            launch.assert_called_once_with(self.a.base['xampp'])
        self.assertEqual(len(self.a.plan('coding')),3)

    def test_pair(self):
        self.assertEqual(self.a.plan('open VS Code and XAMPP'),self.a.plan('coding')[:2])
        self.assertIsNone(self.a.plan('open VS Code and unknown'))

    def test_direct_names(self):
        for phrase in ('vs code','VSCode',' Visual   Studio Code! ','vs-code','code'):
            self.assertEqual(self.a.plan(phrase),self.a.plan('open vs code'))
        for name in self.a.base:
            self.assertEqual(self.a.plan(name),self.a.plan('open '+name))
        self.a.save({'meal mate':['folder',str(self.home)]}, self.a.routines)
        self.assertEqual(self.a.plan('Meal Mate'),self.a.plan('open meal mate'))

    def test_direct_pair(self):
        pair=self.a.plan('vs code and xampp')
        self.assertIsInstance(pair,actions.Routine)
        self.assertEqual(pair,self.a.plan('open vs code and xampp'))

    def test_questions(self):
        for phrase in ['How do I use VS Code?', 'vs code extensions','explain code','vs code and unknown','compare github and vs code']:
            self.assertIsNone(self.a.plan(phrase))
