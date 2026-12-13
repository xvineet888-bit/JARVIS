"""Render the same geometric status mark used in the app at Windows icon sizes."""
from PIL import Image,ImageDraw
img=Image.new('RGBA',(256,256))
d=ImageDraw.Draw(img)
d.rounded_rectangle((1,1,254,254),57,fill='#0d1b2d')
d.arc((33,33,223,223),-55,251,fill='#55efda',width=13)
d.arc((57,57,199,199),50,351,fill='#5399fa',width=9)
d.line([(148,87),(148,148)],fill='white',width=20)
d.arc((93,120,158,180),0,180,fill='white',width=20)
d.ellipse((151,27,178,54),fill='#55efda')
img.save('jarvis.ico',sizes=[(x,x) for x in (16,24,32,48,64,128,256)])
