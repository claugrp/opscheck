import sys
sys.path.insert(0, "/home/hatch/workspace/goals/b-squeda-diaria-de-empleo-python/files/opscheck/src")
from datetime import date
from pathlib import Path
from opscheck.importer import importar_csv_bytes
from PIL import Image, ImageDraw, ImageFont
base=Path("/home/hatch/workspace/goals/b-squeda-diaria-de-empleo-python/files/opscheck")
r=importar_csv_bytes((base/"data/expediciones_ejemplo.csv").read_bytes(), hoy=date(2026,12,18))
inc=r.incidencias; err=r.errores_validacion; altas=[p for p in inc if p.severidad.value=="alta"]
W,H=1200,760
img=Image.new("RGB",(W,H),(15,20,25)); d=ImageDraw.Draw(img)
F="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"; B="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def f(sz,bold=False): return ImageFont.truetype(B if bold else F,sz)
d.text((48,36),"OpsCheck",font=f(40,True),fill=(232,237,242))
d.text((48,88),"Control de expediciones e incidencias · datos sintéticos",font=f(20),fill=(159,176,192))
cards=[(len(r.expediciones),"Expediciones"),(len(err),"Errores de validación"),(len(inc),"Incidencias"),(len(altas),"Incidencias altas")]
for i,(n,label) in enumerate(cards):
    x=48+i*278
    d.rounded_rectangle([x,140,x+258,260],radius=14,fill=(23,30,38),outline=(38,49,61),width=2)
    d.text((x+20,158),str(n),font=f(46,True),fill=(255,107,94) if i==3 else (232,237,242))
    d.text((x+20,218),label,font=f(18),fill=(159,176,192))
d.text((48,292),"Incidencias operativas del lote de ejemplo (2026-12-18)",font=f(24,True),fill=(232,237,242))
y=340
for p in inc:
    d.rounded_rectangle([48,y,1152,y+62],radius=10,fill=(23,30,38),outline=(38,49,61))
    col=(255,107,94) if p.severidad.value=="alta" else (245,197,24)
    d.text((68,y+18),p.expedicion_id,font=f(20,True),fill=(232,237,242))
    d.text((210,y+18),p.severidad.value.upper(),font=f(18,True),fill=col)
    d.text((320,y+18),p.codigo,font=f(19),fill=(245,197,24))
    d.text((620,y+18),p.mensaje[:58],font=f(18),fill=(159,176,192))
    y+=76
d.text((48,H-44),"Resumen visual generado desde los datos reales del CSV de ejemplo; panel interactivo en GET /",font=f(16),fill=(159,176,192))
out=base/"docs/capturas/panel-resumen.png"; img.save(out); print(out, out.stat().st_size)
