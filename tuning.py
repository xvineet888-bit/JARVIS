import math,re
from array import array
import actions

def db(block):
    # Use a decimated set of signed 16-bit samples. No audio leaves this call.
    samples=array('h',block)[::8]
    if not any(samples):
        return -96
    return max(-96,round(10*math.log10(max(1,sum(x*x for x in samples)/len(samples))/1073741824)))

def threshold(levels):
    if len(levels)<12:
        raise ValueError('No steady input. Check the selected microphone.')
    floor=sorted(levels)[int(len(levels)*.8)]
    if floor<=-90:
        raise ValueError('Microphone appears silent. Check mute and Windows access.')
    if floor>-26:
        raise ValueError('The room is too loud. Try a quieter space.')
    return min(-30,max(-70,floor+7))

def targets(manager):
    choices={s:s for s in ('time','date','system report','battery','weather','read my tasks','news','volume up','volume down','play pause')}
    choices.update({'open '+n:'open '+n for n in (manager.base|manager.custom)})
    choices.update({'start '+n:'start '+n for n in manager.routines})
    return choices

def alias(text,target,manager):
    import phrases
    name=phrases.parse(text)
    reserved=phrases.STOP|phrases.RESUME|phrases.YES|phrases.NO|phrases.SLEEP|phrases.MUTE
    if not 2<=len(name)<=60 or name in reserved or re.match(phrases.WAKE,name):
        raise ValueError('Choose a phrase without a wake word or voice control.')
    if manager.plan(name) is not None or name in targets(manager) or name.startswith(('remind me','project ','remember ','add task ','search ','play ','weather ')):
        raise ValueError('That phrase already has a built-in action.')
    if target not in targets(manager):
        raise ValueError('Select an available action.')
    return name

def resolve(q,manager,aliases):
    if q not in aliases:
        return q
    result=aliases[q]
    if result not in targets(manager):
        raise ValueError('That shortcut is no longer available.')
    return result
