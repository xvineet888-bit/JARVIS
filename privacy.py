"""Windows user-bound data protection and low-detail local diagnostics."""
import json,logging,os,sys,tempfile,threading
from logging.handlers import RotatingFileHandler
from pathlib import Path

log=logging.getLogger('jarvis')
log.addHandler(logging.NullHandler())
log.propagate=False
SIGNATURE=b'JV41\0'

def setup(home):
    try:
        home.mkdir(exist_ok=True,parents=True)
        handler=RotatingFileHandler(home/'errors.log',maxBytes=128*1024,backupCount=2,encoding='utf8')
        handler.setFormatter(logging.Formatter('%(asctime)s %(message)s'))
        log.addHandler(handler)
    except OSError:
        pass
    threading.excepthook=lambda args:record('worker',args.exc_value)
    sys.excepthook=lambda kind,exc,tb:record('startup',exc)

def record(area,error):
    # Never interpolate exception text, user data, local paths or request bodies.
    if area not in {'worker','startup','ui','recognition','speaker','request','tray','hotkey','storage'}:
        area='other'
    log.error('%s %s',area,type(error).__name__)

def encode(data):
    raw=json.dumps(data,ensure_ascii=False).encode('utf8')
    if sys.platform=='win32':
        import win32crypt
        return SIGNATURE+win32crypt.CryptProtectData(raw,'Jarvis local settings',None,None,None,1)
    return b'TEST-ONLY\0'+raw

def read(path):
    raw=path.read_bytes()
    if raw.startswith(SIGNATURE):
        import win32crypt
        raw=win32crypt.CryptUnprotectData(raw[len(SIGNATURE):],None,None,None,1)[1]
    elif sys.platform!='win32' and raw.startswith(b'TEST-ONLY\0'):
        raw=raw[10:]
    else:
        raise ValueError('Unexpected local storage format')
    return json.loads(raw.decode('utf8'))

def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    payload=encode(data)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as stream:
        tmp=Path(stream.name)
        stream.write(payload)
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)
