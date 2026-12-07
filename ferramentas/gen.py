import asyncio, json, os, edge_tts, subprocess
keys=json.load(open('keys.json'))
allk=sorted(set(keys['portugues'])|set(keys['matematica']))
hs=json.loads(subprocess.check_output(['node','-e','const {vozHash}=require("./pieces.js");const k=JSON.parse(require("fs").readFileSync(0));console.log(JSON.stringify(k.map(vozHash)))'],input=json.dumps(allk).encode()))
assert len(set(hs))==len(hs), 'colisao'
json.dump(dict(zip(hs,allk)),open('hashmap.json','w'),ensure_ascii=False)
os.makedirs('mp3',exist_ok=True)
sem=asyncio.Semaphore(16); fails=[]
async def one(h,k):
    out=f'mp3/{h}.mp3'
    if os.path.exists(out) and os.path.getsize(out)>500: return
    txt=k if k[-1] in '?!' else k+'.'
    async with sem:
        for a in range(4):
            try:
                await edge_tts.Communicate(txt,'pt-BR-FranciscaNeural',rate='-8%').save(out+'.tmp')
                if os.path.getsize(out+'.tmp')>500: os.replace(out+'.tmp',out); return
            except Exception as e: await asyncio.sleep(2+a*3)
        fails.append(k)
async def main():
    await asyncio.gather(*[one(h,k) for h,k in zip(hs,allk)])
asyncio.run(main())
print('total',len(allk),'falhas',len(fails)); json.dump(fails,open('fails.json','w'),ensure_ascii=False)
