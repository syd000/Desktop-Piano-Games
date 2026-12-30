
import math, random, sys
from array import array
import pygame
import game1
import game2

pygame.mixer.pre_init(44100,-16,1,512)
pygame.init()

W,H=1000,650
screen=pygame.display.set_mode((W,H))
pygame.display.set_caption('Neon Piano')
clock=pygame.time.Clock()

fonts={s:pygame.font.SysFont('arial',s,bold=s>=36) for s in (13,16,19,23,30,38,54,72)}
CYAN=(56,189,248)
PURPLE=(167,139,250)
WHITE=(235,242,255)
MUTED=(145,164,195)

keys=[
    ('a',55),('w',56),('s',57),('e',54),('d',59),
    ('f',60),('r',58),('g',60),('y',61),('h',62),
    ('u',63),('j',64),('k',65),('o',66),('l',67),
    ('p',68),(';',69),('[',70),("'",71)
]

keymap=dict(keys)
lanes=game2.LANES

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

    if ch:
        ch.play(notes[max(48,min(84,midi))],loops=-1)

    return ch

def release(ch):
    if ch:
        ch.fadeout(180)

def text(s,x,y,c=WHITE,size=23,center=False):
    surf=fonts[size].render(str(s),True,c)
    r=surf.get_rect()
    r.center=(x,y) if center else r.center

    if not center:
        r.topleft=(x,y)

    screen.blit(surf,r)

def mix(a,b,t):
    return tuple(int(x+(y-x)*t) for x,y in zip(a,b))

def glow(rect,color,amount=18):
    surf=pygame.Surface((rect.w+amount*4,rect.h+amount*4),pygame.SRCALPHA)

    for i in range(amount,0,-2):
        pygame.draw.rect(surf,(*color,max(2,int(55*(1-i/(amount+1))))),pygame.Rect(amount*2-i,amount*2-i,rect.w+i*2,rect.h+i*2),border_radius=12)

    screen.blit(surf,(rect.x-amount*2,rect.y-amount*2))

def panel(r):
    pygame.draw.rect(screen,(22,30,55),r,border_radius=18)
    pygame.draw.rect(screen,(48,62,94),r,1,border_radius=18)

particles=[[random.randrange(W),random.randrange(H),random.uniform(1,3),random.uniform(.15,.55),random.random()*6] for _ in range(45)]
sparks=[]
key_rects={}
active={}
mode=0
last_hover=None

selected_song="Jingle Bells"
selected_difficulty="Easy"
tiles=None

menu_buttons=[
    pygame.Rect(235,270,530,95),
    pygame.Rect(235,385,530,95)
]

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

    if not r:
        return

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

def main_menu():
    background()
    text('NEON',500,85,CYAN,72,True)
    text('PIANO',500,155,WHITE,72,True)
    text('PLAY THE LIGHT.',500,210,MUTED,16,True)

    for i,r in enumerate(menu_buttons):
        hot=r.collidepoint(pygame.mouse.get_pos())
        color=CYAN if i==0 else PURPLE

        if hot:
            glow(r,color,16)

        pygame.draw.rect(screen,(37,52,85) if hot else (23,32,57),r,border_radius=18)
        pygame.draw.rect(screen,color if hot else (62,75,109),r,2,border_radius=18)
        text('01' if i==0 else '02',r.x+24,r.y+22,color,38)
        text('FREE PLAY' if i==0 else 'PIANO TILES',r.x+105,r.y+17,WHITE,30)
        text('Explore the keyboard' if i==0 else 'Choose a song and play along',r.x+106,r.y+57,MUTED,16)
        text('›',r.right-35,r.centery,color,38,True)

    text('CLICK TO PLAY  •  PRESS 1 OR 2',500,550,MUTED,16,True)
    text('ESC TO QUIT',500,590,MUTED,13,True)

def selection_menu():
    background()
    text('PIANO TILES',500,65,CYAN,54,True)
    text('CHOOSE YOUR SONG',500,145,WHITE,23,True)

    song_names=list(game2.SONGS.keys())
    song_rects=[]

    for i,name in enumerate(song_names):
        col=i%2
        row=i//2
        r=pygame.Rect(165+col*345,190+row*75,320,58)
        song_rects.append(r)
        hot=r.collidepoint(pygame.mouse.get_pos())
        chosen=name==selected_song
        color=CYAN if chosen else PURPLE

        if hot or chosen:
            glow(r,color,8)

        pygame.draw.rect(screen,(37,52,85) if chosen else (23,32,57),r,border_radius=10)
        pygame.draw.rect(screen,color if chosen else (62,75,109),r,2,border_radius=10)
        text(name,r.centerx,r.centery,WHITE,19,True)

    text('DIFFICULTY',500,375,WHITE,23,True)
    difficulty_names=list(game2.DIFFICULTIES.keys())
    difficulty_rects=[]

    for i,name in enumerate(difficulty_names):
        r=pygame.Rect(145+i*180,420,155,55)
        difficulty_rects.append(r)
        hot=r.collidepoint(pygame.mouse.get_pos())
        chosen=name==selected_difficulty
        color=CYAN if chosen else PURPLE

        if hot or chosen:
            glow(r,color,8)

        pygame.draw.rect(screen,(37,52,85) if chosen else (23,32,57),r,border_radius=10)
        pygame.draw.rect(screen,color if chosen else (62,75,109),r,2,border_radius=10)
        text(name,r.centerx,r.centery,WHITE,19,True)

    start_rect=pygame.Rect(350,515,300,65)
    hot=start_rect.collidepoint(pygame.mouse.get_pos())

    if hot:
        glow(start_rect,CYAN,12)

    pygame.draw.rect(screen,(37,52,85),start_rect,border_radius=12)
    pygame.draw.rect(screen,CYAN,start_rect,2,border_radius=12)
    text('START GAME',500,548,WHITE,23,True)
    text('ESC / BACK',500,610,MUTED,13,True)

    return song_rects,difficulty_rects,start_rect

def check_hover():
    global last_hover

    if mode==0:
        buttons=menu_buttons

    elif mode==3:
        song_rects,difficulty_rects,start_rect=selection_menu()
        buttons=song_rects+difficulty_rects+[start_rect]

    else:
        last_hover=None
        return

    current=next((i for i,r in enumerate(buttons) if r.collidepoint(pygame.mouse.get_pos())),-1)

    if current!=-1 and current!=last_hover:
        hover_sound.play()

    last_hover=current

def start_game():
    global mode,tiles

    click_sound.play()
    tiles=game2.PianoTiles(selected_song,selected_difficulty,play,release)
    mode=2

def stop_sounds():
    for ch in list(active.values()):
        release(ch)

    active.clear()

    if tiles:
        for ch in list(tiles.lane_channels.values()):
            release(ch)

        tiles.lane_channels.clear()
        tiles.holding.clear()

running=True

while running:
    now=(pygame.time.get_ticks()-tiles.start)/1000 if tiles else 0

    check_hover()

    for e in pygame.event.get():
        if e.type==pygame.QUIT:
            running=False

        elif e.type==pygame.MOUSEBUTTONDOWN and e.button==1:
            if mode==0:
                choice=next((i for i,r in enumerate(menu_buttons) if r.collidepoint(e.pos)),-1)

                if choice==0:
                    click_sound.play()
                    mode=1
                    last_hover=None

                elif choice==1:
                    click_sound.play()
                    mode=3
                    last_hover=None

            elif mode==3:
                song_rects,difficulty_rects,start_rect=selection_menu()

                for i,r in enumerate(song_rects):
                    if r.collidepoint(e.pos):
                        selected_song=list(game2.SONGS.keys())[i]
                        click_sound.play()

                for i,r in enumerate(difficulty_rects):
                    if r.collidepoint(e.pos):
                        selected_difficulty=list(game2.DIFFICULTIES.keys())[i]
                        click_sound.play()

                if start_rect.collidepoint(e.pos):
                    start_game()
                    last_hover=None

        elif e.type==pygame.KEYDOWN and not getattr(e,'repeat',False):
            if e.key==pygame.K_ESCAPE:
                stop_sounds()
                sparks.clear()
                last_hover=None

                if mode==0:
                    running=False
                elif mode==1 or mode==3:
                    mode=0
                else:
                    mode=3
                    tiles=None

            elif mode==0 and e.key in (pygame.K_1,pygame.K_2):
                if e.key==pygame.K_1:
                    mode=1
                else:
                    mode=3

                last_hover=None

            elif mode==1:
                k=pygame.key.name(e.key)

                if k in keymap and k not in active:
                    active[k]=play(keymap[k])
                    emit(k)

            elif mode==2:
                if e.key==pygame.K_r:
                    click_sound.play()
                    tiles.reset()

                elif e.key in lanes and not tiles.finished:
                    tiles.hit_lane(e.key,now)

        elif e.type==pygame.KEYUP:
            k=pygame.key.name(e.key)

            if mode==1 and k in active:
                release(active.pop(k))

            if mode==2 and e.key in lanes:
                tiles.key_up(e.key,now)

        elif e.type==pygame.WINDOWFOCUSLOST:
            stop_sounds()

    if mode==0:
        main_menu()

    elif mode==1:
        game1.draw(screen,background,text,glow,labels,keys,keymap,active,key_rects,sparks,draw_sparks)

    elif mode==2:
        if not tiles.finished:
            tiles.update(now)

        tiles.draw(screen,background,text,glow,panel,mix)

    elif mode==3:
        selection_menu()

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()
