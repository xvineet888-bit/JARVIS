import unittest
from unittest.mock import MagicMock
from cinema import Layout,Cinema

class CinemaTests(unittest.TestCase):
    def test_sizes(self):
        for w,h in [(940,580),(1366,678),(1920,1000)]:
            for page in ('home','chat','tools','system'):
                v=Layout(w,h,page)
                for key,(x,y,r,b) in v.hits.items():
                    self.assertTrue(0<=x<r<=w and 0<=y<b<=h,(page,key,x,y,r,b))
    def test_controls(self):
        c=Cinema.__new__(Cinema)
        a=c.a=MagicMock()
        a.busy=False
        a.guard.side_effect=lambda f:f()
        a.hands.active=False
        c.activate('mic')
        a.hands.enable.assert_called_once()
        a.hands.active=True
        c.activate('mic')
        a.hands.disable.assert_called_once()
        c.activate('coding')
        a.submit.assert_called_once_with('start coding')
        for name in ('capture','focus','reminders'):
            c.activate(name)
            getattr(a,name).assert_called_once()
    def test_cinema_panels(self):
        from panels import banner,option_image
        for title in ['Focus session','Reminders','Coding','Analyze screen']:
            self.assertEqual(banner(title,760).size,(760,106))
        self.assertNotEqual(option_image(740,'VS Code').tobytes(),option_image(740,'VS Code',True).tobytes())
    def test_no_dashboard_redirect(self):
        for page in ['system','tools']:
            hits=Layout(960,600,page).hits
            self.assertNotIn('classic',hits)
            self.assertLess(hits['settings'][3],80)
            self.assertLess(hits['tools'][3],80)
    def test_only_selected_apps(self):
        from unittest.mock import patch
        import actions
        plan=[('vs code',('app','Code.exe')),('xampp',('app','xampp.exe')),('projects',None)]
        with patch.object(actions,'picker',return_value=('Open selected',[0,2])):
            self.assertEqual(actions.choose(None,plan),plan[:1])
        with patch.object(actions,'picker',return_value=(None,[])):
            self.assertFalse(actions.choose(None,plan))
    def test_live_chart(self):
        sample=([('CPU',27,'4 cores')],[('Code',2048)],{'CPU':(12,80,27)})
        self.assertEqual(Layout(980,630,'system',metrics=sample).image.size,(980,630))
