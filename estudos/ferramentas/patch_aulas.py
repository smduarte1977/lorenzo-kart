"""Acrescenta a tela 'Aulas narradas' (vídeos aulas/aN.mp4) a um app de estudo.
Uso: python3 patch_aulas.py index.html app(ingles|portugues) 'ic|nome|m:ss;...'
"""
import sys, json
path, app, spec = sys.argv[1], sys.argv[2], sys.argv[3]
AU = [x.split('|') for x in spec.split(';')]
s = open(path, encoding='utf8').read()
if 'id="aulas"' in s:
    raise SystemExit('já tem aulas')

def rep(a, b, count=1):
    global s
    n = s.count(a)
    assert n == count, (n, a[:70])
    s = s.replace(a, b)

css = '''.unit.aulas{background:linear-gradient(90deg,#d6ecff,#ffffff);box-shadow:0 4px 0 #8fc3ef}.unit.aulas .ic{background:#b9dcff}
#aulas .au{padding:0 14px 30px;display:flex;flex-direction:column;gap:10px}
#aulas video{width:100%;max-height:62vh;background:#000;border-radius:18px;aspect-ratio:9/16;object-fit:contain}
.aurun{display:block;width:100%;border:0;border-radius:16px;padding:14px;font:inherit;font-weight:700;font-size:18px;background:#2bb24c;color:#fff;box-shadow:0 4px 0 #1b7a33}
.aurun.go{animation:aupulse 1s ease-in-out infinite}
@keyframes aupulse{50%{transform:scale(1.04)}}
.auc{display:flex;align-items:center;gap:10px;background:#fff;color:#1d1a24;border:2px solid #e3dccf;border-radius:14px;padding:10px 12px;text-align:left;width:100%;font:inherit;font-size:16px}
.auc b{flex:1}.auc span{color:#6c6577;font-size:14px}.auc.on{border-color:#2f8cff;background:#e8f3ff}
</style>'''
rep('</style>', css)

sec = '''<section class="screen" id="aulas">
<div class="lhead"><button class="x" id="auBack" aria-label="Voltar">←</button><h2 style="margin:0;font-size:22px">📺 Aulas narradas</h2></div>
<div class="au"><video id="auVid" controls playsinline preload="metadata"></video><button class="aurun" id="auRun"></button><div id="auList"></div></div>
</section>
<section class="screen" id="result">'''
rep('<section class="screen" id="result">', sec)

btn = "`<button class=\"unit aulas\" data-u=\"aulas\"><span class=\"ic\">📺</span><span class=\"tx\"><div class=\"nm\">Aulas narradas</div><div class=\"sb\">${AU.length} aulas com a professora · ${Object.keys(P.auSeen||{}).length}/${AU.length} assistidas${P.auI?' · continuar da aula '+(P.auI+1):''}</div></span></button>`"
if app == 'ingles':
    rep('''let h=`<div class="sec">Comece por aqui</div>''', '''let h=`<div class="sec">Comece por aqui</div>`+''' + btn + '''+`''')
else:
    rep('''  h+=`<div class="sec">🎬 Resumão em vídeo</div>''', '''  h+=`<div class="sec">📺 Aulas narradas</div>`+''' + btn + ''';
  h+=`<div class="sec">🎬 Resumão em vídeo</div>''')

rep("const u=b.dataset.u;", "const u=b.dataset.u;if(u==='aulas'){openAU(P.auI||0);return}")

js = '''/* ---------- aulas narradas (vídeo) ---------- */
const AU=''' + json.dumps(AU, ensure_ascii=False) + ''';
let auI=0;const auV=$('#auVid');
function auStop(){try{if(typeof stopVoice==='function')stopVoice();else speechSynthesis.cancel()}catch(e){}}
function auList(){const sn=P.auSeen||{};$('#auList').innerHTML=AU.map((c,i)=>`<button class="auc${i===auI?' on':''}" data-c="${i}">${c[0]} <b>${i+1}. ${esc(c[1])}</b><span>${sn[i]?'✅ ':''}${c[2]}</span></button>`).join('')}
function auLoad(i,play){auI=i;P.auI=i;save();auV.src='aulas/a'+i+'.mp4';const r=$('#auRun');r.classList.remove('go');r.textContent='🏎️ Fazer a corrida: '+AU[i][1];auList();if(play){const p=auV.play();if(p&&p.catch)p.catch(()=>{})}}
function openAU(i){auStop();show('aulas');auLoad(Math.min(i,AU.length-1),true)}
$('#auList').addEventListener('click',e=>{const b=e.target.closest('[data-c]');if(b)auLoad(+b.dataset.c,true)});
auV.addEventListener('ended',()=>{P.auSeen=P.auSeen||{};if(!P.auSeen[auI]){P.auSeen[auI]=1;P.xp+=20}P.auI=auI<AU.length-1?auI+1:0;save();auList();$('#auRun').classList.add('go');try{sWin()}catch(e){}});
$('#auRun').addEventListener('click',()=>{auV.pause();const un=UNITS[auI];start({mode:'lesson',unit:un,name:un.nm,qs:take(un.pool,10)})});
$('#auBack').addEventListener('click',()=>{auV.pause();home()});
'''
# antes do "corrida"/start: coloca no fim do bloco de script principal (antes do último '}\n</script>')
i = s.rfind('</script>')
j = s.rfind('home();', 0, i)
assert j > 0 and i - j < 30, 'fim do script inesperado'
s = s[:j] + js + s[j:]
open(path, 'w', encoding='utf8').write(s)
print('ok', len(AU))
