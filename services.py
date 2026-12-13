"""Explicit local tools and on-demand public feeds."""
import json,os,re,time
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urlencode,urlsplit
from xml.etree import ElementTree
from difflib import SequenceMatcher

FEEDS={'world':'world','technology':'technology','business':'business','science':'science_and_environment','india':'world/asia/india'}

def read(url):
    with urlopen(Request(url,headers={'User-Agent':'JarvisDesktop/3.0'}),timeout=12) as response:
        content=response.read(1500001)
    if len(content)>1500000:
        raise ValueError('Response too large')
    return content

def weather(city):
    search='https://geocoding-api.open-meteo.com/v1/search?'+urlencode(dict(name=city,count=1))
    data=json.loads(read(search))
    if not data.get('results'):
        return 'No weather station found. Try a nearby city.'
    p=data['results'][0]
    fields='temperature_2m,apparent_temperature,relative_humidity_2m,wind_speed_10m,weather_code'
    url='https://api.open-meteo.com/v1/forecast?'+urlencode(dict(latitude=p['latitude'],longitude=p['longitude'],current=fields,timezone='auto'))
    c=json.loads(read(url))['current']
    sky=next((v for k,v in [(0,'Clear'),(2,'Partly cloudy'),(3,'Overcast'),(48,'Fog'),(57,'Drizzle'),(67,'Rain'),(77,'Snow'),(82,'Showers'),(86,'Snow showers'),(99,'Thunderstorms')] if c['weather_code']<=k),'')
    return (f"## {p['name']}, {p.get('country','')}\n**{c['temperature_2m']} °C** · {sky} · Feels like {c['apparent_temperature']} °C\n"
            f"Humidity {c['relative_humidity_2m']}% · Wind {c['wind_speed_10m']} km/h\n"
            f"{c['time'].replace('T',' ')} local time · Open-Meteo · GeoNames")

def news(topic):
    content=read('https://feeds.bbci.co.uk/news/'+FEEDS[topic]+'/rss.xml')
    if b'<!DOCTYPE' in content.upper():
        raise ValueError('Unsupported feed')
    rows=[]
    for entry in ElementTree.fromstring(content).findall('./channel/item'):
        title=entry.findtext('title','')
        link=entry.findtext('link','')
        u=urlsplit(link)
        if title and u.scheme=='https' and u.hostname in ('www.bbc.com','www.bbc.co.uk','bbc.com','bbc.co.uk'):
            rows.append((title,link))
    if not rows:
        raise ValueError('Empty feed')
    return rows[:8]

def intent(words):
    text=words.strip()
    text=re.sub(r'^(?:(?:hey[, ]+)?jarvis[, ]+)?(?:(?:could|can|would|will) you )?(?:please )?', '',text,flags=re.I)
    text=re.sub(r' (?:for me|please)[.?!]*$','',text,flags=re.I)
    q=text.rstrip('.?!').strip().lower()
    if q=='open my coding setup':
        return 'coding'
    if re.match(r'^(open|start|launch|run|pull up|bring up|take me to)\s+',q):
        return re.sub(r'^(run|pull up|bring up|take me to)\s+','open ',q)
    if q.startswith('remind me '):
        return text
    aliases={'turn up the volume':'volume up','turn the volume up':'volume up',
             'turn down the volume':'volume down','turn the volume down':'volume down',
             'mute my laptop':'mute','start a focus session':'focus','start pomodoro':'focus',
             'start a pomodoro':'focus','show my tasks':'tasks','what are my tasks':'tasks',
             'how is my laptop doing':'system report','check my system':'system report',
             'open my coding setup':'coding','get me ready to code':'coding','show my reminders':'reminders',
             'what is on the news':'news','latest news':'news','show my notes':'my notes'}
    m=re.fullmatch(r"(?:what(?:'s| is) (?:the )?|check (?:the )?|get (?:the )?)?weather (?:in |for )?(.+)",q)
    if m:
        return 'weather '+m[1]
    return aliases.get(q,words)

def ranked(query,items):
    key=lambda s:re.sub(r'[^a-z0-9]','',s.casefold())
    q=key(query)
    if not q:
        return []
    ranked=[]
    for item in items:
        target=key(item)
        score=1 if target==q else .95 if target.startswith(q) else .9 if q in target else SequenceMatcher(None,q,target).ratio()
        if score>=.66:
            ranked.append((-score,item))
    return [n for _,n in sorted(ranked)[:25]]

def files(folder,query):
    output=[]
    start=time.monotonic()
    for path,dirs,names in os.walk(folder,followlinks=False):
        dirs[:]=[n for n in dirs if not n.startswith('.') and n.lower() not in ('node_modules','venv','__pycache__','windows','appdata') and not os.path.islink(os.path.join(path,n)) and not getattr(os.path,'isjunction',os.path.islink)(os.path.join(path,n))]
        for n in names:
            if query.casefold() in n.casefold():
                output.append(str(Path(path)/n))
                if len(output)==150:
                    return output,True
        if time.monotonic()-start>12:
            return output,True
    return output,False

def clip(text,action):
    if action=='Trim lines':
        return '\n'.join(line.strip() for line in text.strip().splitlines())
    if action=='Unique lines':
        return '\n'.join(dict.fromkeys(text.splitlines()))
    return {'UPPERCASE':str.upper,'lowercase':str.lower,'Title case':str.title}[action](text)
