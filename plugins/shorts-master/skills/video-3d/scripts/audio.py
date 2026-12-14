"""Synthesize music bed + SFX from a cue file. No samples, no network.
Usage: python3 audio.py cues.json out.wav
cues.json = {"duration":37,
  "chords":[[start,end,[midi,...]],...],      # pad progression; minor while problem, brighter at the solution
  "pulse":[start,end,interval],                # optional heartbeat during the "problem" act
  "sfx":[{"t":5.6,"type":"boom"},{"t":4.7,"type":"whoosh","pan":-0.3},
         {"t":11.3,"type":"riser","dur":1.6},{"t":1.0,"type":"click"},
         {"t":16.5,"type":"blip","midi":74,"dur":0.35,"gain":0.45},
         {"t":23.8,"type":"ding"},{"t":3.0,"type":"tick"}]}
"""
import numpy as np, json, wave, sys
cues=json.load(open(sys.argv[1])); SR=44100; D=float(cues['duration']); N=int(SR*D); t=np.arange(N)/SR
L=np.zeros(N); R=np.zeros(N); rng=np.random.default_rng(3)
note=lambda m:440*2**((m-69)/12)
def add(sig,start,pan=0.0,g=1.0):
    i=int(start*SR); j=min(N,i+len(sig))
    if j<=i: return
    s=sig[:j-i]*g; L[i:j]+=s*np.sqrt((1-pan)/2); R[i:j]+=s*np.sqrt((1+pan)/2)
def env(n,a,d): x=np.arange(n)/SR; return np.minimum(1,x/max(a,1e-4))*np.exp(-x/d)
def lp(x,k):
    y=np.empty_like(x); acc=0.0
    for i in range(len(x)): acc+=(k[i] if hasattr(k,'__len__') else k)*(x[i]-acc); y[i]=acc
    return y
def whoosh(dur=1.3):
    n=int(dur*SR); x=np.linspace(0,1,n); return lp(rng.standard_normal(n),0.02+0.25*np.sin(np.pi*x)**2)*np.sin(np.pi*x)**1.5*2.2
def boom(dur=1.8):
    n=int(dur*SR); x=np.arange(n)/SR
    return np.sin(2*np.pi*(38+70*np.exp(-x*9))*x)*np.exp(-x*2.2)+0.3*lp(rng.standard_normal(n),0.05)*np.exp(-x*6)
def blip(f,dur=0.18):
    n=int(dur*SR); x=np.arange(n)/SR; return (np.sin(2*np.pi*f*x)+0.3*np.sin(4*np.pi*f*x))*env(n,0.002,dur/3)
def riser(dur=1.6):
    n=int(dur*SR); x=np.linspace(0,1,n)
    return np.sin(2*np.pi*np.cumsum(300+900*x**2)/SR)*x**2*0.5+lp(rng.standard_normal(n),0.1)*x**2*0.8
pad=np.zeros(N)
for a,b,ns in cues.get('chords',[]):
    i,j=int(a*SR),int(min(b+1.2,D)*SR); x=t[i:j]-a
    s=sum(np.sin(2*np.pi*note(n)*x*(1+0.002*k)+k)+0.5*np.sin(2*np.pi*note(n)*2.003*x) for k,n in enumerate(ns))/len(ns)
    pad[i:j]+=s*np.minimum(1,x/1.0)*np.minimum(1,np.maximum(0,(b+1.2-a-x))/1.2)
pad*=0.16*(0.8+0.2*np.sin(2*np.pi*0.25*t)); fo=int(max(0,D-1)*SR); pad[fo:]*=np.linspace(1,0,N-fo)
L+=pad; R+=pad
if cues.get('pulse'):
    a,b,iv=cues['pulse']
    for k in np.arange(a,b,iv):
        n=int(0.25*SR); x=np.arange(n)/SR; add(np.sin(2*np.pi*(55+40*np.exp(-x*30))*x)*np.exp(-x*12),k,0,0.35)
for c in cues.get('sfx',[]):
    ty,tt,pan=c['type'],c['t'],c.get('pan',0.0)
    if ty=='whoosh': add(whoosh(c.get('dur',1.3)),tt,pan,c.get('gain',0.55))
    elif ty=='boom': add(boom(),tt,0,c.get('gain',0.9))
    elif ty=='riser': add(riser(c.get('dur',1.6)),tt,0,c.get('gain',0.25))
    elif ty=='click': n=int(0.03*SR); add(lp(rng.standard_normal(n)*env(n,0.0005,0.006),0.4),tt,pan,c.get('gain',0.5))
    elif ty=='blip': add(blip(note(c.get('midi',76)),c.get('dur',0.18)),tt,pan,c.get('gain',0.35))
    elif ty=='ding': add(blip(note(91),0.9)+blip(note(96),0.9),tt,pan,c.get('gain',0.4))
    elif ty=='tick': add(blip(2200,0.03),tt,pan,c.get('gain',0.06))
mix=np.stack([L,R],1); mix=np.tanh(mix/max(1e-9,np.abs(mix).max())*1.4)*0.85
r=int(0.02*SR); mix[:r]*=np.linspace(0,1,r)[:,None]
with wave.open(sys.argv[2],'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*32767).astype('<i2').tobytes())
print('wrote',sys.argv[2])
