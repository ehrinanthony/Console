"""Generate the static, illustrative Tape artwork for REAPER gfx. Windows fonts."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
import math,random
@lru_cache(None)
def ft(name,n):return ImageFont.truetype('C:/Windows/Fonts/'+name+'.ttf',n)
from math import sin,cos,pi
from PIL import ImageColor
U=4
gold='#ffda51';light='#e3e4e4';soft='#bfc3c4';black='#08090a';rust='#f18b50';blue='#8cd4eb'
def v(x):return round(x*U)
def box(x,y,w,h,c):
 d.rectangle((v(x),v(y),v(x+w)-1,v(y+h)-1),fill=c)
def cir(x,y,r,c):
 d.ellipse((v(x-r),v(y-r),v(x+r),v(y+r)),fill=c)
def ln(x,y,a,b,c,w=1):
 d.line((v(x),v(y),v(a),v(b)),fill=c,width=max(1,v(w)))
def txt(x,y,t,n=12,c=light,f='seguisb',a='mm'):
 d.text((v(x),v(y-.6)),t,fill=c,font=ft(f,v(n)),anchor=a)
def mix(c,e,k):
 return tuple(round(i*(1-k)+j*k) for i,j in zip(ImageColor.getrgb(c),ImageColor.getrgb(e)))
def grad(x,y,w,h,c,e):
 for i in range(v(h)):
  d.line((v(x),v(y)+i,v(x+w)-1,v(y)+i),fill=mix(c,e,i/v(h)))
def key(x,y,w,t,on=False,h=26):
 box(x,y,w,h,black);grad(x+1.5,y+1.5,w-3,h-3,'#414244','#131415')
 box(x+2,y+2,w-4,.8,'#717275')
 txt(x+w/2,y+h/2,t,11.5 if len(t)>6 else 12.5,gold if on else soft,'segoeuib')
def line(y):
 box(1,y,162,3,black);box(2,y+3,160,.8,'#62686a')
def vu(y):
 box(6,y,152,87,black);grad(9,y+3,146,81,'#ad7538','#ffdd9d')
 def pt(a,r):return 82+sin(a)*r,y+92-cos(a)*r
 for i in range(101):
  a=-.86+i*.0172
  ln(*pt(a,72),*pt(a+.018,72),'#4b2d19' if i<72 else '#bf3621',1 if i<72 else 3)
 for i in range(41):
  a=-.86+1.72*i/40
  ln(*pt(a,72),*pt(a,63 if i%5==0 else 68),'#271b14' if i<29 else '#b72f1a',.9)
 for a,t in [(-.8,'20'),(-.55,'10'),(-.32,'7'),(-.11,'5'),(.10,'3'),(.31,'1'),(.46,'0'),(.67,'+2'),(.82,'+3')]:
  txt(*pt(a,80),t,9,'#9e2519' if a>=.46 else '#241a14','segoeuib')
 txt(82,y+53,'VU',15,'#362415','segoeuib')
 ln(85,y+83,*pt(.19,79),'#281915',1.6)
 box(60,y+79,44,5,'#31271e')
def reel(x,y,a):
 cir(x,y+2,34,black)
 for r,c in [(33,'#bebfbc'),(32,'#494d50'),(31,'#a7aaaa'),(30,'#c8c9c4'),(28.5,'#9c9f9f')]:cir(x,y,r,c)
 for j in range(120):
  b=j*pi/60
  ln(x+10*cos(b),y+10*sin(b),x+28*cos(b),y+28*sin(b),mix('#777a7d','#ecebe5',.5+.5*cos(2*b+1)),1.7)
 for j in range(3):
  b=a+j*2*pi/3
  X=x+19*cos(b);Y=y+19*sin(b)
  cir(X,Y+.6,8.6,'#e7ebea');cir(X,Y,8.1,'#1d1816');cir(X,Y,6.6,'#37281e')
 cir(x,y,10,black);cir(x,y,8,'#55595a');cir(x,y,5,'#171719');cir(x,y,2,'#a7aaae')
def transport(y):
 for i in range(5):
  x=21+i*31
  key(x-14.5,y,28,'',False,29)
  c=['#c7cacf','#c7cacf','#7ff3a3','#c7cacf','#ff6757'][i]
  if i==4:cir(x,y+14.5,5,c)
  elif i==1:box(x-4.5,y+10,9,9,c)
  else:
   for off in ([-4,3] if i!=2 else [0]):
    z=-1 if i==0 else 1
    w=3.2 if i!=2 else 5
    d.polygon([(v(x+off-w*z),v(y+9)),(v(x+off+w*z),v(y+14.5)),(v(x+off-w*z),v(y+20))],fill=c)
def deck(y):
 grad(2,y,160,115,'#3f4448','#101113')
 for x in [13,151]:
  ln(x,y+46,x,y+85,'#c59664',1.8);ln(x,y+85,82,y+100,'#c59664',1.8)
  for r,c in [(6,black),(5,'#a5a7a6'),(3,'#222527'),(1,'#eeeeee')]:cir(x,y+85,r,c)
 reel(44,y+41,-1.3);reel(120,y+41,-.52)
 for x in [34,130]:
  cir(x,y+89,5,black);cir(x,y+89,3.7,'#767c7f');cir(x,y+89,1.6,black)
 grad(45,y+80,74,26,'#777a7b','#282a2a');box(49,y+84,66,17,'#101213')
 txt(82,y+93,'02:14.6',12,gold,'consolab')
 for x in (7,157):
  for b in (6,109):
   cir(x,y+b,2.3,black);cir(x,y+b,1.6,'#777');ln(x-1,y+b,x+1,y+b,black,.7)
def curve(y):
 box(6,y,152,96,'#0a0e10')
 for i in range(7):box(13+23*i,y+7,.6,66,'#364246')
 for k in range(5):box(13,y+7+16*k,139,.7,'#647276' if k==2 else '#354045')
 for i,t in enumerate(['30','100','1k','10k']):
  txt([18,46,99,143][i],y+84,t,10,soft,'consolab')
 for i in range(138):
  def h(j):return y+39+22*math.exp(-j/7)-14*math.exp(-((j-20)/11)**2)+29*(j/138)**10
  ln(i+13,h(i),i+14,h(i+1),'#7edfc8',1.7)
def timeline(y):
 box(6,y,152,82,'#0b0e10')
 rng=random.Random(777)
 for i in range(71):
  h=(2+rng.random()*17)*(.55+.45*cos(i*.37)**2)
  x=12+i*2
  box(x,y+39-h,1.4,2*h,'#72d5c2' if i<27 else '#536368')
  if i%7==0:box(x,y+5,1,6,'#98a3a6')
 box(65,y+7,1,55,gold)
 for x,t in [(27,'02:10'),(82,'02:16'),(137,'02:22')]:txt(x,y+70,t,10,soft,'consolab')
def pages(active):
 box(1,269,162,44,'#0c0e10')
 for j in range(4):
  x=23.5+39*j;y=290
  key(x-18,273,36,'',False,35)
  c=gold if active==j else '#c2c7cb'
  if j==0:
   for a,b in [(-8,-4),(0,4),(8,-1)]:
    ln(x+a,y-9,x+a,y+9,c,1.8)
    box(x+a-3.3,y+b-3.6,6.6,7.2,'#202225')
    box(x+a-3.3,y+b-2.3,6.6,4.6,c)
  if j==1:
   for i in range(45):
    a=pi*(1+i/44);b=pi*(1+(i+1)/44)
    ln(x+10*cos(a),y+4+10*sin(a),x+10*cos(b),y+4+10*sin(b),c,2.3)
   for a in [pi*1.2,pi*1.5,pi*1.8]:
    ln(x+8*cos(a),y+4+8*sin(a),x+10*cos(a),y+4+10*sin(a),c,1.9)
   cir(x,y+4,2.6,c);ln(x,y+4,x+4.3,y-3.3,c,2.2)
  if j==2:
   d.polygon([(v(x-8),v(y-8)),(v(x+3),v(y)),(v(x-8),v(y+8))],fill=c)
   box(x+5,y-7,3,14,c)
  if j==3:
   for a in [-7,0,7]:
    for b in [-7,0,7]:box(x+a-2.5,y+b-2.5,5,5,c)
  if active==j:box(x-15,306,30,1.7,gold)
def cap(x,y,r,col):
 cir(x+1,y+2,r+1,black);cir(x,y,r,'#88898a');cir(x,y+.6,r-.8,'#17191a')
 for j in range(v(2*r)):
  dy=j/U-r; dx=max(0,(r-.9)**2-dy**2)**.5
  if dx:ln(x-dx,y+dy,x+dx,y+dy,mix('#73787c','#0e1012',j/v(2*r)),.4)
 cir(x,y,.83*r,'#151618');cir(x,y,.80*r,col)
 for j in range(v(1.55*r)):
  dy=j/U-.775*r;dx=max(0,(r*.775)**2-dy**2)**.5
  ln(x-dx,y+dy,x+dx,y+dy,mix(col,'#151518',j/v(1.55*r)*.70),.4)

# Logical coordinates. Bake at 2x so one sheet fits the REAPER bitmap limit.
def canvas(h):
 global im,d
 im=Image.new('RGBA',(v(164),v(h)))
 d=ImageDraw.Draw(im)

def rr(x,y,w,h,r,c):
 d.rounded_rectangle((v(x),v(y),v(x+w),v(y+h)),radius=v(r),fill=c)
def screw(x,y):
 cir(x,y,2,black);cir(x,y,1.45,'#898b88');ln(x-.9,y-.65,x+1,y+.7,black,.6)
def silver(y):
 grad(2,y,160,115,'#e7e6df','#8b8f8e')
 for j in range(0,115,2):box(4,y+j,156,.3,'#a8acaa')
 for x in [2,156]:
  box(x,y,6,115,'#512b20');box(x+1,y,2,115,'#aa6146')
 for x in [43,121]:
  for r,c in [(32,black),(30,'#6a6d6b'),(29,'#25272a'),(26,'#0a0b0c'),(24,'#453027'),(22,'#211a18')]:cir(x,y+39,r,c)
  for j in range(6):
   a=pi*j/3+.35
   ln(x,y+39,x+26*cos(a),y+39+26*sin(a),'#0d0f11',7)
   ln(x,y+39,x+26*cos(a),y+39+26*sin(a),'#42484a',4)
  for r,c in [(12,'#161719'),(10,'#f4efe6'),(8,'#888886'),(6,'#333537'),(2,'#bdbcba')]:cir(x,y+39,r,c)
 for x in [17,147]:
  ln(x,y+54,x,y+87,'#532e18',1.5);ln(x,y+87,82,y+98,'#532e18',1.6)
  for r,c in [(6,'#292929'),(5,'#ebebe5'),(3,'#3d464a')]:cir(x,y+87,r,c)
 rr(31,y+76,102,32,3,'#17191c')
 grad(33,y+78,98,26,'#45494c','#1a1b1d')
 for x in [41,123]:
  cir(x,y+91,7,black);cir(x,y+91,4,'#acb0b1');cir(x,y+91,2,'#3b4145')
 for x in [12,152]:screw(x,y+5);screw(x,y+109)
def shell(x,y,w,c):
 k=w/120
 def B(a,b,h,l,col):box(x+k*a,y+k*b,h*k,l*k,col)
 def C(a,b,r,col):cir(x+a*k,y+b*k,r*k,col)
 rr(x,y,w,74*k,4*k,'#111214');rr(x+k,y+k,w-2*k,72*k,3*k,'#4e5255')
 rr(x+3*k,y+3*k,w-6*k,68*k,2*k,'#212327')
 B(8,7,104,45,'#e4dcbd');B(8,18,104,5,c);B(8,24,104,1,c)
 B(13,10,8,6,'#262727');B(27,14,76,.75,'#5b5041')
 rr(x+16*k,y+26*k,88*k,23*k,10*k,'#141417')
 B(44,30,32,15,'#676f6d')
 for a in [29,91]:
  C(a,37.5,10,'#393c40');C(a,37.5,8,'#ebe4d1');C(a,37.5,5,'#18181b')
  for j in range(6):
   b=pi*j/3
   C(a+4.6*cos(b),37.5+4.6*sin(b),1.4,'#ebe4d1')
 B(44,30,14,15,'#4a2b1c');B(69,30,7,15,'#4a2b1c')
 for a in range(46,76,4):B(a,40,1,3,'#d3c7ad')
 B(22,56,76,14,'#414347')
 for a in [29,44,76,91]:C(a,65,2.6,'#101112')
 for a in (5,115):
  for b in (5,69):C(a,b,1.5,'#adafae')
def cassette(y):
 grad(2,y,160,115,'#464c52','#131516')
 rr(7,y+4,150,81,4,black);rr(9,y+6,146,77,3,'#686967');rr(10,y+7,144,75,3,'#101214')
 shell(24,y+9,116,'#d35e2f')
 box(4,y+88,156,23,'#202225')
 for x in [11,142]:
  for i in range(4):box(x,y+92+i*4,12,1.7,black)
 for i in range(2):
  cap(37+90*i,y+99,9,'#718086');box(36.4+90*i,y+92,1,5,light)
def porta(y):
 grad(2,y,160,115,'#57544f','#252525')
 for j in range(4):
  x=6+17*j
  box(x,y+5,16,79,'#252728');box(x,y+5,16,3,'#cf7245')
  for i,c in enumerate(['#ac583f','#709499']):
   cap(x+8,y+16+14*i,5.7,c);ln(x+8,y+12+i*14,x+8,y+15+i*14,light,.8)
  box(x+7,y+40,2,37,black)
  for i in range(8):box(x+2,y+41+i*5,3,.5,soft)
  h=y+[50,57,53,48][j]
  box(x+3,h,11,14,black);grad(x+3,h,10,12,'#ddd9ca','#85847e');box(x+3,h+5,10,1,black)
 box(78,y+5,79,55,black);shell(81,y+10,73,'#449b9d')
 for i in range(5):
  x=78+i*16;grad(x,y+63,14,17,'#242627','#141417')
  box(x+3,y+66,8,2,['#cac7b7','#cac7b7','#63d4a3','#cac7b7','#ec6747'][i])
 for x in [9,121]:
  for i in range(4):
   for j in range(7):box(x+j*4.2,y+89+i*4,3,2,'#80cf98' if j<5-i%3 else '#6b5945')
 for x in [7,157]:screw(x,y+110)

canvas(976)
grad(0,0,164,214,'#33383a','#2c3032')
vu(6)
deck(99)
transport(216)
curve(250)
timeline(350)
for i,col in enumerate(('#ad5e36','#33393c','#455560','#276e72','#595f65')):
 cap(39+82*(i%2),461+54*(i//2),24,col)
sheet=im
# Additional faces occupy the bottom of the atlas below the knobs.
for j,face in enumerate((silver,cassette,porta)):
 y=600+120*j
 grad(0,y,164,115,'#383c3d','#24292a')
 face(y)
output=Path(__file__).resolve().parents[1]/'Package/Scripts/Ehrin Stage Mixer/classic/Tape-UI.png'
sheet.resize((328,1952),Image.Resampling.LANCZOS).save(output)
