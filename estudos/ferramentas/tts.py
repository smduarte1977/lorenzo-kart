import asyncio, edge_tts, json, sys, os, hashlib
VOICES={'pt':('pt-BR-FranciscaNeural','-6%'),'en':('en-US-AvaNeural','-12%')}
CACHE='/home/claude/ttscache'; os.makedirs(CACHE,exist_ok=True)
async def synth(lang,text):
    v,r=VOICES[lang]
    key=hashlib.sha1(f'{v}|{r}|{text}'.encode()).hexdigest()[:16]
    mp3=f'{CACHE}/{key}.mp3'; js=f'{CACHE}/{key}.json'
    if os.path.exists(mp3) and os.path.exists(js): return mp3, json.load(open(js))
    for attempt in range(4):
        try:
            c=edge_tts.Communicate(text,v,rate=r,boundary='WordBoundary')
            words=[]
            with open(mp3,'wb') as f:
                async for ch in c.stream():
                    if ch['type']=='audio': f.write(ch['data'])
                    elif ch['type']=='WordBoundary': words.append([ch['offset']/1e7,(ch['offset']+ch['duration'])/1e7,ch['text']])
            json.dump(words,open(js,'w')); return mp3,words
        except Exception as e:
            print('retry',e,file=sys.stderr); await asyncio.sleep(2)
    raise RuntimeError('tts falhou: '+text)
if __name__=='__main__':
    print(asyncio.run(synth(sys.argv[1],sys.argv[2])))
