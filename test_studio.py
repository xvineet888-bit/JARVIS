import tempfile,unittest,json
from pathlib import Path
from unittest.mock import MagicMock,patch
from PIL import Image
import local,main,services,studio,windows

class StudioTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path=Path(d.name)

    def test_copy_legacy(self):
        old=self.path/'workbench.json'
        state=dict(chats={'Prep':[['a','b']]},active='Prep',notes=['test'],projects={},name='Example',reminders=[],suggest=True)
        old.write_text(json.dumps(state))
        s=local.Store(self.path,[])
        self.assertEqual(s.data,state)
        s.data['notes'].append('new')
        s.save()
        self.assertEqual(json.loads(old.read_text()),state)
        self.assertEqual(local.Store(self.path,[]).data['notes'],['test','new'])

    def test_phrases(self):
        for text,expected in [('Could you please open VS Code for me?','open vs code'),('turn the volume down','volume down'),
                              ('Jarvis, launch XAMPP','launch xampp'),('What is the weather in Delhi?','weather delhi'),
                              ('Can you remind me to stretch in 5 minutes','remind me to stretch in 5 minutes'),
                              ('How do I open VS Code?','How do I open VS Code?'),('show my tasks','tasks')]:
            self.assertEqual(services.intent(text),expected)

    def test_files(self):
        for name in ('docs','node_modules','.git'):
            (self.path/name).mkdir()
            (self.path/name/'Code.py').touch()
        self.assertEqual(services.files(self.path,'CODE'),([str(self.path/'docs/Code.py')],False))

    def test_similar(self):
        self.assertEqual(services.ranked('firefx',['Firefox','Explorer']),['Firefox'])
        self.assertEqual(services.ranked('',['Firefox']),[])

    def test_clip(self):
        self.assertEqual(services.clip('a\na\nb','Unique lines'),'a\nb')
        self.assertEqual(services.clip('  test  ','Trim lines'),'test')

    def test_weather(self):
        data=[{'results':[dict(latitude=1,longitude=2,name='Delhi',country='India')]},
              {'current':dict(time='2026-12-13T10:00',temperature_2m=20,relative_humidity_2m=65,apparent_temperature=21,wind_speed_10m=12,weather_code=0)}]
        with patch('services.read',side_effect=[json.dumps(o) for o in data]):
            self.assertIn('20 °C',services.weather('Delhi'))

    def test_news(self):
        with patch('services.read',return_value=b'<rss><channel><item><title>Good</title><link>https://www.bbc.com/example</link></item><item><title>Offsite</title><link>https://other.example/</link></item></channel></rss>'):
            self.assertEqual(services.news('world'),[('Good','https://www.bbc.com/example')])

    def test_icon(self):
        with Image.open(windows.ICON) as image:
            self.assertIn((32,32),image.ico.sizes())

    def test_task(self):
        app=main.Desktop.__new__(main.Desktop)
        app.store=local.Store(self.path,[])
        app.data=app.store.data
        app.data['tasks']=[]
        app.show=MagicMock()
        self.assertTrue(app.studio_route('add task Study React'))
        self.assertEqual(local.Store(self.path,[]).data['tasks'],[['Study React',False]])

    def test_focus(self):
        app=studio.Studio()
        app.timer=None
        with patch('studio.sd.askinteger',return_value=25),patch('studio.time.time',return_value=0):
            app.focus()
            self.assertEqual(app.timer,('Focus',1500))
        with patch('studio.mb.askyesno',return_value=True):
            app.clock=MagicMock()
            app.focus()
            self.assertIsNone(app.timer)

    def test_optional_profile(self):
        with patch('main.ask',return_value='ok') as model:
            main.command('Explain HTML',True,[],profile='Brief. ')
            model.assert_called_once_with('Brief. Explain HTML',[])
        with patch('main.ask') as model:
            main.command('date',True,[],profile='Brief. ')
            model.assert_not_called()
