"""Medical and biology drawings: import with  from kit_medical import *  after  from kit import *

All take (c, x, y, scale...) and most take t for gentle movement. Diagrams for teaching, not to scale.
 fetus(c,x,y,k,r,t)  r=180 head down     uterus(c,x,y,k,t,sq,dil,eff,...)  sq squeeze 0-1, dil cm, eff 0-1, baby/plac/vag on or off
 woman(c,x,y,k,t)    pregnant, side view  brain  lungs(br=breath 0-1)  placenta  barrier (a wall down the middle, with a label)
 rbc(c,x,y,r,A,B,D,ghost)  red cell       ig, igm  antibodies          imm  immune cell with a face, awake 0/1
 frags  a cell breaking, u 0-1            drop  vial  syringe(fill 0-1) chrom  bact  muscle_cell(on 0-1)  ctg  scrolling strip  ambulance
"""
from kit import *
SK='#F4B79B'; DARK='#2B0710'; ROSE='#E08A8F'
RED='#D93A44'; AF='#7FC8E8'; BF='#9FE07A'; IGM='#B9A2F0'; IGG='#FF9A4D'
def grad(x,y,r,cs): return shade(x,y,r,cs)
def bact(c,x,y,s=1,r=0,col='#9FE07A',a=1,wig=0):
    with at(c,x,y,s,r):
        for k in(-1,1):
            q=skia.Path(); q.moveTo(22*k,0); q.cubicTo(32*k,-10+wig*5,38*k,12-wig*5,50*k,wig*6); c.drawPath(q,P(col,a*.8,'s',4))
        rr(c,-24,-12,48,24,12,P(mix(col,'#204010',.35),a)); rr(c,-20,-10,40,16,9,P(col,a)); circ(c,-8,-3,3,P('#FFFFFF',.7*a))
def fetus(c,x=0,y=0,k=1,r=180,t=0,skin=SK,face=True,mirror=1,a=1):
    """side view, drawn upright (head up, facing left), r=180 is head down"""
    dk=mix(skin,'#9B3F3A',.62); lt=mix(skin,'#FFFFFF',.28); br=1+.012*math.sin(t*2.2)
    with at(c,x,y,k,r,a):
        c.scale(mirror*br,br); c.translate(-20,-130)
        body=blob([(28,52),(92,92),(134,170),(130,254),(78,318),(8,322),(-36,282),(-44,214),(-40,150),(-30,96)])
        c.drawPath(body,P(dk,1,'s',9)); c.drawPath(body,grad(30,170,190,[lt,skin]))
        def limbs(L):
            for pts,w in L: c.drawPath(blob(pts,False),P(dk,1,'s',w+9))
            for pts,w in L: c.drawPath(blob(pts,False),P(skin,1,'s',w))
        kick=6*math.sin(t*1.3)
        limbs([([(66,280),(-20,258),(-92,228+kick)],62),([(-92,228+kick),(-66,288),(-34,334)],46),([(-34,336),(-78,346)],32)])
        # umbilicus side arm
        hd=skia.Path(); hd.addOval(skia.Rect.MakeLTRB(-88,-92,92,82))
        f=blob([(-84,-20),(-93,4),(-104,18),(-92,26),(-94,40),(-86,50),(-70,70),(-20,84),(10,60),(-20,-20)])
        for q in(f,hd): c.drawPath(q,P(dk,1,'s',9))
        c.drawPath(f,P(skin)); c.drawPath(hd,grad(-10,-30,130,[lt,skin]))
        limbs([([(44,120),(-10,172),(-58,146),(-76,106)],36)])
        if face:
            q=skia.Path(); q.moveTo(-66,4); q.quadTo(-56,14,-44,6); c.drawPath(q,P('#7A2E2E',1,'s',5))
            q=skia.Path(); q.moveTo(-88,44); q.quadTo(-80,48,-72,44); c.drawPath(q,P('#7A2E2E',.8,'s',4.5))
            circ(c,-54,34,13,P('#EE7F6B',.35))
            q=skia.Path(); q.addArc(skia.Rect.MakeLTRB(14,-6,44,34),150,250); c.drawPath(q,P(dk,1,'s',6))
def upath(w,sq,L,hw,ow,s=1):
    """half outline -> closed path. w = inset"""
    g=lambda x,y:((x*(1-.05*sq))*s,y+ (12*sq if y<0 else 0))
    R=[(0,-392+w),(150,-368+w*.95),(286,-262+w*.75),(362-w,-84),(352-w,90),(268-w*.95,238),(170-w*.75,322)]
    return [g(*p) for p in R]
def uterus(c,x,y,k=1,t=0,sq=0,dil=0,eff=0,sac=True,baby=True,plac=True,abr=0,twins=False,wide=1,soft=0,vag=True,plug=False,a=1,cxcol=None,bulge=0,glowc=None,babyk=1,bshift=0):
    L=175*(1-.82*eff); hw=7+dil*13.5; ow=108+dil*10+18*soft
    wall=46+15*sq
    with at(c,x,y,k,0,a):
        c.scale(wide,1)
        if glowc or sq>.03: glow(c,0,-20,560,glowc or BAD,.30*max(sq,.5 if glowc else 0))
        Y=338
        if vag:
            for s in(-1,1):
                q=blob([(s*150,Y-10),(s*168,Y+L*.6),(s*132,Y+L+70),(s*96,Y+L+190),(s*92,Y+L+280)],False)
                p=skia.Paint(AntiAlias=True,Style=skia.Paint.kStroke_Style,StrokeWidth=34,StrokeCap=skia.Paint.kRound_Cap,Shader=skia.GradientShader.MakeLinear([(0,Y),(0,Y+L+270)],[hx('#B24A59'),hx('#B24A59',0)]))
                c.drawPath(q,p)
        R=upath(0,sq,0,0,0); out=R+[(ow+22,Y+18),(ow,Y+L*.55),(ow-6,Y+L-14),(ow-34,Y+L+4)]
        o=skia.Path(); full=out+[(-px,py) for px,py in reversed(out[1:])] if out[0][0]==0 else out
        c.drawPath(blob(full),grad(-90,-160,760,['#E58088','#B63F54','#7E1F36']))
        # muscle striations
        for i in range(3):
            I=upath(12+i*11,sq,0,0,0); c.drawPath(blob([(-a_,b) for a_,b in reversed(I[1:])]+I,False),P('#FFD0C8',.16+.12*sq,'s',2.5))
        cc=cxcol or mix('#F0A39F','#F7C7B4',soft)
        cv=[(70,Y-10),(ow-2,Y+14),(ow-12,Y+L*.55),(ow-18,Y+L-16),(ow-44,Y+L-6),(hw,Y+L-2),(hw,Y-10)]
        # cavity
        I=upath(wall,sq,0,0,0); m=max(hw,16)
        cav=I+[(76,Y-2),(m,Y+10)]
        cavp=blob([(-px,py) for px,py in reversed(cav[1:])]+cav)
        memb=blob([(-px,py) for px,py in reversed(cav[1:])]+cav,not(dil>.4))
        rr(c,-hw-6,Y-6,2*hw+12,L+6,4,P('#3A0A18'))
        for s in(-1,1):
            q=blob([(s*px,py) for px,py in cv]); c.drawPath(q,P(cc)); c.drawPath(q,P('#8E2C3F',.55,'s',4))
        c.drawPath(cavp,grad(-60,-120,520,['#FFE9D8','#F9CDB4','#EFA893']))
        if sac: c.save(); 
        if plac:
            pl=blob([(60,-338),(170,-300),(258,-200),(300,-90),(262,-70),(196,-150),(130,-226),(50,-282)])
            with at(c,-26*abr,30*abr,1,-3*abr):
                c.drawPath(pl,P('#6B0F22',1,'s',10)); c.drawPath(pl,grad(200,-200,170,['#B12A45','#8A1730']))
                for u,v in((96,-296),(158,-256),(206,-204),(246,-142)): circ(c,u,v,17,P('#D24A62',.5))
            if abr>0:
                bl=blob([(66,-344),(180,-304),(270,-204),(312,-92),(284,-92),(226,-196),(150,-272),(60,-318)])
                c.save(); c.clipPath(cavp,True); c.drawPath(bl,P('#D3122B',abr)); c.restore()
        if baby:
            def cord(x1,y1,x2,y2):
                q=skia.Path(); q.moveTo(x1,y1); q.cubicTo(x1+40,y1+150,x2+150,y2+90,x2,y2); c.drawPath(q,P('#A8324A',1,'s',17)); c.drawPath(q,P('#F0A0A0',1,'s',7))
            if twins:
                cord(200,-150,60,-40); fetus(c,-104+bshift,40,.80*babyk,180,t); fetus(c,112,-24,.74*babyk,4,t+2,mix(SK,'#E08E72',.35),mirror=-1)
            else:
                cord(196,-150,70,-40); fetus(c,-6+bshift,14+6*math.sin(t*.9)+bulge*40,1.10*babyk,180,t)
        if sac:
            c.restore()
            c.drawPath(memb,P('#FFFFFF',.55,'s',5))
            if dil>.4:
                d=min(L*.62,20+hw*.9)*clamp((dil-.4)/.8); q=skia.Path(); q.moveTo(-hw,Y+4); q.cubicTo(-hw,Y+d*1.3,hw,Y+d*1.3,hw,Y+4); q.close()
                f=skia.Path(); f.addRect(skia.Rect.MakeLTRB(-hw-1,Y-8,hw+1,Y+6)); c.drawPath(q,P('#F6BFA6')); c.drawPath(f,P('#F6BFA6'))
                q=skia.Path(); q.moveTo(-hw,Y+4); q.cubicTo(-hw,Y+d*1.3,hw,Y+d*1.3,hw,Y+4); c.drawPath(q,P('#FFFFFF',.6,'s',5))
        if plug:
            rr(c,-hw-3,Y+10,2*hw+6,L-20,8,P('#CFE9C8',.95))
    return dict(Y=y+338*k,L=L*k,hw=hw*k,ow=ow*k)
def ctg(c,x,y,w,h,t,amp=1,period=5.0,col=KEY,speed=1.0,a=1,n=400,base=.86):
    """uterine tone strip scrolling"""
    q=skia.Path()
    for i in range(n):
        u=i/(n-1); tt=t*speed-(1-u)*period*2.5
        ph=(tt/period)%1; b=math.exp(-((ph-.5)/.13)**2); v=base-.72*b*amp+.012*math.sin(tt*9)+.01*math.sin(tt*23)
        (q.moveTo if i==0 else q.lineTo)(x+u*w,y+v*h)
    c.drawPath(q,P(col,a,'s',6)); return (lambda ph:math.exp(-((ph-.5)/.13)**2))(((t*speed)/period)%1)
def muscle_cell(c,x,y,L,h,on=0,a=1,r=0):
    with at(c,x,y,1,r):
        l=L*(1-.2*on); hh=h*(1+.3*on)
        q=skia.Path(); q.moveTo(-l/2,0); q.cubicTo(-l*.25,-hh*.72,l*.25,-hh*.72,l/2,0); q.cubicTo(l*.25,hh*.72,-l*.25,hh*.72,-l/2,0)
        c.drawPath(q,P(mix('#A5455A','#FF8A6E',on),a)); c.drawPath(q,P(mix('#D98892','#FFE0B0',on),a,'s',4)); c.drawOval(skia.Rect.MakeLTRB(-30,-hh*.17,30,hh*.17),P('#5B1428',.75*a))
def syringe(c,x,y,s=1,fill=1,col=GOOD,a=1):
    with at(c,x,y,s,0,a):
        rr(c,-60,-20,110,40,8,P('#FFFFFF',.22)); rr(c,-60+110*(1-fill),-16,110*fill,32,5,P(col)); rr(c,-60,-20,110,40,8,P(TEXT,1,'s',4))
        line(c,50,0,92,0,P(TEXT,1,'s',4)); line(c,-60,0,-86,0,P(TEXT,1,'s',7)); line(c,-88,-20,-88,20,P(TEXT,1,'s',7))
def brain(c,x,y,s=1,col='#F2A7B4',a=1):
    with at(c,x,y,s,0,a):
        b=blob([(-90,10),(-96,-40),(-60,-84),(0,-94),(60,-80),(94,-34),(86,20),(44,44),(20,40),(-10,54),(-56,46)])
        c.drawPath(b,P(col)); c.drawPath(b,P('#8E3A55',1,'s',6))
        for pp in([(-70,-30),(-40,-50),(-30,-20),(-52,4)],[(-20,-80),(-6,-46),(20,-56),(30,-24)],[(70,-40),(46,-30),(56,0),(30,14)],[(-20,20),(0,-4),(16,12)]): c.drawPath(blob(pp,False),P('#8E3A55',.8,'s',6))
        st=blob([(24,38),(50,44),(44,92),(24,92)]); c.drawPath(st,P(mix(col,'#8E3A55',.3))); c.drawPath(st,P('#8E3A55',1,'s',5))
def woman(c,x,y,k=1,t=0,a=1,dress='#8C2B49',scarf='#E9CFC2'):
    """pregnant woman, side view facing right, hijab"""
    with at(c,x,y,k,0,a):
        b=1+.008*math.sin(t*1.6)
        d=blob([(-52,-250),(-86,-130),(-92,40),(-118,260),(-150,520),(130,520),(104,300),(150,170),(182,60),(150,-52),(74,-126),(48,-236)])
        c.save(); c.scale(b,1); c.drawPath(d,grad(60,40,480,[mix(dress,'#FFFFFF',.22),dress,mix(dress,'#1E050C',.45)])); c.restore()
        # neck/face
        f=blob([(-22,-440),(34,-446),(62,-412),(66,-384),(80,-362),(64,-352),(64,-334),(50,-314),(14,-306),(-26,-340)])
        c.drawPath(f,P('#F0B597'))
        q=skia.Path(); q.moveTo(36,-388); q.quadTo(46,-380,56,-388); c.drawPath(q,P('#5A2020',1,'s',5))
        q=skia.Path(); q.moveTo(32,-408); q.quadTo(44,-416,56,-408); c.drawPath(q,P('#5A2020',1,'s',4))
        q=skia.Path(); q.moveTo(46,-340); q.quadTo(54,-342,60,-346); c.drawPath(q,P('#A8433F',1,'s',5))
        h=blob([(30,-452),(-20,-478),(-76,-440),(-90,-370),(-74,-290),(-96,-220),(-60,-168),(20,-160),(72,-214),(60,-286),(18,-306),(2,-350),(12,-410)])
        c.drawPath(h,grad(-40,-380,300,['#FFF3EA',scarf,mix(scarf,'#9B5560',.4)]))
        for pp in([(-60,-420),(-40,-330),(6,-268),(56,-250)],[(-80,-330),(-50,-262),(0,-222),(58,-216)]): c.drawPath(blob(pp,False),P('#A9707A',.5,'s',4))
        # arm on belly
        ar=blob([(-34,-140),(-66,-30),(-20,70),(86,96)],False)
        c.drawPath(ar,P(mix(dress,'#1E050C',.5),1,'s',66)); c.drawPath(ar,P(mix(dress,'#FFFFFF',.12),1,'s',56))
        c.drawPath(blob([(92,96),(122,92),(146,80)],False),P('#F0B597',1,'s',34))
def lungs(c,x,y,s=1,col='#F2A7B4',a=1,br=0):
    with at(c,x,y,s,0,a):
        for m in(-1,1):
            c.save(); c.scale(m*(1+.05*br),1+.03*br)
            q=blob([(16,-40),(40,-82),(76,-66),(98,0),(100,66),(60,72),(22,48)]); c.drawPath(q,P(col)); c.drawPath(q,P('#8E3A55',1,'s',6)); c.drawPath(blob([(4,-40),(26,-20),(56,14)],False),P('#8E3A55',.8,'s',6)); c.restore()
        line(c,0,-100,0,-40,P('#8E3A55',1,'s',12))
def ambulance(c,x,y,s=1,a=1):
    with at(c,x,y,s,0,a):
        rr(c,-110,-60,140,100,14,P(TEXT)); q=blob([(30,-34),(66,-34),(96,0),(104,40),(30,40)]); c.drawPath(q,P(SOFT)); rr(c,44,-22,34,26,6,P('#6B8FA8'))
        for u in(-62,58): circ(c,u,44,22,P(DARK)); circ(c,u,44,10,P(MUTE))
        rr(c,-60,-34,14,44,3,P(BAD)); rr(c,-75,-19,44,14,3,P(BAD)); rr(c,-10,-74,26,14,5,P(BAD))
def placenta(c,x,y,s=1):
    with at(c,x,y,s,-20): c.drawPath(blob([(-110,-20),(-60,-52),(20,-56),(100,-30),(112,14),(40,40),(-60,42)]),P('#B12A45')); c.drawPath(blob([(-110,-20),(-60,-52),(20,-56),(100,-30),(112,14),(40,40),(-60,42)]),P('#5A0C1C',1,'s',7)); [circ(c,u,v,14,P('#D24A62')) for u,v in((-60,-6),(-14,-20),(34,-16),(78,-4))]; c.drawPath(blob([(0,40),(10,80),(-20,110)],False),P('#F0A0A0',1,'s',12))
def rbc(c,x,y,r=60,A=0,B=0,D=0,a=1,ghost=0,rot=0,col=RED):
    if a<=0: return
    with at(c,x,y,r/100,rot,a):
        n=8
        for i in range(n):
            an=i*2*math.pi/n+.2; f=A if (i%2==0 or not B) else 0; g=B if (i%2==1 or not A) else 0
            if f>0: line(c,math.cos(an)*92,math.sin(an)*92,math.cos(an)*122,math.sin(an)*122,P(AF,f,'s',7)); circ(c,math.cos(an)*128,math.sin(an)*128,16*f,P(AF))
            if g>0:
                line(c,math.cos(an)*92,math.sin(an)*92,math.cos(an)*118,math.sin(an)*118,P(BF,g,'s',7))
                with at(c,math.cos(an)*126,math.sin(an)*126,g,math.degrees(an)+90): p=skia.Path(); p.moveTo(-20,14); p.lineTo(20,14); p.lineTo(0,-22); p.close(); c.drawPath(p,P(BF))
        k=mix(col,'#EBD9D6',ghost); al=1-.72*ghost
        circ(c,0,0,100,skia.Paint(AntiAlias=True,Shader=skia.GradientShader.MakeRadial((-25,-30),130,[hx(mix(k,'#FFFFFF',.38),al),hx(k,al),hx(mix(k,'#4A0614',.35*(1-ghost)),al)])))
        circ(c,4,6,50,skia.Paint(AntiAlias=True,Shader=skia.GradientShader.MakeRadial((4,6),52,[hx(mix(k,'#4A0614',.42*(1-ghost)),al),hx(mix(k,'#4A0614',.1),0)])))
        circ(c,0,0,98,P(mix('#6B0C1C','#EBD9D6',ghost),1-.45*ghost,'s',5))
        if D>0:
            for i in range(6): an=i*2*math.pi/6+.5; dgem(c,math.cos(an)*74,math.sin(an)*74,17*D)
def dgem(c,x,y,r,a=1):
    p=skia.Path(); p.moveTo(x,y-r); p.lineTo(x+r*.85,y); p.lineTo(x,y+r); p.lineTo(x-r*.85,y); p.close(); c.drawPath(p,P(KEY,a)); c.drawPath(p,P('#7A4A00',a,'s',max(2,r*.16)))
def ig(c,x,y,s=1,rot=0,col=IGG,a=1):
    if a<=0: return
    with at(c,x,y,s,rot,a):
        for w,cc in((19,mix(col,DARK,.55)),(12,col)):
            line(c,0,40,0,2,P(cc,1,'s',w)); line(c,0,0,-27,-34,P(cc,1,'s',w)); line(c,0,0,27,-34,P(cc,1,'s',w))
def igm(c,x,y,s=1,rot=0,a=1):
    if a<=0: return
    with at(c,x,y,s,rot,a):
        for i in range(5):
            an=i*72; c.save(); c.rotate(an); ig(c,0,-74,1.0,0,IGM); c.restore()
        circ(c,0,0,30,P(IGM,1,'s',10))
def imm(c,x,y,r=70,t=0,awake=1,a=1,col='#D9C6F5',rec=None):
    """immune / memory cell with a face"""
    if a<=0: return
    with at(c,x,y,r/70*(1+.015*math.sin(t*2)),0,a):
        if rec:
            for i in range(8): an=i*45; c.save(); c.rotate(an); ig(c,0,-88,.42,0,rec); c.restore()
        pts=[(math.cos(i*.7854)*(70+4*math.sin(t*1.7+i*2)),math.sin(i*.7854)*(70+4*math.sin(t*1.7+i*2))) for i in range(8)]
        q=blob(pts); c.drawPath(q,P(mix(col,'#3A1A5A',.6),1,'s',8)); c.drawPath(q,grad(-20,-24,100,[mix(col,'#FFFFFF',.4),col]))
        circ(c,0,14,38,P('#9A7FD0',.55))
        for m in(-1,1):
            if awake>.5: circ(c,m*20,-14,11,P('#FFFFFF')); circ(c,m*20+2,-13,6,P(DARK))
            else: qq=skia.Path(); qq.moveTo(m*20-11,-14); qq.quadTo(m*20,-5,m*20+11,-14); c.drawPath(qq,P(DARK,1,'s',5))
        qq=skia.Path(); qq.moveTo(-10,14); qq.quadTo(0,14+(10 if awake>.5 else 4),10,14); c.drawPath(qq,P(DARK,1,'s',5))
def frags(c,x,y,r,u,a=1,col=RED,seed=1):
    """cell broken in pieces, u 0..1"""
    rnd=random.Random(seed)
    for i in range(9):
        an=i*.7+rnd.random()*.5; d=r*(.35+u*1.5*rnd.uniform(.6,1.1)); rr_=r*rnd.uniform(.16,.32)
        with at(c,x+math.cos(an)*d,y+math.sin(an)*d+18*u*u,1,u*200*rnd.uniform(-1,1),a*(1-.75*u)): c.drawPath(blob([(-rr_,-rr_*.6),(rr_*.6,-rr_),(rr_,rr_*.5),(-rr_*.3,rr_)]),P(col))
def barrier(c,t,a=1,y0=236,y1=900,x=960,lab='Placenta'):
    with at(c,0,0,1,0,a):
        n=9; h=(y1-y0)/n
        L=[(x-34-(16 if i%2 else 0)+3*math.sin(t+i),y0+i*h) for i in range(n+1)]; R=[(x+34+(16 if i%2 else 0)+3*math.sin(t+i+1),y0+i*h) for i in range(n,-1,-1)]
        q=blob(L+R); c.drawPath(q,P('#5A0C1C',1,'s',10)); c.drawPath(q,skia.Paint(AntiAlias=True,Shader=skia.GradientShader.MakeLinear([(x-50,0),(x+50,0)],[hx('#8A1730'),hx('#D2506A')])))
        for i in range(n): circ(c,x+(8 if i%2 else -8),y0+(i+.5)*h,11,P('#F2A0A8',.35))
        if lab: 
            c.save(); c.translate(x+13,(y0+y1)/2); c.rotate(-90); text(c,lab,0,0,42,TEXT,'F800','c'); c.restore()
def drop(c,x,y,r,col='#E0203A',a=1,hl=1):
    with at(c,x,y,r/50,0,a): c.drawPath(blob([(0,-62),(30,-8),(38,24),(0,54),(-38,24),(-30,-8)]),P(col)); circ(c,-12,18,8,P('#FFFFFF',.5*hl))
def vial(c,x,y,s=1,fill=1,a=1,lab='dose'):
    with at(c,x,y,s,0,a):
        rr(c,-26,-96,52,26,6,P(SOFT)); rr(c,-18,-72,36,20,3,P('#FFFFFF',.5)); rr(c,-46,-56,92,150,16,P('#FFFFFF',.2)); h=138*fill; rr(c,-40,88-h,80,h,12,P(GOOD)); rr(c,-46,-56,92,150,16,P(TEXT,1,'s',5)); rr(c,-46,-6,92,44,0,P(TEXT)); text(c,lab,0,26,27,DARK,'F800','c')
def chrom(c,x,y,s,col,band=None,bc=KEY,a=1,horiz=False):
    """X-shaped chromosome, band = (arm,'p'/'q', frac)"""
    with at(c,x,y,s,0,a):
        for m in(-1,1):
            for up,L in((-1,92),(1,130)):
                q=blob([(m*4,0),(m*20,up*L*.4),(m*26,up*L)],False); c.drawPath(q,P(mix(col,DARK,.45),1,'s',42)); c.drawPath(q,P(col,1,'s',33))
                if band and ((band[0]=='p')==(up<0)): f=band[1]; line(c,m*lerp(4,26,f)-15,up*L*f,m*lerp(4,26,f)+15,up*L*f,P(bc,1,'s',13))
        circ(c,0,0,15,P(mix(col,DARK,.3)))
