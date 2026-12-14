"""Render a deterministic page (window.renderAt(t), window.READY) to stills or MP4.
Usage:
  python3 render.py stills <url> <outdir> t1 t2 ...        # JPEG frames to inspect
  python3 render.py video  <url> <f0> <f1> <out.mp4>        # frames [f0,f1) at 30 fps
  python3 render.py all    <url> <duration_s> <out.mp4> [workers]  # parallel segments + concat
Also writes window.CUES (if defined) to <outdir>/cues.json in stills mode, for audio.py.
"""
import sys, subprocess, os, json, time
CHROME_ARGS=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--use-gl=angle']

def open_page(p,url):
    exe='/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None
    b=p.chromium.launch(executable_path=exe,args=CHROME_ARGS)
    pg=b.new_page(viewport={'width':1080,'height':1920},device_scale_factor=1)
    errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
    pg.goto(url)
    try: pg.wait_for_function('window.READY===true',timeout=120000)
    except Exception: sys.exit('page never set READY; errors: %s'%errs)
    return b,pg,errs

def stills(url,outdir,ts):
    from playwright.sync_api import sync_playwright
    os.makedirs(outdir,exist_ok=True)
    with sync_playwright() as p:
        b,pg,errs=open_page(p,url)
        for t in ts:
            t0=time.time(); pg.evaluate(f'renderAt({t})')
            pg.screenshot(path=f'{outdir}/still_{t}.jpg',type='jpeg',quality=88); print(t,'%.2fs'%(time.time()-t0))
        cues=pg.evaluate('window.CUES||null')
        if cues: json.dump(cues,open(f'{outdir}/cues.json','w'))
        if errs: print('PAGE ERRORS:',errs)
        b.close()

def video(url,f0,f1,out):
    from playwright.sync_api import sync_playwright
    tmp=out[:-4]+'.tmp.mp4'
    with sync_playwright() as p:
        b,pg,_=open_page(p,url)
        ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','image2pipe','-framerate','30','-c:v','mjpeg','-i','-',
            '-c:v','libx264','-crf','18','-preset','veryfast','-pix_fmt','yuv420p','-r','30',tmp],stdin=subprocess.PIPE)
        for f in range(f0,f1):
            pg.evaluate(f'renderAt({f/30})'); ff.stdin.write(pg.screenshot(type='jpeg',quality=92))
        ff.stdin.close(); b.close()
        if ff.wait()!=0: sys.exit('ffmpeg failed for '+out)
    os.rename(tmp,out)  # only a finished segment gets the real name

def all_(url,dur,out,workers):
    frames=round(dur*30); step=-(-frames//workers); segs=[]; procs=[]
    for k in range(workers):
        a,b=k*step,min(frames,(k+1)*step); s=f'{out[:-4]}_seg{k}.mp4'; segs.append(s)
        if not os.path.exists(s): procs.append(subprocess.Popen([sys.executable,__file__,'video',url,str(a),str(b),s]))
    for pr in procs: pr.wait()
    missing=[s for s in segs if not os.path.exists(s)]
    if missing: sys.exit('missing segments (re-run to resume): %s'%missing)
    lst=out[:-4]+'_list.txt'; open(lst,'w').write(''.join(f"file '{os.path.abspath(s)}'\n" for s in segs))
    subprocess.check_call(['ffmpeg','-y','-loglevel','error','-f','concat','-safe','0','-i',lst,'-c','copy',out])
    print('wrote',out)

if __name__=='__main__':
    m=sys.argv[1]
    if m=='stills': stills(sys.argv[2],sys.argv[3],sys.argv[4:])
    elif m=='video': video(sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),sys.argv[5])
    elif m=='all': all_(sys.argv[2],float(sys.argv[3]),sys.argv[4],int(sys.argv[5]) if len(sys.argv)>5 else max(1,os.cpu_count() or 1))
    else: sys.exit(__doc__)
