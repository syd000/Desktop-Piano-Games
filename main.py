import math, sys, random
import pygame
from array import array
pygame.mixer.pre_init(44100,-16,1,512)
pygame.init()
W,H=1000,650
screen=pygame.display.set_mode((W,H)); pygame.display.set_caption('Neon Piano')
clock=pygame.time.Clock(); font=pygame.font.SysFont('arial',24); big=pygame.font.SysFont('arial',52,bold=True)
BG=(12,19,35); CYAN=(56,189,248); PURPLE=(167,139,250); WHITE=(235,242,255)
notes={}
for midi in range(60,85):
    f=440*2**((midi-69)/12); samples=[]
    for i in range(44100):
        t=i/44100; env=min(1,t/.008)*math.exp(-4*t)*min(1,(1-t)/.08)
        v=sum(a*math.sin(2*math.pi*f*n*t) for n,a in [(1,1), (2,.32),(3,.13),(4,.06)])
        samples.append(int(16000*env*v/1.51))
    notes[midi]=pygame.mixer.Sound(buffer=array('h',samples).tobytes())
channels={}; active={}
keys=[('a',60),('q',61),('s',62),('w',63),('d',64),('f',65),('r',66),('g',67),('t',68),('h',69),('y',70),('j',71),('k',72),('u',73),('l',74),('i',75)]
lanes=[pygame.K_d,pygame.K_f,pygame.K_j,pygame.K_k]
song=[(i*.5, (i*3+i//4)%4, 1.5 if i%8==4 else .25) for i in range(32)]
def text(s,x,y,c=WHITE,large=False):
    screen.blit((big if large else font).render(str(s),True,c),(x,y))
def play(midi):
    ch=notes[midi].play(-1); return ch
def release(ch):
    if ch: ch.fadeout(250)
def label(m): return ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B'][m%12]+str(m//12-1)
def menu():
    screen.fill(BG); text('NEON PIANO',300,170,CYAN,True); text('1  FREE PLAY',390,300); text('2  PIANO TILES',390,355); text('ESC  MENU / QUIT',375,480)
def piano():
    screen.fill(BG); text('FREE PLAY',55,45,CYAN,True); text('Play A–L and the upper keys • ESC to return',55,115)
    white=[(k,m) for k,m in keys if m%12 not in (1,3,6,8,10)]; rects={}
    for i,(k,m) in enumerate(white):
        r=pygame.Rect(80+i*93,240,89,290); rects[k]=r
        if k in active:
            for j in range(9): pygame.draw.rect(screen,(25, max(30,150-j*14),max(45,230-j*20)),r.inflate(j*8,j*5),border_radius=9)
        pygame.draw.rect(screen,CYAN if k in active else WHITE,r,border_radius=6); text(k.upper(),r.x+30,470,BG)
    for i,(k,m) in enumerate(white[:-1]):
        if m+1 in dict(keys).values():
            bk=next(k2 for k2,m2 in keys if m2==m+1); r=pygame.Rect(80+(i+1)*93-27,240,54,180); rects[bk]=r
            pygame.draw.rect(screen,PURPLE if bk in active else (30,40,60),r,border_radius=5); text(bk.upper(),r.x+17,370,WHITE)
    if active: text('  '.join(k.upper()+' : '+label(dict(keys)[k]) for k in active),80,570,CYAN)
def tiles(now):
    screen.fill(BG); text('PIANO TILES',40,25,CYAN,True); text(f'SCORE {score}    COMBO {combo}    ACC {hits/max(1,hits+misses)*100:.1f}%',40,95)
    hit_y=540; speed=260
    for lane in range(4):
        x=300+lane*100; pygame.draw.rect(screen,(23,34,56),(x,145,94,450),border_radius=6); pygame.draw.line(screen,CYAN,(x,hit_y),(x+94,hit_y),3); text(pygame.key.name(lanes[lane]).upper(),x+38,610)
    for i,(t,l,d) in enumerate(song):
        if i in done: continue
        y=hit_y-(t-now)*speed; h=max(30,d*speed)
        if -150<y<H: pygame.draw.rect(screen,PURPLE if d>1 else CYAN,(305+l*100,y-h,84,h),border_radius=7)
    text(feedback,40,210,PURPLE)
    if now>song[-1][0]+2: text('FINISHED — R TO RESTART',220,300,WHITE,True)
mode=0; score=combo=hits=misses=0; done=set(); holding={}; feedback=''; start=0; idx=0
running=True
while running:
    now=(pygame.time.get_ticks()-start)/1000
    for e in pygame.event.get():
        if e.type==pygame.QUIT: running=False
        if e.type==pygame.KEYDOWN and not getattr(e,'repeat',False):
            if e.key==pygame.K_ESCAPE:
                for ch in channels.values(): release(ch)
                for _,ch in holding.values(): release(ch)
                active.clear(); holding.clear(); mode=0 if mode else -1
                if mode==-1: running=False
            elif mode==0 and e.key in (pygame.K_1,pygame.K_2):
                mode=1 if e.key==pygame.K_1 else 2; start=pygame.time.get_ticks(); idx=score=combo=hits=misses=0; done=set(); holding={}; feedback=''
            elif mode==1:
                k=pygame.key.name(e.key)
                if k in dict(keys) and k not in active: active[k]=True; channels[k]=play(dict(keys)[k])
            elif mode==2:
                if e.key==pygame.K_r:
                    for _,ch in holding.values(): release(ch)
                    holding={}; start=pygame.time.get_ticks(); idx=score=combo=hits=misses=0; done=set(); feedback=''
                elif e.key in lanes:
                    lane=lanes.index(e.key); candidates=[i for i,(t,l,d) in enumerate(song) if l==lane and i not in done and i not in holding.values()]
                    if candidates:
                        i=min(candidates,key=lambda i:abs(song[i][0]-now)); delta=abs(song[i][0]-now)
                        if delta<.18:
                            t,l,d=song[i]; ch=play(60+l*2)
                            if d>1: holding[e.key]=(i,ch)
                            else:
                                release(ch); done.add(i); hits+=1; combo+=1; score+=100 if delta<.07 else 60; feedback='PERFECT' if delta<.07 else 'GOOD'
        if e.type==pygame.KEYUP:
            k=pygame.key.name(e.key)
            if k in active: active.pop(k); release(channels.pop(k,None))
            if e.key in holding:
                i,ch=holding.pop(e.key); release(ch); t,l,d=song[i]; done.add(i)
                if now>=t+d-.2: hits+=1; combo+=1; score+=150; feedback='HOLD!'
                else: misses+=1; combo=0; feedback='EARLY RELEASE'
    if mode==2:
        while idx<len(song) and song[idx][0]<=now:
            idx+=1
        held={i for i,ch in holding.values()}
        for i,(t,l,d) in enumerate(song):
            if now>t+.18 and i not in done and i not in held:
                done.add(i); misses+=1; combo=0; feedback='MISS'
        for k,(i,ch) in list(holding.items()):
            if now>=song[i][0]+song[i][2]:
                release(ch); holding.pop(k); done.add(i); hits+=1; combo+=1; score+=150; feedback='HOLD!'
    if mode==0: menu()
    elif mode==1: piano()
    else: tiles(now)
    pygame.display.flip(); clock.tick(60)
pygame.quit(); sys.exit()
