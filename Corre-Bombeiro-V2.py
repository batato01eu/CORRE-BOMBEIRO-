
# CORRE BOMBEIRO V2 - Melhorado: Grafico + Jogabilidade
# pip install pygame  ->  python corre_bombeiro_v2.py
# Controles: SETAS/WASD mover, ESPAÇO/W pular (2x = pulo duplo), J ou K / Clique = jato d'agua, SHIFT = dash, P pausa, R reinicia
# Novidades: fisica suave com aceleracao, pulo duplo, dash, plataformas, 3 niveis, combo, screen shake, particulas, HUD animado, som com beep

import pygame, random, math, sys
pygame.init()
W,H = 1000, 560
screen = pygame.display.set_mode((W,H))
pygame.display.set_caption("Corre Bombeiro V2 - Python")
clock = pygame.time.Clock()
try:
    pygame.mixer.init()
except: pass

YELLOW=(255,200,30); RED=(225,35,25); ORANGE=(255,120,0); WHITE=(255,255,255); BLUE=(45,160,255); DARK=(18,18,28); GREEN=(0,210,110)

font_big=pygame.font.SysFont("Arial",48,bold=True)
font=pygame.font.SysFont("Arial",22,bold=True)
font_s=pygame.font.SysFont("Arial",15,bold=True)

def beep(freq=440,dur=80):
    try:
        import numpy as np
        sr=22050; t=np.arange(int(sr*dur/1000)); s=(np.sin(2*np.pi*freq*t/sr)*12000).astype(np.int16)
        snd=pygame.sndarray.make_sound(np.stack([s,s],axis=1)); snd.play()
    except: pass

class Particle:
    def __init__(self,x,y,c,vx,vy,life,size=4,grav=0.12):
        self.x,self.y,self.c,self.vx,self.vy,self.life,self.max,self.size,self.grav=x,y,c,vx,vy,life,life,size,grav
    def update(self):
        self.x+=self.vx; self.y+=self.vy; self.vy+=self.grav; self.life-=1
    def draw(self,s):
        a=max(0,self.life/self.max); r=max(1,int(self.size*a))
        pygame.draw.circle(s,self.c,(int(self.x),int(self.y)),r)

class FloatText:
    def __init__(self,x,y,txt,color=YELLOW):
        self.x,self.y,self.txt,self.color,self.life= x,y,txt,color,50
    def update(self): self.y-=1; self.life-=1
    def draw(self,s):
        t=font.render(self.txt,True,self.color); s.blit(t,(self.x,self.y))

class Fire:
    def __init__(self,x,platform_y):
        self.x=x; self.y=platform_y; self.hp=4; self.t=random.random()*10; self.w=34
    def draw(self,s):
        self.t+=0.25
        # brilho
        pygame.draw.circle(s,(255,90,0),(int(self.x),int(self.y-10)),28,0)
        for i,col in enumerate([(255,60,0),(255,140,0),(255,220,0),(255,255,150)]):
            r=22-i*4+math.sin(self.t+i*1.5)*3
            pygame.draw.ellipse(s,col,(self.x-r,self.y-28-i*8,r*2,26-i*3))
        pygame.draw.rect(s,(60,25,0),(self.x-20,self.y-2,40,8),border_radius=4)

class Person:
    def __init__(self,x,y):
        self.x=x; self.y=y; self.t=random.random()*10; self.saved=False
    def draw(self,s):
        self.t+=0.12; y=self.y+math.sin(self.t)*3
        pygame.draw.ellipse(s,(0,0,0,70),(self.x-16,self.y+18,32,8))
        pygame.draw.circle(s,(255,205,160),(int(self.x),int(y-16)),11)
        pygame.draw.rect(s,(0,170,90),(self.x-10,y-6,20,24),border_radius=6)
        pygame.draw.rect(s,YELLOW,(self.x-10,y+2,20,4))
        # balao
        pygame.draw.rect(s,WHITE,(self.x-32,y-58,64,22),border_radius=10)
        pygame.draw.polygon(s,WHITE,[(self.x-5,y-36),(self.x+5,y-36),(self.x,y-28)])
        s.blit(font_s.render("AJUDA!",True,RED),(self.x-22,y-54))

class Player:
    def __init__(self):
        self.x,self.y=90,400; self.vx,self.vy=0,0; self.dir=1; self.jumps=0; self.water=100; self.hp=100; self.score=0; self.saved=0; self.combo=0; self.combo_t=0; self.dash_t=0; self.dash_cd=0; self.invul=0; self.spray=False
    def update(self,keys,platforms):
        accel=0.9; maxv=6.2
        if keys[pygame.K_LEFT] or keys[pygame.K_a]: self.vx=max(-maxv,self.vx-accel); self.dir=-1
        elif keys[pygame.K_RIGHT] or keys[pygame.K_d]: self.vx=min(maxv,self.vx+accel); self.dir=1
        else: self.vx*=0.82
        if (keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]) and self.dash_cd<=0:
            self.dash_t=10; self.dash_cd=50; beep(700,60)
        if self.dash_t>0:
            self.vx=self.dir*11; self.dash_t-=1
        self.dash_cd=max(0,self.dash_cd-1); self.invul=max(0,self.invul-1); self.combo_t=max(0,self.combo_t-1)
        if self.combo_t==0: self.combo=0
        self.vy+=0.65; self.vy=min(14,self.vy)
        self.x+=self.vx; self.y+=self.vy
        self.on_ground=False
        for px,py,pw,ph in platforms:
            if self.x>px-10 and self.x<px+pw+10 and self.y+30>=py and self.y+30<=py+18 and self.vy>=0:
                self.y=py-30; self.vy=0; self.on_ground=True; self.jumps=0
        if self.y>560: self.y=400; self.hp-=15
        self.x=max(25,min(W-25,self.x))
    def jump(self):
        if self.jumps<2:
            self.vy=-13 if self.jumps==0 else -11.5; self.jumps+=1; beep(500,60)
    def draw(self,s,frame,spraying):
        # sombra
        pygame.draw.ellipse(s,(0,0,0,90),(self.x-24,self.y+28,48,10))
        run=math.sin(frame*0.35)*7 if abs(self.vx)>1 else 0
        # pernas animadas
        pygame.draw.line(s,(25,35,80),(self.x,self.y),(self.x-11,self.y+28+run),8)
        pygame.draw.line(s,(25,35,80),(self.x,self.y),(self.x+11,self.y+28-run),8)
        pygame.draw.circle(s,(30,30,30),(int(self.x-11),int(self.y+28+run)),6)
        pygame.draw.circle(s,(30,30,30),(int(self.x+11),int(self.y+28-run)),6)
        # corpo com gradiente fake
        pygame.draw.rect(s,(255,110,0),(self.x-15,self.y-18,30,30),border_radius=8)
        pygame.draw.rect(s,YELLOW,(self.x-15,self.y-8,30,5))
        pygame.draw.rect(s,YELLOW,(self.x-15,self.y+2,30,5))
        pygame.draw.rect(s,(255,255,255),(self.x-15,self.y-8,30,2))
        # braco + mangueira
        hx=self.x+self.dir*16
        pygame.draw.line(s,(255,205,160),(hx,self.y-10),(hx+self.dir*10,self.y-2),7)
        pygame.draw.line(s,BLUE,(hx+self.dir*8,self.y-2),(hx+self.dir*42,self.y-8),6)
        if spraying:
            pygame.draw.line(s,(150,220,255),(hx+self.dir*42,self.y-8),(hx+self.dir*90,self.y-14),4)
        # cabeca
        pygame.draw.circle(s,(255,205,160),(int(self.x),int(self.y-30)),13)
        pygame.draw.circle(s,(40,40,40),(int(self.x+self.dir*5),int(self.y-32)),2)
        # capacete 3D
        pygame.draw.ellipse(s,YELLOW,(self.x-18,self.y-48,36,18))
        pygame.draw.rect(s,YELLOW,(self.x-20,self.y-36,40,6),border_radius=3)
        pygame.draw.rect(s,RED,(self.x-4,self.y-47,8,8),border_radius=2)

def draw_bg(s,t,level):
    # ceu gradiente + estrelas + lua
    for y in range(H):
        f=y/H; c=(int(12+50*f),int(18+25*f),int(45+10*f)) if level<3 else (int(20+30*f),int(10+40*f),int(10+50*f))
        pygame.draw.line(s,c,(0,y),(W,y))
    pygame.draw.circle(s,(240,240,200),(850,70),30)
    pygame.draw.circle(s,(200,200,160),(840,65),28)
    for i in range(40):
        x=(i*73)%W; y=(i*37)%180
        pygame.draw.circle(s,WHITE,(x,y),1)
    # predio parallax
    pygame.draw.rect(s,(45,42,60),(0,90,1000,380),border_radius=12)
    for fx in range(5):
        for fy in range(2):
            x=40+fx*190; y=120+fy*110
            lit = (fx+fy+t//60)%3==0
            pygame.draw.rect(s,(255,180,60) if lit else (35,35,50),(x,y,120,70),border_radius=8)
            pygame.draw.rect(s,(255,255,255,60),(x,y,120,70),2,border_radius=8)
    # plataformas
    return [(0,470,1000,90),(180,360,170,18),(450,300,170,18),(700,360,170,18),(80,270,140,16)]

def main():
    player=Player(); frame=0; state="menu"; level=1; particles=[]; floats=[]; shake=0
    platforms=draw_bg(screen,0,1)
    fires=[Fire(300,470),Fire(620,470),Fire(850,470)]
    people=[Person(260,470),Person(540,360-30)]
    exts=[(500,440),(800,440)]
    coins=[(350,420),(650,320),(750,420)]
    start=pygame.time.get_ticks(); time_left=120; spray_t=0
    while True:
        for e in pygame.event.get():
            if e.type==pygame.QUIT: pygame.quit(); sys.exit()
            if e.type==pygame.KEYDOWN:
                if state=="menu" and e.key==pygame.K_RETURN: state="play"; start=pygame.time.get_ticks()
                if state=="over" and e.key==pygame.K_r: return main()
                if state=="play" and e.key in (pygame.K_UP,pygame.K_w): player.jump()
                if state=="play" and e.key==pygame.K_p: state="pause"
                if state=="pause" and e.key==pygame.K_p: state="play"
            if e.type==pygame.MOUSEBUTTONDOWN and state=="play":
                spray_t=18
        keys=pygame.key.get_pressed()
        if state=="play":
            frame+=1; player.update(keys,platforms)
            if keys[pygame.K_j] or keys[pygame.K_k] or keys[pygame.K_f]: spray_t=8
            if spray_t>0:
                spray_t-=1; player.spray=True
                player.water=max(0,player.water-0.7)
                # jato
                for _ in range(3):
                    particles.append(Particle(player.x+player.dir*50,player.y-8,BLUE,random.uniform(3,7)*player.dir,random.uniform(-2,1),22,size=5,grav=0.05))
                for f in fires[:]:
                    if abs(f.x-player.x)<95 and player.water>0:
                        f.hp-=0.18
                        if f.hp<=0:
                            fires.remove(f); player.score+=100+player.combo*10; player.combo+=1; player.combo_t=180
                            floats.append(FloatText(f.x,f.y-50,f"+{100+player.combo*10} COMBO x{player.combo}"))
                            beep(800,100); shake=6
                            for _ in range(22): particles.append(Particle(f.x,f.y-10,(200,200,200),random.uniform(-3,3),random.uniform(-4,-1),40))
                            fires.append(Fire(random.randint(200,900),470))
            else: player.spray=False
            # extintor / agua
            for ex in exts[:]:
                if abs(ex[0]-player.x)<32 and abs(ex[1]-player.y)<40:
                    player.water=100; player.score+=20; floats.append(FloatText(ex[0],ex[1]-30,"+AGUA!")); exts.remove(ex); exts.append((random.randint(150,900),440)); beep(600,70)
            for c in coins[:]:
                if abs(c[0]-player.x)<28 and abs(c[1]-player.y)<30:
                    player.score+=30; coins.remove(c); coins.append((random.randint(150,900),random.choice([420,320,260])))
            for p in people:
                if not p.saved and abs(p.x-player.x)<32:
                    p.saved=True; player.saved+=1; player.score+=150; floats.append(FloatText(p.x,p.y-60,"SALVO! +150",GREEN)); beep(900,120)
                    people.append(Person(random.randint(200,900),470))
                    if player.saved%3==0: level=min(3,level+1); floats.append(FloatText(400,120,f"NIVEL {level}!",YELLOW))
            for f in fires:
                if abs(f.x-player.x)<30 and player.invul==0:
                    player.hp-=12; player.invul=50; shake=8; beep(200,150)
            if player.hp<=0: state="over"
            if player.water<=0: player.water=0
            # regen lenta
            player.water=min(100,player.water+0.05)
            elapsed=(pygame.time.get_ticks()-start)//1000; time_left=max(0,120-elapsed)
            if time_left==0: state="over"
            for pt in particles[:]:
                pt.update()
                if pt.life<=0: particles.remove(pt)
            for ft in floats[:]:
                ft.update()
                if ft.life<=0: floats.remove(ft)
            shake=max(0,shake-1)
            if random.random()<0.4 and fires:
                f=random.choice(fires); particles.append(Particle(f.x,f.y-20,ORANGE,random.uniform(-1,1),random.uniform(-3,-1),28,size=4))
        # DRAW
        sx=random.randint(-shake,shake) if shake else 0; sy=random.randint(-shake,shake) if shake else 0
        screen.fill((0,0,0))
        # desenha com offset de shake simples
        draw_bg(screen,frame,level)
        for px,py,pw,ph in platforms[1:]:
            pygame.draw.rect(screen,(70,70,90),(px,py,pw,ph),border_radius=8); pygame.draw.rect(screen,YELLOW,(px,py,pw,4),border_radius=4)
        pygame.draw.rect(screen,(50,50,60),(0,470,1000,90)); pygame.draw.rect(screen,YELLOW,(0,470,1000,6))
        # zona segura
        pygame.draw.rect(screen,WHITE,(15,400,110,68),border_radius=10); pygame.draw.rect(screen,RED,(60,420,20,20)); pygame.draw.rect(screen,RED,(52,428,36,5))
        screen.blit(font_s.render("ZONA SEGURA",True,DARK),(18,375))
        if state=="menu":
            pygame.draw.rect(screen,(0,0,0,180),(120,70,760,400),border_radius=24)
            screen.blit(font_big.render("🔥 CORRE BOMBEIRO V2 🔥",True,YELLOW),(170,110))
            for i,l in enumerate(["Pulo duplo, Dash com SHIFT, Jato com J/K","Plataformas, 3 niveis, combo e moedas","Salve 3 pessoas = sobe de nivel","ENTER = Jogar  |  P = Pausa  |  R = Recomecar"]):
                screen.blit(font.render(l,True,WHITE),(200,210+i*38))
        elif state=="pause":
            screen.blit(font_big.render("PAUSADO - P p/ voltar",True,WHITE),(260,240))
        elif state=="play":
            for f in fires: f.draw(screen)
            for p in people:
                if not p.saved: p.draw(screen)
            for ex in exts:
                pygame.draw.rect(screen,RED,(ex[0]-9,ex[1]-22,18,26),border_radius=5); pygame.draw.rect(screen,WHITE,(ex[0]-9,ex[1]-14,18,5))
                screen.blit(font_s.render("H2O",True,WHITE),(ex[0]-11,ex[1]-38))
            for c in coins:
                pygame.draw.circle(screen,YELLOW,(int(c[0]),int(c[1])),10); pygame.draw.circle(screen,(180,120,0),(int(c[0]),int(c[1])),10,2); screen.blit(font_s.render("$",True,(120,80,0)),(c[0]-4,c[1]-7))
            player.draw(screen,frame,player.spray)
            for pt in particles: pt.draw(screen)
            for ft in floats: ft.draw(screen)
            # HUD moderno
            pygame.draw.rect(screen,(0,0,0),(0,0,W,52))
            screen.blit(font.render(f"⭐ {player.score}",True,YELLOW),(14,14))
            screen.blit(font.render(f"❤️ {int(player.hp)}",True,RED),(180,14))
            screen.blit(font.render(f"👥 {player.saved}",True,GREEN),(320,14))
            screen.blit(font.render(f"NIVEL {level}",True,WHITE),(440,14))
            screen.blit(font.render(f"⏱ {time_left}s",True,WHITE),(580,14))
            if player.combo>1: screen.blit(font.render(f"COMBO x{player.combo}",True,ORANGE),(700,14))
            # barras
            pygame.draw.rect(screen,(60,60,60),(820,10,160,12),border_radius=6); pygame.draw.rect(screen,BLUE,(820,10,160*player.water/100,12),border_radius=6)
            pygame.draw.rect(screen,(60,60,60),(820,28,160,12),border_radius=6); pygame.draw.rect(screen,GREEN,(820,28,160*player.hp/100,12),border_radius=6)
            screen.blit(font_s.render("AGUA / VIDA",True,WHITE),(840,42))
        elif state=="over":
            pygame.draw.rect(screen,(0,0,0),(0,0,W,H))
            screen.blit(font_big.render("FIM DE JOGO!",True,YELLOW),(300,150))
            screen.blit(font.render(f"Pontos: {player.score}  |  Salvos: {player.saved}  |  Nivel: {level}",True,WHITE),(250,230))
            screen.blit(font.render("Aperte R para jogar de novo",True,WHITE),(330,290))
        pygame.display.flip(); clock.tick(60)
if __name__=="__main__": main()
