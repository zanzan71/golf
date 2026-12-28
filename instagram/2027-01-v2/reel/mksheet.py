import json
from scen import *
items=[]
for sid,st,txt in sprites():
    fam,wt,sz,lh,ls,w,lines,nw=ST[st]
    h=lh*lines+int(sz*0.45)+6
    import re
    t=re.sub(r"(\S*-\S*)", r'<span style="white-space:nowrap">\1</span>', fr(txt))
    items.append(dict(id=sid,st=st,txt=t,w=w+16,h=h))
# rangement en étagères : 2 colonnes de 960 par page de 992
pages=[]; col=0; x=0; y=0; rowh=0; page=0; PAD=10
for it in sorted(items,key=lambda d:-d["h"]):
    pass
pos={}
cur=[0,0,0,0]  # page,col,x,y
rowh=0
for it in items:
    if cur[2]+it["w"]>960:
        cur[2]=0; cur[3]+=rowh+PAD; rowh=0
    if cur[3]+it["h"]>992:
        cur[3]=0; cur[2]=0; rowh=0; cur[1]+=1
        if cur[1]==2: cur[1]=0; cur[0]+=1
    it.update(page=cur[0],x=cur[1]*960+cur[2],y=cur[3])
    cur[2]+=it["w"]+PAD; rowh=max(rowh,it["h"])
npages=max(i["page"] for i in items)+1
json.dump(items,open("sheet.json","w"),ensure_ascii=False,indent=0)
css=[]
for it in items:
    fam,wt,sz,lh,ls,w,lines,nw=ST[it["st"]]
    css.append(f'<div class="c p{it["page"]}" style="left:{it["x"]}px;top:{it["y"]}px;width:{it["w"]}px;height:{it["h"]}px"><div style="padding:3px 8px;font-family:{fam},monospace;font-weight:{wt};font-size:{sz}px;line-height:{lh}px;letter-spacing:{ls}em;width:{w}px;{"white-space:nowrap;" if nw else "text-wrap:balance;"}{"text-transform:uppercase;" if fam==GM else ""}">{it["txt"]}</div></div>')
html=f'''<!doctype html><html lang="fr"><head><meta charset="utf-8">
<link rel="stylesheet" href="https://api.fontshare.com/v2/css?f[]=general-sans@400,500,600&display=block">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Geist+Mono:wght@500&display=block">
<style>*{{margin:0;padding:0;box-sizing:border-box}}html,body{{background:#000;width:1920px;height:992px;overflow:hidden;color:#fff;-webkit-font-smoothing:antialiased}}
.c{{position:absolute;overflow:hidden;display:none}} .c.on{{display:block}} #r{{position:absolute;right:4px;bottom:2px;color:#000;font:10px monospace}}</style></head><body>
{"".join(css)}<div id="r">…</div>
<script>function show(){{const g=parseInt((location.hash||'#0').slice(1))||0;document.querySelectorAll('.c').forEach(e=>e.classList.toggle('on',e.classList.contains('p'+g)));}}
show();addEventListener('hashchange',show);
document.fonts.ready.then(()=>{{document.getElementById('r').textContent=(document.fonts.check('500 20px "General Sans"')&&document.fonts.check('600 20px "General Sans"')&&document.fonts.check('500 12px "Geist Mono"'))?'READY':'FONTFAIL';document.title=document.getElementById('r').textContent}});</script></body></html>'''
open("sprites.html","w").write(html)
print(len(items),"sprites,",npages,"pages")
