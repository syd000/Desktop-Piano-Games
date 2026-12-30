import math, random, sys
from array import array
import pygame

pygame.mixer.pre_init(44100, -16, 1, 512)
pygame.init()
W, H = 1000, 650
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption('Neon Piano')
clock = pygame.time.Clock()
fonts = {s: pygame.font.SysFont('arial', s, bold=s >= 36) for s in (13,16,19,23,30,38,54,72)}
BG=(12,19,35); CYAN=(56,189,248); PURPLE=(167,139,250); WHITE=(235,242,255); MUTED=(145,164,195)
keys=list(zip('aqsw dfrgthyjku lio'.replace(' ',''), [])) if False else [('a',60),('q',61),('s',62),('w',63),('d',64),('f',65),('r',66),('g',67),('t',68),('h',69),('y',70),('j',71),('k',72),('u',73),('l',74),('i',75),('o',77),('p',78),('z',79)]
keymap=dict(keys); lanes=[pygame.K_d,pygame.K_f,pygame.K_j,pygame.K_k]
lane_notes=[60,62,64,67]; lane_colors=[(65,205,255),(120,150,255),(185,125,255),(244,110,203)]
song=[(2+i*.65,(i*3+i//4)%4,1.3 if i%8==4 else .25) for i in range(32)]
notes={}
for midi in range(60,80):
    f=440*2**((midi-69)/12); samples=[]
    for i in range(44100):
        t=i/44100; env=min(1,t/.008)*math.exp(-4*t)*min(1,(1-t)/.08)
        v=sum(a*math.sin(2*math.pi*f*n*t) for n,a in [(1,1),(2,.32),(3,.13),(4,.06)])
        samples.append(int(16000*env*v/1.51))
    notes[midi]=pygame.mixer.Sound(buffer=array('h',samples).tobytes())

def tone(f, duration, volume):
    data=array('h')
    for i in range(int(44100*duration)):
        t=i/44100; env=min(1,t/.01)*max(0,1-t/duration)
        data.append(int(volume*env*(math.sin(2*math.pi*f*t)+.25*math.sin(4*math.pi*f*t))))
    return pygame.mixer.Sound(buffer=data.tobytes())
hover_sound=tone(660,.10,2200); click_sound=tone(440,.18,4200)

def text(s,x,y,c=WHITE,size=23,center=False):
    surf=fonts[size].render(str(s),True,c); r=surf.get_rect()
    if center: r.center=(x,y)
    else: r.topleft=(x,y)
    screen.blit(surf,r)

def mix(a,b,t): return tuple(int(x+(y-x)*t) for x,y in zip(a,b))
def glow(rect,color,amount=18):
    surf=pygame.Surface((rect.w+amount*4,rect.h+amount*4),pygame.SRCALPHA)
    for i in range(amount,0,-2):
        pygame.draw.rect(surf,(*color,max(2,int(55*(1-i/(amount+1))))),pygame.Rect(amount*2-i,amount*2-i,rect.w+i*2,rect.h+i*2),border_radius=12)
    screen.blit(surf,(rect.x-amount*2,rect.y-amount*2))

def background():
    for y in range(H):
        t=y/H; pygame.draw.line(screen,mix((12,20,43),(30,16,53),t),(0,y),(W,y))
    for p in particles:
        p[1]-=p[3]; p[0]+=math.sin(p[1]*.01+p[4])*.25
        if p[1]<-15: p[1]=H+15; p[0]=random.randrange(W)
        x,y,r,_,phase=p; color=mix((43,70,125),(126,79,180),(math.sin(phase+y*.01)+1)/2)
        s=pygame.Surface((int(r*8+8),int(r*8+8)),pygame.SRCALPHA)
        cx=cy=s.get_width()//2
        for j in range(int(r*3),0,-1): pygame.draw.circle(s,(*color,10), (cx,cy),j)
        pygame.draw.circle(s,(*color,100),(cx,cy),max(1,int(r)))
        screen.blit(s,(x-cx,y-cy))
particles=[[random.randrange(W),random.randrange(H),random.uniform(1,3),random.uniform(.15,.55),random.random()*6] for _ in range(45)]

def play(midi): return notes[midi].play(-1)
def release(ch):
    if ch: ch.fadeout(250)
def labels(m):
    names=['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']; flats={1:'Db',3:'Eb',6:'Gb',8:'Ab',10:'Bb'}; octv=m//12-1
    return names[m%12]+str(octv), flats.get(m%12,'')+(str(octv) if m%12 in flats else '')
def panel(rect):
    pygame.draw.rect(screen,(22,30,55),rect,border_radius=18); pygame.draw.rect(screen,(48,62,94),rect,1,border_radius=18)

buttons=[pygame.Rect(235,270,530,95),pygame.Rect(235,385,530,95)]
hovered=-1; active={}; channels={}; holding={}; done=set(); score=combo=hits=misses=0; feedback=''; feedback_time=0; start=0; mode=0; finished=False; lane_flash=[0]*4

def menu():
    background(); text('NEON',500,105,CYAN,72,True); text('PIANO',500,174,WHITE,72,True)
    text('PLAY THE LIGHT.',500,225,MUTED,16,True)
    for i,r in enumerate(buttons):
        hot=i==hovered; color=CYAN if i==0 else PURPLE
        if hot: glow(r,color,16)
        pygame.draw.rect(screen,(37,52,85) if hot else (23,32,57),r,border_radius=18)
        pygame.draw.rect(screen,color if hot else (62,75,109),r,2,border_radius=18)
        text('0'+str(i+1),r.x+24,r.y+22,color,38)
        text('FREE PLAY' if i==0 else 'PIANO TILES',r.x+105,r.y+17,WHITE,30)
        text('Explore the keyboard' if i==0 else 'Four-lane rhythm challenge',r.x+106,r.y+57,MUTED,16)
        text('›',r.right-35,r.centery,color,38,True)
    text('CLICK TO PLAY  •  PRESS 1 OR 2',500,550,MUTED,16,True)
    text('ESC TO QUIT',500,590,MUTED,13,True)

def piano():
    background(); text('FREE PLAY',50,38,CYAN,54); text('YOUR KEYBOARD IS YOUR INSTRUMENT',52,105,MUTED,16)
    text('ESC  /  BACK TO MENU',735,58,MUTED,16)
    whites=[(k,m) for k,m in keys if m%12 not in (1,3,6,8,10)]; startx=50; step=90; top=235; height=290
    for j,(k,m) in enumerate(whites):
        r=pygame.Rect(startx+j*step,top,86,height); on=k in active; color=CYAN if on else (238,243,255)
        if on: glow(r,CYAN,16)
        pygame.draw.rect(screen,color,r,border_radius=7)
        if m==60 and not on: pygame.draw.rect(screen,(92,143,205),r,2,border_radius=7)
        name,_=labels(m); fg=BG
        text(k.upper(),r.centerx,r.bottom-65,fg,23,True); text(name,r.centerx,r.bottom-30,fg,16,True)
        if m==60: text('MIDDLE C',r.centerx,r.top+30,(70,105,155) if not on else BG,13,True)
    for j,(k,m) in enumerate(whites):
        if m+1 not in keymap.values(): continue
        bk=next(k2 for k2,m2 in keys if m2==m+1); r=pygame.Rect(startx+(j+1)*step-25,top,50,170); on=bk in active
        if on: glow(r,PURPLE,12)
        pygame.draw.rect(screen,PURPLE if on else (27,35,57),r,border_radius=6)
        if not on: pygame.draw.rect(screen,(73,84,115),r,1,border_radius=6)
        sharp,flat=labels(m+1); fg=BG if on else WHITE
        text(bk.upper(),r.centerx,r.bottom-78,fg,19,True); text(sharp,r.centerx,r.bottom-48,fg,13,True); text(flat,r.centerx,r.bottom-25,fg,13,True)
    text('NOW PLAYING',50,566,MUTED,13)
    playing='   '.join(k.upper()+' / '+labels(keymap[k])[0] for k in active) or 'Press a key to begin...'
    text(playing,50,592,CYAN,23)

def reset():
    global score,combo,hits,misses,feedback,feedback_time,start,done,holding,finished
    for _,ch in holding.values(): release(ch)
    holding={}; done=set(); score=combo=hits=misses=0; feedback=''; feedback_time=0; start=pygame.time.get_ticks(); finished=False

def judge(message):
    global feedback,feedback_time
    feedback=message; feedback_time=pygame.time.get_ticks()

def tiles(now):
    background(); text('PIANO TILES',40,30,CYAN,54); text('SLOW MODE  /  ESC TO MENU',42,100,MUTED,16)
    text('SCORE',340,45,MUTED,13); text(score,340,65,WHITE,30)
    text('COMBO',490,45,MUTED,13); text(combo,490,65,PURPLE,30)
    text('ACCURACY',650,45,MUTED,13); text(f'{hits/max(1,hits+misses)*100:.1f}%',650,65,WHITE,30)
    hit_y=525; speed=170; top=155
    for l in range(4):
        x=280+l*110; r=pygame.Rect(x,top,104,400); color=lane_colors[l]
        pygame.draw.rect(screen,(23,32,56),r,border_radius=8)
        pygame.draw.rect(screen,(43,54,81),r,1,border_radius=8)
        if pygame.time.get_ticks()-lane_flash[l]<160: pygame.draw.rect(screen,(*mix((23,32,56),color,.35),),r,border_radius=8)
        pygame.draw.rect(screen,color,(x,hit_y-13,104,26),2,border_radius=6)
        text(pygame.key.name(lanes[l]).upper(),x+52,590,color,30,True)
    for i,(t,l,d) in enumerate(song):
        if i in done: continue
        y=hit_y-(t-now)*speed; h=max(35,d*speed); x=286+l*110; color=lane_colors[l]
        if y<top or y-h>560: continue
        r=pygame.Rect(x,y-h,92,h); pygame.draw.rect(screen,color,r,border_radius=8)
        if abs(t-now)<=.26:
            glow(r,color,12); pygame.draw.rect(screen,WHITE,r,3,border_radius=8)
    if feedback and pygame.time.get_ticks()-feedback_time<700: text(feedback,820,250,PURPLE,23,True)
    text('R  /  RESTART',42,585,MUTED,16)
    if finished:
        r=pygame.Rect(220,245,560,160); glow(r,PURPLE,18); panel(r)
        text('SONG COMPLETE',500,295,WHITE,38,True); text(f'{score} POINTS   •   {hits} HITS   •   {misses} MISSES',500,340,CYAN,19,True); text('PRESS R TO PLAY AGAIN',500,375,MUTED,16,True)

def hit_lane(key,now):
    global score,combo,hits
    l=lanes.index(key); lane_flash[l]=pygame.time.get_ticks(); ch=play(lane_notes[l]); release(ch)
    held={i for i,_ in holding.values()}; candidates=[i for i,(t,lane,d) in enumerate(song) if lane==l and i not in done and i not in held]
    if not candidates: judge('MISS'); return
    i=min(candidates,key=lambda i:abs(song[i][0]-now)); t,_,d=song[i]; delta=abs(t-now)
    if delta>.26: judge('MISS'); return
    if d>1:
        ch=play(lane_notes[l]); holding[key]=(i,ch); judge('HOLD'); return
    done.add(i); hits+=1; combo+=1; score+=100 if delta<.11 else 60; judge('PERFECT' if delta<.11 else 'GOOD')

def update_tiles(now):
    global score,combo,hits,misses,finished
    held={i for i,_ in holding.values()}
    for i,(t,l,d) in enumerate(song):
        if now>t+.26 and i not in done and i not in held:
            done.add(i); misses+=1; combo=0; judge('MISS')
    for k,(i,ch) in list(holding.items()):
        t,l,d=song[i]
        if now>=t+d:
            release(ch); holding.pop(k); done.add(i); hits+=1; combo+=1; score+=150; judge('HOLD!')
    if len(done)==len(song): finished=True

running=True
while running:
    now=(pygame.time.get_ticks()-start)/1000
    if mode==0:
        current=next((i for i,r in enumerate(buttons) if r.collidepoint(pygame.mouse.get_pos())),-1)
        if current!=hovered and current!=-1: hover_sound.play()
        hovered=current
    for e in pygame.event.get():
        if e.type==pygame.QUIT: running=False
        if e.type==pygame.MOUSEBUTTONDOWN and e.button==1 and mode==0:
            choice=next((i for i,r in enumerate(buttons) if r.collidepoint(e.pos)),-1)
            if choice!=-1: click_sound.play(); mode=choice+1; reset()
        if e.type==pygame.KEYDOWN and not getattr(e,'repeat',False):
            if e.key==pygame.K_ESCAPE:
                for ch in channels.values(): release(ch)
                channels.clear(); active.clear(); reset()
                if mode==0: running=False
                else: mode=0
            elif mode==0 and e.key in (pygame.K_1,pygame.K_2): click_sound.play(); mode=1 if e.key==pygame.K_1 else 2; reset()
            elif mode==1:
                k=pygame.key.name(e.key)
                if k in keymap and k not in active: active[k]=True; channels[k]=play(keymap[k])
            elif mode==2:
                if e.key==pygame.K_r: click_sound.play(); reset()
                elif e.key in lanes and not finished: hit_lane(e.key,now)
        if e.type==pygame.KEYUP:
            k=pygame.key.name(e.key)
            if mode==1 and k in active: active.pop(k); release(channels.pop(k,None))
            if mode==2 and e.key in holding:
                i,ch=holding.pop(e.key); release(ch); t,l,d=song[i]; done.add(i)
                if now>=t+d-.2: hits+=1; combo+=1; score+=150; judge('HOLD!')
                else: misses+=1; combo=0; judge('EARLY RELEASE')
    if mode==0: menu()
    elif mode==1: piano()
    else:
        if not finished: update_tiles(now)
        tiles(now)
    pygame.display.flip(); clock.tick(60)
pygame.quit(); sys.exit()
