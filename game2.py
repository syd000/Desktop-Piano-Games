
import pygame

# Add songs here. Notes use MIDI numbers; durations are quarter-note beats.
SONGS = {
    "Jingle Bells": {
        "bpm": 72,
        "notes": [
            (64,1),(64,1),(64,2),(64,1),(64,1),(64,2),(64,1),(67,1),
            (60,1),(62,1),(64,4),(65,1),(65,1),(65,1.5),(65,.5),(65,1),
            (64,1),(64,1),(64,.5),(64,.5),(64,1),(62,1),(62,1),(64,1),
            (62,2),(67,2),(64,1),(64,1),(64,2),(64,1),(64,1),(64,2),
            (64,1),(67,1),(60,1),(62,1),(64,4),(65,1),(65,1),(65,1),
            (65,1),(65,1),(64,1),(64,1),(64,.5),(67,.5),(67,1),(65,1),
            (62,1),(60,4)
        ]
    },

    "Für Elise": {
        "bpm": 100,
        "notes": [
            (76,.5),(75,.5),(76,.5),(75,.5),(76,.5),(71,.5),(74,.5),(72,.5),
            (69,1.5),(60,.5),(64,.5),(69,.5),(71,1.5),(64,.5),(68,.5),(71,.5),
            (72,1.5),(64,.5),(76,.5),(75,.5),(76,.5),(75,.5),(76,.5),(71,.5),
            (74,.5),(72,.5),(69,1.5),(60,.5),(64,.5),(69,.5),(71,1.5),
            (64,.5),(72,.5),(71,.5),(69,2)
        ]
    },

    "Silent Night": {
        "bpm": 80,
        "notes": [
            (67,1),(69,1),(67,2),(64,2),(67,1),(69,1),(67,2),(64,2),
            (74,2),(74,1),(71,3),(72,2),(72,1),(67,3),
            (69,2),(69,1),(72,2),(71,1),(69,2),(67,2),
            (69,2),(69,1),(72,2),(71,1),(69,2),(67,2)
        ]
    },

    "Twinkle Twinkle": {
        "bpm": 100,
        "notes": [
            (60,1),(60,1),(67,1),(67,1),
            (69,1),(69,1),(67,2),
            (65,1),(65,1),(64,1),(64,1),
            (62,1),(62,1),(60,2)
        ]
    },
}

DIFFICULTIES = {
    "Easy": 90,
    "Normal": 125,
    "Hard": 165,
    "Expert": 210
}

LANES = [pygame.K_d,pygame.K_f,pygame.K_j,pygame.K_k]
LANE_COLORS = [(65,205,255),(120,150,255),(185,125,255),(244,110,203)]
WINDOW = .38

def make_chart(song_name):
    data=SONGS[song_name]
    beat=60/data["bpm"]
    cursor=3.5
    chart=[]

    for pitch,duration in data["notes"]:
        lane=pitch%4
        chart.append((cursor,lane,max(.15,duration*beat-.06),pitch))
        cursor+=duration*beat

    return chart,cursor

class PianoTiles:
    def __init__(self, song_name, difficulty, play, release):
        self.play_sound=play
        self.release_sound=release
        self.song_name=song_name
        self.difficulty=difficulty
        self.reset()

    def reset(self):
        for ch in list(getattr(self,'lane_channels',{}).values()):
            self.release_sound(ch)

        self.song,self.song_end=make_chart(self.song_name)
        self.speed=DIFFICULTIES[self.difficulty]
        self.done=set()
        self.holding={}
        self.lane_channels={}
        self.score=0
        self.combo=0
        self.hits=0
        self.misses=0
        self.feedback=''
        self.feedback_time=0
        self.start=pygame.time.get_ticks()
        self.finished=False

    def judge(self,message):
        self.feedback=message
        self.feedback_time=pygame.time.get_ticks()

    def hit_lane(self,key,now):
        if key in self.lane_channels:
            return

        lane=LANES.index(key)
        candidates=[
            i for i,(t,l,d,p) in enumerate(self.song)
            if l==lane and i not in self.done and i not in self.holding.values()
        ]

        i=min(candidates,key=lambda i:abs(self.song[i][0]-now)) if candidates else None
        valid=i is not None and abs(self.song[i][0]-now)<=WINDOW
        pitch=self.song[i][3] if valid else [60,62,64,65][lane]

        self.lane_channels[key]=self.play_sound(pitch)

        if not valid:
            self.judge('MISS')
            self.combo=0
            return

        t,l,d,p=self.song[i]
        delta=abs(t-now)

        if d>=1.0:
            self.holding[key]=i
            self.judge('HOLD')
            return

        self.done.add(i)
        self.hits+=1
        self.combo+=1
        self.score+=100 if delta<.16 else 60
        self.judge('PERFECT' if delta<.16 else 'GOOD')

    def key_up(self,key,now):
        self.release_sound(self.lane_channels.pop(key,None))

        if key in self.holding:
            i=self.holding.pop(key)
            t,l,d,p=self.song[i]
            self.done.add(i)

            if now>=t+d-.22:
                self.hits+=1
                self.combo+=1
                self.score+=150
                self.judge('HOLD!')
            else:
                self.misses+=1
                self.combo=0
                self.judge('EARLY RELEASE')

    def update(self,now):
        held=set(self.holding.values())

        for i,(t,l,d,p) in enumerate(self.song):
            if now>t+WINDOW and i not in self.done and i not in held:
                self.done.add(i)
                self.misses+=1
                self.combo=0
                self.judge('MISS')

        for k,i in list(self.holding.items()):
            t,l,d,p=self.song[i]

            if now>=t+d:
                self.holding.pop(k)
                self.done.add(i)
                self.hits+=1
                self.combo+=1
                self.score+=150
                self.judge('HOLD!')

        if now>self.song_end+.5:
            self.finished=True

    def draw(self,screen,background,text,glow,panel,mix):
        background()
        text('PIANO TILES',40,30,(56,189,248),54)
        text(f'{self.song_name} / {self.difficulty} / ESC TO MENU',42,100,(145,164,195),16)

        stats=[
            ('SCORE',str(self.score),650,(235,242,255)),
            ('COMBO',str(self.combo),765,(167,139,250)),
            ('ACCURACY',f'{self.hits/max(1,self.hits+self.misses)*100:.1f}%',880,(235,242,255))
        ]

        for label,value,x,color in stats:
            text(label,x,30,(145,164,195),13)
            text(value,x,52,color,23)

        hit_y=525
        top=155

        for l in range(4):
            x=280+l*110
            r=pygame.Rect(x,top,104,400)
            color=LANE_COLORS[l]

            pygame.draw.rect(screen,(23,32,56),r,border_radius=8)
            pygame.draw.rect(screen,(43,54,81),r,1,border_radius=8)

            if pygame.key.get_pressed()[LANES[l]]:
                pygame.draw.rect(screen,mix((23,32,56),color,.35),r,border_radius=8)

            pygame.draw.rect(screen,color,(x,hit_y-18,104,36),2,border_radius=6)
            text(pygame.key.name(LANES[l]).upper(),x+52,590,color,30,True)

        now=(pygame.time.get_ticks()-self.start)/1000

        for i,(t,l,d,pitch) in enumerate(self.song):
            if i in self.done:
                continue

            y=hit_y-(t-now)*self.speed
            h=max(32,d*self.speed)
            x=286+l*110
            color=LANE_COLORS[l]

            if y<top or y-h>555:
                continue

            r=pygame.Rect(x,int(y-h),92,int(h))
            pygame.draw.rect(screen,color,r,border_radius=8)

            if abs(t-now)<=WINDOW:
                glow(r,color,10)
                pygame.draw.rect(screen,(235,242,255),r,3,border_radius=8)

            if i in self.holding.values():
                pygame.draw.rect(screen,(235,242,255),r,2,border_radius=8)

        if self.feedback and pygame.time.get_ticks()-self.feedback_time<700:
            text(self.feedback,820,250,(167,139,250),23,True)

        text('R / RESTART',42,585,(145,164,195),16)

        if self.finished:
            r=pygame.Rect(220,245,560,160)
            glow(r,(167,139,250),18)
            panel(r)
            text('SONG COMPLETE',500,295,(235,242,255),38,True)
            text(f'{self.score} POINTS • {self.hits} HITS • {self.misses} MISSES',500,340,(56,189,248),19,True)
            text('PRESS R TO PLAY AGAIN',500,375,(145,164,195),16,True)
