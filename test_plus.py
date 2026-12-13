import unittest, io, tempfile, json, sys
from pathlib import Path
from unittest.mock import patch, MagicMock
import cloud, extras

class Plus(unittest.TestCase):
    def test_stream(self):
        chunks=[]
        data=b''.join(b'data: '+json.dumps({'candidates':[{'content':{'parts':[{'text':x}]}}]}).encode()+b'\n\n' for x in ('first',' second'))
        with patch.object(cloud,'urlopen',return_value=io.BytesIO(data)) as web:
            result=cloud.ask('next','demo',[(str(i),'reply') for i in range(14)],{'text':'file'},chunks.append)
            self.assertEqual(result,'first second')
            self.assertEqual(chunks,['first',' second'])
            turns=json.loads(web.call_args.args[0].data)['contents']
            self.assertEqual(len(turns),21)
            self.assertEqual(turns[0]['parts'][0]['text'],'4')
            self.assertEqual(turns[-1]['parts'][1]['text'],'file')

    def test_upload(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'source.py'
            p.write_text('print(1)')
            self.assertIn('print(1)',extras.attachment(p)['text'])
            p.write_bytes(b'a'*131073)
            self.assertRaises(ValueError,extras.attachment,p)
            p=p.with_suffix('.pdf')
            p.write_bytes(b'%PDF')
            self.assertEqual(extras.attachment(p)['inline_data']['mime_type'],'application/pdf')

    def test_key(self):
        vault=MagicMock()
        with patch.dict(sys.modules,win32cred=vault):
            extras.credential('save','sample')
            vault.CredRead.return_value=vault.CredWrite.call_args.args[0]
            self.assertEqual(extras.credential('read'),'sample')
            extras.credential('delete')
            vault.CredDelete.assert_called_once()

    def test_copy(self):
        box=MagicMock()
        with patch.object(extras.tk,'Button') as button:
            extras.markdown(box,'## Heading\n**Test**\n```js\nlet x=1;\n```')
            button.return_value.config.call_args.kwargs['command']()
            box.clipboard_append.assert_called_once_with('let x=1;')
            box.insert.assert_any_call('end','Heading\n','title')
