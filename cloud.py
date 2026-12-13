import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError

class CloudError(Exception):
    pass

def ask(prompt,key,context=(),attachment=None,emit=None):
    turns=[]
    for q,a in context[-10:]:
        turns.extend([{'role':'user','parts':[{'text':q[:3000]}]},
                      {'role':'model','parts':[{'text':a[:6000]}]}])
    parts=[{'text':prompt}]
    if attachment:
        parts.append(attachment)
    turns.append({'role':'user','parts':parts})
    payload={'contents':turns}
    base='https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:'
    def fetch(stream):
        url=base+('streamGenerateContent?alt=sse' if stream else 'generateContent')
        req=Request(url,json.dumps(payload).encode(),{'Content-Type':'application/json'})
        req.add_unredirected_header('x-goog-api-key',key)
        return urlopen(req,timeout=60)
    def packets(response):
        for line in response:
            if line.startswith(b'data:'):
                yield json.loads(line[5:].strip())
    try:
        stream=bool(emit)
        try:
            response=fetch(stream)
        except HTTPError as e:
            if not stream or e.code not in (404,405):
                raise
            stream=False
            response=fetch(False)
        out=[]
        with response:
            for data in packets(response) if stream else [json.load(response)]:
                if 'error' in data:
                    raise CloudError('Gemini stream interrupted. Please retry.')
                for candidate in data.get('candidates',[])[:1]:
                    for part in candidate.get('content',{}).get('parts',[]):
                        if part.get('text') and not part.get('thought'):
                            out.append(part['text'])
                            if emit:
                                emit(part['text'])
        result=''.join(out)
        if not result.strip():
            raise ValueError()
        return result
    except HTTPError as exc:
        hint = {400:'Check the key and prompt.',401:'Check your key.',403:'Check project permissions.',
                404:'Model unavailable.',429:'Quota or rate limit reached. Try later.',
                503:'Service busy. Retry later.'}
        raise CloudError(f'Gemini HTTP {exc.code}. '+hint.get(exc.code,'Try again later.')) from None
    except OSError:
        raise CloudError('Cannot reach Gemini. Check your connection and retry.') from None
    except (KeyError,ValueError,IndexError,TypeError,AttributeError):
        raise CloudError('Gemini returned no usable text. Try rephrasing.') from None
