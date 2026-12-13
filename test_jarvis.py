import unittest, tempfile, io, json
from unittest.mock import patch
from pathlib import Path
import main as j

class Tests(unittest.TestCase):
    def test_voice(self):
        self.assertEqual(j.wake_command("Hey, Jarvis, open calculator"),"open calculator")
        self.assertFalse(j.wake_command("open calculator"))

    def test_commands(self):
        with patch.object(j.os,"startfile",create=True) as start:
            j.command("search a & b",False,[])
            start.assert_called_once_with("https://www.google.com/search?q=a+%26+b")
            j.command("open YouTube",False,[])
            start.assert_called_with("https://www.youtube.com")
        with patch.object(j.subprocess,"Popen") as pop:
            j.command("open something else",True,[])
            pop.assert_not_called()
            j.command("open calculator",False,[])
            pop.assert_called_once_with([str(j.WIN/"calc.exe")])

    def test_ai(self):
        with patch.object(j,"urlopen") as api:
            self.assertIn("Local AI",j.command("Explain CSS",False,[]))
            api.assert_not_called()
            api.return_value=io.BytesIO(b'{"message":{"content":"Example"}}')
            self.assertEqual(j.command("Explain CSS",True,[["hi","hello"]]),"Example")
            self.assertEqual(json.loads(api.call_args.args[0].data)["messages"][-2]["content"],"hello")

    def test_history(self):
        with tempfile.TemporaryDirectory() as d, patch.object(j,"LOG",Path(d)/"chat.json"):
            self.assertEqual(j.load(),[])
            j.LOG.write_text(json.dumps([["q","a"]]*110))
            self.assertEqual(len(j.load()),100)
            j.LOG.write_text("invalid")
            self.assertRaises(ValueError,j.load)



class Upgrade(unittest.TestCase):
    def test_cloud_privacy(self):
        with patch.object(j.cloud,'urlopen') as api:
            j.command('time',False,[], 'demo')
            api.assert_not_called()
            api.return_value=io.BytesIO(b'{"candidates":[{"content":{"parts":[{"text":"OK"}]}}]}')
            self.assertEqual(j.command('explain React',False,[['private','history']], 'demo'),'OK')
            req=api.call_args.args[0]
            self.assertNotIn('demo',req.full_url)
            self.assertEqual(json.loads(req.data),{'contents':[{'role':'user','parts':[{'text':'explain React'}]}]})

    def test_cloud_failure(self):
        with patch.object(j.cloud,'urlopen',side_effect=j.HTTPError('url',429,'quota',{},None)):
            with self.assertRaisesRegex(j.cloud.CloudError,'429'):
                j.cloud.ask('hello','demo')

    def test_battery(self):
        from types import SimpleNamespace
        with patch.object(j.dashboard.ps,'sensors_battery',return_value=SimpleNamespace(percent=76,power_plugged=True)):
            cards,apps=j.dashboard.snapshot()
            self.assertEqual(cards[2],('BATTERY',76,'Plugged in'))
            self.assertLessEqual(len(apps),4)

if __name__=="__main__":
    unittest.main()
