import json, sys, re
from playwright.sync_api import sync_playwright
APPS={'portugues':'bad71f4a4aaf17859cea36979463e056838e298e','matematica':'691b779fdc5e07ab89f630a59c582f67ab6f7814'}
PJS=open('/home/claude/work/voz/pieces.js').read()+';window.vozPieces=vozPieces;window.vozKey=vozKey;'
HARV=r'''
() => {
  const out=new Set(); const seen=new WeakSet();
  const walk=(v,d)=>{ if(d>12||v==null) return;
    if(typeof v==='string'){ out.add(v); return; }
    if(typeof v!=='object') return; if(seen.has(v)) return; seen.add(v);
    if(Array.isArray(v)) v.forEach(x=>walk(x,d+1)); else Object.values(v).forEach(x=>walk(x,d+1)); };
  const names=window.__NAMES__;
  for(const n of names){ try{ walk(eval(n),0); }catch(e){} }
  // literais do código
  const src=[...document.scripts].map(s=>s.textContent).join('\n');
  const re=/'((?:[^'\\\n]|\\.)*)'|"((?:[^"\\\n]|\\.)*)"/g; let m;
  while((m=re.exec(src))){ const s=(m[1]??m[2]); if(/[a-záéíóúãõç]{2}/i.test(s) && !/[{}<>=#$|\\]/.test(s)) out.add(s.replace(/\\'/g,"'")); }
  const extra=window.__EXTRA__||[]; extra.forEach(s=>out.add(s));
  try{ if(typeof ALL!=='undefined'){ for(const q of ALL){ const opts=q.t==='mc'?[q.a].concat(q.w||[]):[];
     out.add((q.ctx?q.ctx+'. ':'')+q.q+(q.t==='mc'?' ... As opções são: '+opts.map(o=>String(o).replace(/[.!?]$/,'')).join('. Ou: ')+'.':q.t==='tf'?' ... Verdadeiro ou falso?':' ... Escreva a resposta.'));
     const corr=q.t==='tf'?(q.a?'Verdadeiro':'Falso'):(q.t==='w'?q.a[0]:q.a);
     for(const sd of SAID) out.add(sd+' '+q.e); out.add('A resposta certa é: '+corr+'. '+q.e); out.add('Quase! Faltou ou sobrou acento. '+q.e);} } }catch(e){ window.__ERR__=String(e) }
  try{ if(typeof ALLQ!=='undefined'){ for(const q of Object.values(ALLQ)){ out.add(q.t==='mc'?q.q+' As opções são: '+q.o.join('; ')+'.':q.q);
     const right=q.t==='mc'?'A resposta é: '+q.o[0]+'.':q.t==='tf'?'É '+(q.a?'VERDADEIRO':'FALSO')+'.':null;
     out.add('Quase! '+(right?right+' ':'')+q.e); if(q.a!=null&&q.t!=='mc'&&q.t!=='tf') out.add('Quase! A resposta é: '+q.a+'. '+q.e); } } }catch(e){ window.__ERR__=String(e) }
  const keys=new Set();
  for(const s of out){ let sp; try{ sp=spoken(s);}catch(e){continue} vozPieces(sp).forEach(k=>keys.add(k)); }
  return {keys:[...keys], n:out.size, err:window.__ERR__||'', has:[typeof ALL, typeof ALLQ, typeof UNITS]};
}
'''
NAMES={'portugues':['M','T','W','UNITS','LV','ALL','SAID','PR','R','Q','CH','RES','AU'],
       'matematica':['LV','SH','SC','MOND','CH1','UNITS','RZ','ALLQ','PRAISE','SUM']}
def extra(app):
    e=[]
    for nm in ['Francisca','Thalita']:
        e.append(f'Oi, Lorenzo! Eu sou a {nm}. Vamos estudar {"português" if app=="portugues" else "Matemática"} juntos para você tirar nota dez!')
    e += ['A resposta certa é: Verdadeiro.','A resposta certa é: Falso.','Verdadeiro.','Falso.','Verdadeiro ou falso?','Escreva a resposta.','As opções são:','Ou:']
    for t in list(range(3,13))+[15,16,20]:
        for k in range(0,t+1): e.append(f'Você acertou {k} de {t}.')
    return e
res={}
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--ignore-certificate-errors'],proxy={'server':'http://127.0.0.1:42739','bypass':'127.0.0.1,localhost'})
    for app,c in APPS.items():
        pg=b.new_page()
        pg.add_init_script(f'window.__NAMES__={json.dumps(NAMES[app])};window.__EXTRA__={json.dumps(extra(app))};'+PJS)
        B=f'https://cdn.jsdelivr.net/gh/smduarte1977/lorenzo-kart@{c}/estudos/{app}/'
        html=open(f'/home/claude/work/src/{app}.html').read().replace('<head>','<head><base href="'+B+'">',1).replace('<script>\n{\n','<script>\n',1).replace('home();\n}\n</script>','home();\n</script>',1)
        open(f'/home/claude/work/voz/site/{app}.html','w').write(html)
        pg.goto(f'http://127.0.0.1:8765/{app}.html',wait_until='domcontentloaded',timeout=60000)
        pg.wait_for_timeout(2500)
        rr=pg.evaluate(HARV); keys=rr['keys']; print(app, rr['n'], rr['err'], rr['has'])
        res[app]=sorted(keys)
        print(app,len(keys),sum(len(k) for k in keys),'chars')
    b.close()
json.dump(res,open('/home/claude/work/voz/keys.json','w'),ensure_ascii=False,indent=0)
