"""Единая геометрия архитектурных схем для отчёта и редактируемых слайдов."""
import json
from pathlib import Path
import subprocess
from html import escape
from PIL import Image, ImageDraw, ImageFont

DEST = Path('docs/figures')
W,H=1400,680

def build():
    DEST.mkdir(parents=True,exist_ok=True)
    diagrams=[]
    def new(name):
        d={'name':name,'width':W,'height':H,'boxes':[],'lines':[],'texts':[]};diagrams.append(d);return d
    def text(d,t,x,y,w,h,size=24,bold=False):
        d['texts'].append(dict(text=t,x=x,y=y,w=w,h=h,size=size,bold=bold))
    def box(d,id,t,x,y,w,h,kind='process',size=24):
        d['boxes'].append(dict(id=id,text=t,x=x,y=y,w=w,h=h,kind=kind,size=size))
    def flow(d,pts):d['lines'].append(dict(points=pts,arrow=True))
    a=new('idef0')
    box(a,'A0','Классифицировать\nлесной покров\nи предоставить прогноз',430,235,540,190,'function',32)
    text(a,'A0',895,382,60,30,24)
    text(a,'C1. Схема данных,\nдиапазоны и one-hot группы',350,35,390,75,25)
    text(a,'C2. Train/test, CV,\nверсия признаков и available_at',755,35,400,75,25)
    flow(a,[(550,115),(550,235)]);flow(a,[(845,115),(845,235)])
    text(a,'I1. Данные Covertype\nи HTML-описание UCI',25,240,325,75,25)
    text(a,'I2. Запрос: 54 признака\nлибо record_id',25,350,325,75,25)
    flow(a,[(355,278),(430,278)]);flow(a,[(355,385),(430,385)])
    flow(a,[(970,278),(1045,278)]);flow(a,[(970,385),(1045,385)])
    text(a,'O1. Класс лесного покрова\nи вероятности классов',1050,240,325,75,25)
    text(a,'O2. Модель, метрики\nи история признаков',1050,350,325,75,25)
    for target,center,label in [(460,340,'M1. Python,\nscikit-learn'),(620,580,'M2. PostgreSQL,\nRedis'),(780,820,'M3. Kafka'),(940,1060,'M4. FastAPI,\nDocker')]:
        flow(a,[(center,535),(center,495),(target,495),(target,425)])
        text(a,label,center-115,550,230,75,24)
    text(a,'A-0. Контекстная диаграмма',20,630,550,35,23)
    c=new('idef0_decomposition');c['height']=740
    for id,label,x in [('A1','Подготовить\nи обогатить\nданные',130),('A2','Обучить\nи оценить\nмодель',470),('A3','Сохранить\nи опубликовать\nпризнаки',810),('A4','Предоставить\nпрогноз',1150)]:
        box(c,id,label,x,300,220,130,'function',25)
        text(c,id,x+170,400,40,25,20)
    text(c,'C1. Схема, диапазоны, one-hot',40,5,600,35,23)
    text(c,'C2. Train/test, CV, версия, available_at',730,5,650,35,23)
    c['lines'].extend([{'points':[[190,50],[190,80],[1190,80]],'arrow':False},
                       {'points':[[1000,50],[1000,120],[280,120]],'arrow':False},
                       {'points':[[1000,120],[1300,120]],'arrow':False}])
    for pts in [[(190,80),(190,300)],[(870,80),(870,300)],[(1190,80),(1190,300)],
                [(280,120),(280,300)],[(580,120),(580,300)],[(970,120),(970,300)],[(1300,120),(1300,300)]]:flow(c,pts)
    flow(c,[(10,350),(130,350)]);text(c,'I1. Данные\nи HTML UCI',5,245,125,65,21)
    flow(c,[(350,350),(470,350)]);text(c,'выборки',355,310,110,35,21)
    flow(c,[(350,390),(390,390),(390,480),(790,480),(790,390),(810,390)]);text(c,'58 признаков',420,440,165,35,22)
    flow(c,[(690,350),(720,350),(720,210),(1260,210),(1260,300)]);text(c,'модель',1040,218,120,35,22)
    flow(c,[(720,210),(720,170),(1390,170)]);text(c,'O2',1335,128,55,35,23)
    flow(c,[(1030,390),(1060,390),(1060,170),(1390,170)]);text(c,'история',1075,250,105,35,22)
    flow(c,[(1030,350),(1150,350)]);text(c,'признаки',1030,305,120,35,21)
    flow(c,[(10,620),(1120,620),(1120,390),(1150,390)]);text(c,'I2. Запрос: признаки либо record_id',15,630,560,35,23)
    flow(c,[(1370,350),(1395,350)]);text(c,'O1',1330,255,60,35,22)
    for x,label in [(240,'M1, M2. Python,\nPostgreSQL'),(580,'M1. Python,\nscikit-learn'),(920,'M1–M3. Python,\nPostgreSQL, Redis, Kafka'),(1260,'M4. FastAPI,\nDocker')]:
        flow(c,[(x,550),(x,430)]);text(c,label,x-140,555,280,60,21)
    text(c,'A0. Декомпозиция функции A0 на A1–A4',15,695,750,35,23)
    b=new('dfd')
    for args in [
      ('E1','E1\nUCI Covertype',20,70,150,100,'external',23),
      ('P1','1.0\nПодготовка\nи обогащение',280,70,200,100,'process',23),
      ('D1','D1. PostgreSQL\nraw / cleaned / features\nenrichment',630,70,230,100,'store',22),
      ('P2','2.0\nОбучение\nи оценка',1020,70,170,100,'process',23),
      ('D2','D2\nМодель\nи метрики',1280,70,100,100,'store',22),
      ('P3','3.0\nSQL backfill',630,280,230,100,'process',24),
      ('D3','D3. PostgreSQL\nhistory + inbox',270,280,230,100,'store',24),
      ('P4','4.0\nПубликация',20,280,150,100,'process',23),
      ('D4','D4. Kafka\n3 partitions',20,510,150,100,'store',24),
      ('P5','5.0\nОбработка\nсобытий',270,510,230,100,'process',24),
      ('D5','D5. Redis\nOnline-признаки',650,510,230,100,'store',24),
      ('P6','6.0\nПолучение\nпрогноза',1020,510,180,100,'process',24),
      ('E2','E2\nАналитик',1230,345,150,100,'external',24),
    ]:box(b,*args)
    for pts in [
      [(170,120),(280,120)],[(480,120),(630,120)],[(860,120),(1020,120)],[(1190,120),(1280,120)],
      [(745,170),(745,280)],[(630,330),(500,330)],[(270,330),(170,330)],[(95,380),(95,510)],
      [(170,560),(270,560)],[(320,510),(320,380)],[(455,380),(455,510)],[(500,560),(650,560)],
      [(880,560),(1020,560)],[(1330,170),(1330,225),(1110,225),(1110,510)],
      [(1230,395),(1215,395),(1215,535),(1200,535)],[(1200,585),(1320,585),(1320,445)],
    ]:flow(b,pts)
    for args in [
      ('данные,\nHTML',175,65,100,50,21),('очищенные\nданные',490,65,130,50,21),('train / test',875,82,130,32,21),
      ('артефакты',1190,80,90,35,18),('58 признаков',760,210,165,36,23),('снимок',510,290,110,35,21),
      ('признаки',175,290,92,35,20),('события',105,425,120,35,22),('события',175,522,90,35,20),
      ('история,\ninbox',205,425,100,60,21),('последняя\nверсия',465,425,170,60,21),
      ('online-\nпризнаки',515,505,125,50,22),('54 признака',890,520,120,35,20),
      ('модель',1125,280,95,35,23),('запрос',1115,402,90,35,22),('прогноз',1205,595,105,35,22),
    ]:text(b,*args)
    text(b,'DFD уровня 1. Процессы 1.0–6.0, хранилища D1–D5, внешние сущности E1–E2',20,642,1360,30,22)
    for d in diagrams:
        (DEST/f'{d["name"]}.json').write_text(json.dumps(d,ensure_ascii=False,indent=2))
        render(d)

def render(d):
    scale=2
    canvas=Image.new('RGB',(d['width']*scale,d['height']*scale),'white');draw=ImageDraw.Draw(canvas)
    fonts={}
    for bold in [False,True]:
        fonts[bold]=subprocess.check_output(['fc-match','-f','%{file}', 'Times New Roman:style='+('Bold' if bold else 'Regular')],text=True).strip()
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{d["width"]}" height="{d["height"]}" viewBox="0 0 {d["width"]} {d["height"]}"><rect width="100%" height="100%" fill="white"/>']
    def line(points,width=2):
        draw.line([(int(x*scale),int(y*scale)) for x,y in points],fill='black',width=width*scale)
        svg.append('<polyline points="'+' '.join(f'{x},{y}' for x,y in points)+'" stroke="black" stroke-width="2" fill="none"/>')
    def text(t,x,y,w,h,size,bold=False):
        font=ImageFont.truetype(fonts[bold],int(size*scale));lines=t.split('\n');gap=size*1.1
        top=y+(h-len(lines)*gap)/2
        for i,s in enumerate(lines):
            bx=draw.textbbox((0,0),s,font=font);tw=(bx[2]-bx[0])/scale
            draw.text(((x+(w-tw)/2)*scale,(top+i*gap)*scale),s,font=font,fill='black')
            svg.append(f'<text x="{x+w/2}" y="{top+i*gap+size*.9}" font-family="Times New Roman" font-size="{size}" font-weight="'+('bold' if bold else 'normal')+'" text-anchor="middle" fill="black">'+escape(s)+'</text>')
    for l in d['lines']:
        line(l['points'])
        if not l['arrow']:continue
        x,y=l['points'][-1];px,py=l['points'][-2];dx=x-px;dy=y-py;norm=(dx*dx+dy*dy)**.5;ux,uy=dx/norm,dy/norm
        pts=[(x,y),(x-ux*12-uy*5,y-uy*12+ux*5),(x-ux*12+uy*5,y-uy*12-ux*5)]
        draw.polygon([(int(a*scale),int(b*scale)) for a,b in pts],fill='black')
        svg.append('<polygon points="'+' '.join(f'{a},{b}' for a,b in pts)+'" fill="black"/>')
    for b in d['boxes']:
        x,y,w,h=[b[k] for k in ('x','y','w','h')]
        if b['kind']=='store':
            line([(x,y),(x+w,y)]);line([(x,y+h),(x+w,y+h)]);line([(x,y),(x,y+h)])
        else:
            r=10 if b['kind']=='process' else 0
            draw.rounded_rectangle((x*scale,y*scale,(x+w)*scale,(y+h)*scale),radius=r*scale,fill='white',outline='black',width=2*scale)
            svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="white" stroke="black" stroke-width="2"/>')
        text(b['text'],x,y,w,h,b['size'])
    for t in d['texts']:text(t['text'],t['x'],t['y'],t['w'],t['h'],t['size'],t['bold'])
    svg.append('</svg>');(DEST/f'{d["name"]}.svg').write_text('\n'.join(svg))
    canvas.save(DEST/f'{d["name"]}.png',dpi=(250,250))

if __name__=='__main__':build()
