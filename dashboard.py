import os
from collections import Counter
import tkinter as tk
try:
    import psutil as ps
except ImportError:
    ps = None


def leaders():
    totals = Counter()
    for proc in ps.process_iter(['name','memory_info']):
        try:
            name, mem = proc.info['name'], proc.info['memory_info']
            if name and mem:
                totals[name.lower()] += mem.rss
        except (ps.Error, OSError):
            continue
    return totals.most_common(4)


def snapshot():
    if not ps:
        return [], 'Run Start.bat with internet access to install psutil.'
    cpu = ps.cpu_percent(interval=.25)
    ram = ps.virtual_memory()
    drive = ps.disk_usage(os.path.expanduser('~'))
    try:
        bat = ps.sensors_battery()
    except (AttributeError, OSError, ps.Error):
        bat = None
    power = ('Plugged in' if bat.power_plugged else 'On battery') if bat else 'No reading'
    cards = [('CPU',cpu, f'{ps.cpu_count()} logical CPUs'),
             ('RAM',ram.percent,f'{ram.available/2**30:.2f} GiB available'),
             ('BATTERY',bat.percent if bat else None,power),
             ('DISK USED',drive.percent,f'{drive.free/2**30:.1f} GiB free')]
    return cards, leaders()


def render(parent):
    widgets = []
    series={"CPU":[],"RAM":[]}
    for i in range(4):
        parent.columnconfigure(i,weight=1,uniform='tiles')
        tile = tk.Frame(parent,bg='#122338',padx=10,pady=6)
        tile.grid(row=0,column=i,sticky='ew',padx=3)
        top = tk.Label(tile,text='Sampling…',bg='#122338',fg='#eef6ff',font=('Segoe UI',11,'bold'))
        top.pack(anchor='w')
        meter = tk.Canvas(tile,height=21 if i<2 else 4,width=1,bg='#2a4055',highlightthickness=0)
        meter.pack(fill='x',pady=4)
        sub = tk.Label(tile,bg='#122338',fg='#a2b7cf',font=('Segoe UI',9))
        sub.pack(anchor='w')
        widgets.append((top,meter,sub))
    row = tk.Label(parent,text='Reading memory usage…',bg='#08121f',fg='#a2b7cf',
                   justify='left',font=('Segoe UI',10),anchor='w')
    row.grid(row=1,column=0,columnspan=4,sticky='ew',pady=(6,0))
    parent.bind('<Configure>',lambda e:row.config(wraplength=max(300,e.width-10)))
    def update(cards,apps):
        if not cards:
            for top,meter,sub in widgets:
                top.config(text='—')
            row.config(text=apps)
            return
        for (top,meter,sub),(title,pct,detail) in zip(widgets,cards):
            top.config(text=title+'   '+('—' if pct is None else f'{pct:.0f}%'))
            sub.config(text=detail)
            warn = pct is not None and (pct<20 if title=='BATTERY' else pct>=85)
            meter.delete('all')
            color='#ffc473' if warn else '#55efda'
            if title in series:
                points=series[title]
                points.append(pct)
                del points[:-40]
                w=max(2,meter.winfo_width())
                meter.create_line(0,10,w,10,fill='#42627c',dash=(2,5))
                coords=[]
                for j,v in enumerate(points):
                    coords.extend([(40-len(points)+j)*(w-1)/39,20-19*v/100])
                if len(coords)>2:
                    meter.create_line(*coords,fill=color,width=2)
                meter.create_oval(w-5,coords[-1]-2,w,coords[-1]+2,fill=color,outline='')
            else:
                meter.create_rectangle(0,0,meter.winfo_width()*(pct or 0)/100,4,fill=color,outline='')
        row.config(text='Top RAM    '+ '    •    '.join(f'{n[:19]}  {v/2**20:.0f} MiB' for n,v in apps))
    return update
