import math, random, sys
from array import array
import pygame

pygame.mixer.pre_init(44100,-16,1,512)
pygame.init()

W,H=1000,650
screen=pygame.display.set_mode((W,H))
pygame.display.set_caption('Neon Piano')
clock=pygame.time.Clock()

fonts={s:pygame.font.SysFont('arial',s,bold=s>=36) for s in (13,16,19,23,30,38,54,72)}
CYAN=(56,189,248); PURPLE=(167,139,250); WHITE=(235,242,255); MUTED=(145,164,195)

keys=[
    ('a',55),('w',56),('s',57),('e',54),('d',59),
    ('f',60),('r',58),('g',60),('y',61),('h',62),
    ('u',63),('j',64),('k',65),('o',66),('l',67),
    ('p',68),(';',69),('[',70),("'",71)
]

# F and G both play middle C. E remains mapped to its original pitch.
keymap=dict(keys)
lanes=[pygame.K_d,pygame.K_f,pygame.K_j,pygame.K_k]
lane_colors=[(65,205,255),(120,150,255),(185,125,255),(244,110,203)]

pygame.mixer.set_num_channels(40)
notes={}

for midi in range(48,85):
    freq=440*2**((midi-69)/12)
    data=array('h')
    for i in range(44100):
        t=i/44100
        env=min(1,t/.012)*(.82+.18*math.exp(-2*t))
        v=sum(a*math.sin(2*math.pi*freq*n*t) for n,a in [(1,1),(2,.32),(3,.13),(4,.06)])
        data.append(int(12000*env*v/1.51))
    notes[midi]=pygame.mixer.Sound(buffer=data.tobytes())

def tone(f,duration,volume):
    data=array('h')
    for i in range(int(44100*duration)):
        t=i/44100
        env=min(1,t/.01)*max(0,1-t/duration)
        data.append(int(volume*env*(math.sin(2*math.pi*f*t)+.25*math.sin(4*math.pi*f*t))))
    return pygame.mixer.Sound(buffer=data.tobytes())

hover_sound=tone(660,.1,2200)
click_sound=tone(440,.18,4200)

def play(midi):
    ch=pygame.mixer.find_channel()
    if ch: ch.play(notes[midi],loops=-1)
    return ch

def release(ch):
    if ch: ch.fadeout(180)

def text(s,x,y,c=WHITE,size=23,center=False):
    surf=fonts[size].render(str(s),True,c)
    r=surf.get_rect()
    r.center=(x,y) if center else r.center
    if not center: r.topleft=(x,y)
    screen.blit(surf,r)

def mix(a,b,t):
    return tuple(int(x+(y-x)*t) for x,y in zip(a,b))

def glow(rect,color,amount=18):
    surf=pygame.Surface((rect.w+amount*4,rect.h+amount*4),pygame.SRCALPHA)
    for i in range(amount,0,-2):
        pygame.draw.rect(surf,(*color,max(2,int(55*(1-i/(amount+1))))),pygame.Rect(amount*2-i,amount*2-i,rect.w+i*2,rect.h+i*2),border_radius=12)
    screen.blit(surf,(rect.x-amount*2,rect.y-amount*2))

particles=[[random.randrange(W),random.randrange(H),random.uniform(1,3),random.uniform(.15,.55),random.random()*6] for _ in range(45)]
sparks=[]
key_rects={}

def background():
    for y in range(H):
        pygame.draw.line(screen,mix((12,20,43),(30,16,53),y/H),(0,y),(W,y))
    for p in particles:
        p[1]-=p[3]
        p[0]+=math.sin(p[1]*.01+p[4])*.25
        if p[1]<-15:
            p[1]=H+15
            p[0]=random.randrange(W)
        x,y,r,_,phase=p
        color=mix((43,70,125),(126,79,180),(math.sin(phase+y*.01)+1)/2)
        s=pygame.Surface((int(r*8+8),int(r*8+8)),pygame.SRCALPHA)
        cx=cy=s.get_width()//2
        for j in range(int(r*3),0,-1):
            pygame.draw.circle(s,(*color,10),(cx,cy),j)
        pygame.draw.circle(s,(*color,100),(cx,cy),max(1,int(r)))
        screen.blit(s,(x-cx,y-cy))

def emit(k):
    r=key_rects.get(k)
    if not r: return
    color=PURPLE if keymap[k]%12 in (1,3,6,8,10) else CYAN
    for _ in range(13):
        sparks.append([r.centerx+random.uniform(-10,10),r.top+random.uniform(0,25),random.uniform(-.65,.65),random.uniform(1.5,4),random.uniform(1.5,3.8),color])

def draw_sparks():
    for p in sparks[:]:
        p[0]+=p[2]
        p[1]-=p[3]
        p[4]-=.025
        if p[4]<=0:
            sparks.remove(p)
            continue
        color=tuple(int(v*min(1,p[4]*2)) for v in p[5])
        pygame.draw.circle(screen,color,(int(p[0]),int(p[1])),max(1,int(p[4])))

def labels(m):
    names=['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
    flats={1:'Db',3:'Eb',6:'Gb',8:'Ab',10:'Bb'}
    o=m//12-1
    return names[m%12]+str(o),flats.get(m%12,'')+(str(o) if m%12 in flats else '')

def panel(r):
    pygame.draw.rect(screen,(22,30,55),r,border_radius=18)
    pygame.draw.rect(screen,(48,62,94),r,1,border_radius=18)

buttons=[pygame.Rect(235,270,530,95),pygame.Rect(235,385,530,95)]
hovered=-1
active={}
holding={}
lane_channels={}
done=set()
score=combo=hits=misses=0
feedback=''
feedback_time=0
start=0
mode=0
finished=False
lane_flash=[0]*4

def menu():
    background()
    text('NEON',500,105,CYAN,72,True)
    text('PIANO',500,174,WHITE,72,True)
    text('PLAY THE LIGHT.',500,225,MUTED,16,True)

    for i,r in enumerate(buttons):
        hot=i==hovered
        color=CYAN if i==0 else PURPLE
        if hot: glow(r,color,16)
        pygame.draw.rect(screen,(37,52,85) if hot else (23,32,57),r,border_radius=18)
        pygame.draw.rect(screen,color if hot else (62,75,109),r,2,border_radius=18)
        text('0'+str(i+1),r.x+24,r.y+22,color,38)
        text('FREE PLAY' if i==0 else 'PIANO TILES',r.x+105,r.y+17,WHITE,30)
        text('Explore the keyboard' if i==0 else 'Jingle Bells rhythm challenge',r.x+106,r.y+57,MUTED,16)
        text('›',r.right-35,r.centery,color,38,True)

    text('CLICK TO PLAY  •  PRESS 1 OR 2',500,550,MUTED,16,True)
    text('ESC TO QUIT',500,590,MUTED,13,True)

def piano():
    background()
    text('FREE PLAY',50,38,CYAN,54)
    text('YOUR KEYBOARD IS YOUR INSTRUMENT',52,105,MUTED,16)
    text('ESC / BACK TO MENU',735,58,MUTED,16)

    whites=[(k,m) for k,m in keys if m%12 not in (1,3,6,8,10)]
    startx=50
    step=80
    top=245
    height=280
    key_rects.clear()

    for j,(k,m) in enumerate(whites):
        r=pygame.Rect(startx+j*step,top,76,height)
        key_rects[k]=r
        on=k in active

        if on: glow(r,CYAN,15)
        pygame.draw.rect(screen,CYAN if on else (238,243,255),r,border_radius=6)

        if k=='g' and not on:
            pygame.draw.rect(screen,(92,143,205),r,3,border_radius=6)

        name,_=labels(m)
        text(k.upper(),r.centerx,r.bottom-60,(12,19,35),23,True)
        text(name,r.centerx,r.bottom-28,(12,19,35),16,True)

        if k=='g':
            text('MIDDLE C',r.centerx,r.top+28,(45,90,150) if not on else (12,19,35),13,True)

    # Explicit black-key positions so R and Y appear in the correct places.
    # The index is the position between two white keys.
    black_keys=[
        ('w',56,1),  # G#3
        ('e',54,2),  # F#3
        ('r',58,3),  # A#3
        ('y',61,5),  # C#4
        ('u',63,6),  # D#4
        ('o',66,8),  # F#4
        ('p',68,9),  # G#4
        ('[',70,10)  # A#4
    ]

    for k,m,j in black_keys:
        r=pygame.Rect(startx+j*step-24,top,48,160)
        key_rects[k]=r
        on=k in active

        if on: glow(r,PURPLE,12)

        pygame.draw.rect(screen,PURPLE if on else (27,35,57),r,border_radius=6)

        if not on:
            pygame.draw.rect(screen,(73,84,115),r,1,border_radius=6)

        sharp,flat=labels(m)
        fg=(12,19,35) if on else WHITE

        text(k.upper(),r.centerx,r.bottom-75,fg,19,True)
        text(sharp,r.centerx,r.bottom-45,fg,13,True)
        text(flat,r.centerx,r.bottom-22,fg,13,True)

    draw_sparks()
    text('NOW PLAYING',50,565,MUTED,13)
    text('   '.join(k.upper()+' / '+labels(keymap[k])[0] for k in active) or 'Press a key to begin...',50,590,CYAN,23)

# Public-domain Jingle Bells chorus, arranged as single playable melody notes.
# Quarter-note units; 72 BPM. Each pitch maps to a lane, while sound follows the melody.
melody=[
    (64,1),(64,1),(64,2),(64,1),(64,1),(64,2),(64,1),(67,1),
    (60,1),(62,1),(64,4),(65,1),(65,1),(65,1.5),(65,.5),(65,1),
    (64,1),(64,1),(64,.5),(64,.5),(64,1),(62,1),(62,1),(64,1),
    (62,2),(67,2),(64,1),(64,1),(64,2),(64,1),(64,1),(64,2),
    (64,1),(67,1),(60,1),(62,1),(64,4),(65,1),(65,1),(65,1),
    (65,1),(65,1),(64,1),(64,1),(64,.5),(67,.5),(67,1),(65,1),
    (62,1),(60,4)
]

beat=60/72
song=[]
cursor=3.5

for pitch,dur in melody:
    lane={60:0,62:1,64:2,65:3,67:3}[pitch]
    song.append((cursor,lane,max(.15,dur*beat-.06),pitch))
    cursor+=dur*beat

song_end=cursor
WINDOW=.38

def reset():
    global score,combo,hits,misses,feedback,feedback_time,start,done,holding,lane_channels,finished

    for ch in list(active.values())+list(lane_channels.values()):
        release(ch)

    active.clear()
    lane_channels={}
    holding={}
    done=set()
    score=combo=hits=misses=0
    feedback=''
    feedback_time=0
    start=pygame.time.get_ticks()
    finished=False

def judge(message):
    global feedback,feedback_time
    feedback=message
    feedback_time=pygame.time.get_ticks()

def tiles(now):
    background()
    text('PIANO TILES',40,30,CYAN,54)
    text('JINGLE BELLS / EASY / ESC TO MENU',42,100,MUTED,16)

    # Stats are arranged horizontally in the top-right.
    stats=[
        ('SCORE',str(score),650,WHITE),
        ('COMBO',str(combo),765,PURPLE),
        ('ACCURACY',f'{hits/max(1,hits+misses)*100:.1f}%',880,WHITE)
    ]

    for label,value,x,color in stats:
        text(label,x,30,MUTED,13)
        text(value,x,52,color,23)

    hit_y=525
    speed=125
    top=155

    for l in range(4):
        x=280+l*110
        r=pygame.Rect(x,top,104,400)
        color=lane_colors[l]

        pygame.draw.rect(screen,(23,32,56),r,border_radius=8)
        pygame.draw.rect(screen,(43,54,81),r,1,border_radius=8)

        if pygame.key.get_pressed()[lanes[l]]:
            pygame.draw.rect(screen,mix((23,32,56),color,.35),r,border_radius=8)

        pygame.draw.rect(screen,color,(x,hit_y-18,104,36),2,border_radius=6)
        text(pygame.key.name(lanes[l]).upper(),x+52,590,color,30,True)

    for i,(t,l,d,pitch) in enumerate(song):
        if i in done: continue

        y=hit_y-(t-now)*speed
        h=max(32,d*speed)
        x=286+l*110
        color=lane_colors[l]

        if y<top or y-h>555: continue

        r=pygame.Rect(x,int(y-h),92,int(h))
        pygame.draw.rect(screen,color,r,border_radius=8)

        if abs(t-now)<=WINDOW:
            glow(r,color,10)
            pygame.draw.rect(screen,WHITE,r,3,border_radius=8)

        if i in holding.values():
            pygame.draw.rect(screen,WHITE,r,2,border_radius=8)

    if feedback and pygame.time.get_ticks()-feedback_time<700:
        text(feedback,820,250,PURPLE,23,True)

    text('R / RESTART',42,585,MUTED,16)

    if finished:
        r=pygame.Rect(220,245,560,160)
        glow(r,PURPLE,18)
        panel(r)
        text('SONG COMPLETE',500,295,WHITE,38,True)
        text(f'{score} POINTS • {hits} HITS • {misses} MISSES',500,340,CYAN,19,True)
        text('PRESS R TO PLAY AGAIN',500,375,MUTED,16,True)

def hit_lane(key,now):
    global score,combo,hits,misses

    if key in lane_channels: return

    lane=lanes.index(key)
    lane_flash[lane]=pygame.time.get_ticks()

    candidates=[
        i for i,(t,l,d,p) in enumerate(song)
        if l==lane and i not in done and i not in holding.values()
    ]

    i=min(candidates,key=lambda i:abs(song[i][0]-now)) if candidates else None
    valid=i is not None and abs(song[i][0]-now)<=WINDOW
    pitch=song[i][3] if valid else [60,62,64,65][lane]

    lane_channels[key]=play(pitch)

    if not valid:
        judge('MISS')
        combo=0
        return

    t,l,d,p=song[i]
    delta=abs(t-now)

    if d>=1.0:
        holding[key]=i
        judge('HOLD')
        return

    done.add(i)
    hits+=1
    combo+=1
    score+=100 if delta<.16 else 60
    judge('PERFECT' if delta<.16 else 'GOOD')

def update_tiles(now):
    global score,combo,hits,misses,finished

    held=set(holding.values())

    for i,(t,l,d,p) in enumerate(song):
        if now>t+WINDOW and i not in done and i not in held:
            done.add(i)
            misses+=1
            combo=0
            judge('MISS')

    for k,i in list(holding.items()):
        t,l,d,p=song[i]

        if now>=t+d:
            holding.pop(k)
            done.add(i)
            hits+=1
            combo+=1
            score+=150
            judge('HOLD!')

    if now>song_end+.5:
        finished=True

running=True

while running:
    now=(pygame.time.get_ticks()-start)/1000

    if mode==0:
        current=next((i for i,r in enumerate(buttons) if r.collidepoint(pygame.mouse.get_pos())),-1)

        if current!=hovered and current!=-1:
            hover_sound.play()

        hovered=current

    for e in pygame.event.get():
        if e.type==pygame.QUIT:
            running=False

        elif e.type==pygame.MOUSEBUTTONDOWN and e.button==1 and mode==0:
            choice=next((i for i,r in enumerate(buttons) if r.collidepoint(e.pos)),-1)

            if choice!=-1:
                click_sound.play()
                mode=choice+1
                reset()

        elif e.type==pygame.KEYDOWN and not getattr(e,'repeat',False):
            if e.key==pygame.K_ESCAPE:
                reset()
                sparks.clear()

                if mode==0:
                    running=False
                else:
                    mode=0

            elif mode==0 and e.key in (pygame.K_1,pygame.K_2):
                click_sound.play()
                mode=1 if e.key==pygame.K_1 else 2
                reset()

            elif mode==1:
                k=pygame.key.name(e.key)

                if k in keymap and k not in active:
                    active[k]=play(keymap[k])
                    emit(k)

            elif mode==2:
                if e.key==pygame.K_r:
                    click_sound.play()
                    reset()
                elif e.key in lanes and not finished:
                    hit_lane(e.key,now)

        elif e.type==pygame.KEYUP:
            k=pygame.key.name(e.key)

            if mode==1 and k in active:
                release(active.pop(k))

            if mode==2:
                release(lane_channels.pop(e.key,None))

                if e.key in holding:
                    i=holding.pop(e.key)
                    t,l,d,p=song[i]
                    done.add(i)

                    if now>=t+d-.22:
                        hits+=1
                        combo+=1
                        score+=150
                        judge('HOLD!')
                    else:
                        misses+=1
                        combo=0
                        judge('EARLY RELEASE')

        elif e.type==pygame.WINDOWFOCUSLOST:
            for ch in list(active.values())+list(lane_channels.values()):
                release(ch)

            active.clear()
            lane_channels.clear()

    if mode==0:
        menu()
    elif mode==1:
        piano()
    else:
        if not finished:
            update_tiles(now)
        tiles(now)

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()