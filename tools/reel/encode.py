import json,sys,os,subprocess
d=sys.argv[1];tl=json.load(open(f'{d}/timeline.json'));fr=tl['frames']
t0=fr[0]['t'];k=tl.get('slow',1.0);lines=[]
for a,b in zip(fr,fr[1:]+[{'t':fr[-1]['t']+0.05}]):
    lines.append(f"file 'frames/{a['name']}'\nduration {max(0.001,(b['t']-a['t'])*k):.4f}")
lines.append(f"file 'frames/{fr[-1]['name']}'")
open(f'{d}/list.txt','w').write('\n'.join(lines)+'\n')
for e in tl['events']: e['rt']=round((e['t']-t0)*k,3)
tl['t0']=t0;json.dump(tl,open(f'{d}/timeline.json','w'),indent=1)
dur=(fr[-1]['t']-t0)*k;print('frames',len(fr),'dur',round(dur,1),'fps',round(len(fr)/dur,1))
subprocess.run(['ffmpeg','-y','-loglevel','error','-f','concat','-safe','0','-i',f'{d}/list.txt','-vf','fps=30,scale=trunc(iw/2)*2:trunc(ih/2)*2','-c:v','libx264','-crf','12','-preset','fast','-pix_fmt','yuv420p',f'{d}/capture.mp4'],check=True)
