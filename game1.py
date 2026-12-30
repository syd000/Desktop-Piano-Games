
import pygame

def draw(screen, background, text, glow, labels, keys, keymap, active, key_rects, sparks, draw_sparks, width=1000):
    background()
    text('FREE PLAY',50,38,(56,189,248),54)
    text('YOUR KEYBOARD IS YOUR INSTRUMENT',52,105,(145,164,195),16)
    text('ESC / BACK TO MENU',735,58,(145,164,195),16)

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

        if on: glow(r,(56,189,248),15)
        pygame.draw.rect(screen,(56,189,248) if on else (238,243,255),r,border_radius=6)

        if k=='g' and not on:
            pygame.draw.rect(screen,(92,143,205),r,3,border_radius=6)

        name,_=labels(m)
        text(k.upper(),r.centerx,r.bottom-60,(12,19,35),23,True)
        text(name,r.centerx,r.bottom-28,(12,19,35),16,True)

        if k=='g':
            text('MIDDLE C',r.centerx,r.top+28,(45,90,150) if not on else (12,19,35),13,True)

    black_keys=[
        ('w',56,1),('e',54,2),('r',58,3),('y',61,5),
        ('u',63,6),('o',66,8),('p',68,9),('[',70,10)
    ]

    for k,m,j in black_keys:
        r=pygame.Rect(startx+j*step-24,top,48,160)
        key_rects[k]=r
        on=k in active

        if on: glow(r,(167,139,250),12)
        pygame.draw.rect(screen,(167,139,250) if on else (27,35,57),r,border_radius=6)

        if not on:
            pygame.draw.rect(screen,(73,84,115),r,1,border_radius=6)

        sharp,flat=labels(m)
        fg=(12,19,35) if on else (235,242,255)

        text(k.upper(),r.centerx,r.bottom-75,fg,19,True)
        text(sharp,r.centerx,r.bottom-45,fg,13,True)
        text(flat,r.centerx,r.bottom-22,fg,13,True)

    draw_sparks()
    text('NOW PLAYING',50,565,(145,164,195),13)
    text('   '.join(k.upper()+' / '+labels(keymap[k])[0] for k in active) or 'Press a key to begin...',50,590,(56,189,248),23)
