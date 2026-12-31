import json,sys,base64,os,glob
import numpy as np
RUN=sys.argv[1]; FONTS=sys.argv[2]; OUT=sys.argv[3]
def load(n):
    f=glob.glob(f'{RUN}/X/{n}_*.csv')[0]
    return np.loadtxt(f,delimiter=',',skiprows=2)
j=json.load(open(f'{RUN}/X/journal.json'))
ev=j['events']
# measurements: time + full-capture peak
meas=[]
for e in ev:
    if e['kind']=='measurement':
        csv=os.path.basename(e['data']['csv'])
        a=np.loadtxt(f'{RUN}/X/{csv}',delimiter=',',skiprows=2)
        meas.append((e['t'],float(np.abs(a[:,0]).max()*1000),csv))
before=load('05'); after=load('34')
pk_b=np.abs(before[:,0]).max()*1000; pk_a=np.abs(after[:,0]).max()*1000
print('peaks',pk_b,pk_a,pk_b/pk_a, 'first<10', next(m for m in meas if m[1]<10))
def b64(f): return base64.b64encode(open(f'{FONTS}/{f}','rb').read()).decode()
css=''.join(f"@font-face{{font-family:'Barlow';font-weight:{w};src:url(data:font/woff2;base64,{b64(f'barlow-semi-condensed-latin-{w}-normal.woff2')}) format('woff2');}}" for w in (400,500,600,700))
css+=''.join(f"@font-face{{font-family:'B612';font-weight:{w};src:url(data:font/woff2;base64,{b64(f'b612-latin-{w}-normal.woff2')}) format('woff2');}}" for w in (400,700))
css+="""
*{box-sizing:border-box;margin:0}
body{background:#101c22;color:#dde8eb;font-family:'Barlow',sans-serif;width:1200px}
.viz{width:1200px;padding:40px 48px 30px;position:relative}
.eyebrow{font:500 15px 'Barlow';letter-spacing:.14em;text-transform:uppercase;color:#8ba4ad}
h1{font:600 34px/1.15 'Barlow';margin-top:8px;letter-spacing:.005em}
.sub{font:400 18px/1.35 'Barlow';color:#8ba4ad;margin-top:6px}
.legend{display:flex;gap:36px;margin-top:18px;font:500 18px 'Barlow'}
.legend b{font:700 17px 'B612';margin-left:6px}
.key{display:inline-block;width:22px;height:3px;border-radius:2px;vertical-align:middle;margin-right:9px;position:relative;top:-1px}
svg{display:block;margin-top:14px}
svg text{font-family:'B612';font-size:13px;fill:#8ba4ad}
svg text.lab{font-family:'Barlow';font-size:15px;font-weight:500;fill:#8ba4ad;letter-spacing:.06em}
svg text.note{font-family:'Barlow';font-size:16px;font-weight:500;fill:#dde8eb}
svg text.val{font-family:'B612';font-size:15px;font-weight:700;fill:#dde8eb}
.foot{font:400 14px 'Barlow';color:#6f8891;margin-top:14px;display:flex;justify-content:space-between}
"""
B='#e2801e'; A='#79dda0'; GRID='#22353e'; AX='#3a525d'
EYE='X axis &nbsp;·&nbsp; StepperOnline A6-EC 400 W &nbsp;·&nbsp; LinuxCNC EtherCAT mill'
FOOT='<div class="foot"><span>Real captures from the drive, 1 kHz, run 20261210_004846_X. Nothing simulated.</span><span>djr_a6_autotune</span></div>'
def page(body,name):
    open(f'{OUT}/{name}.html','w').write(f'<!doctype html><meta charset="utf-8"><style>{css}</style><body><div class="viz">{body}</div>')
def path(xs,ys): return 'M'+'L'.join(f'{x:.1f},{y:.1f}' for x,y in zip(xs,ys))

# ---------- chart 1: before / after trace
W=1104; L=62; R=W-8
t=np.arange(len(before))/1000.0; T=t[-1]
X=lambda v: L+(v/T)*(R-L)
s=[]
def panel(y0,h,lo,hi,ticks,fmt,label):
    Y=lambda v: y0+h-(v-lo)/(hi-lo)*h
    for tk in ticks:
        s.append(f'<line x1="{L}" x2="{R}" y1="{Y(tk):.1f}" y2="{Y(tk):.1f}" stroke="{AX if tk==0 else GRID}" stroke-width="1"/>')
        s.append(f'<text x="{L-10}" y="{Y(tk)+4.5:.1f}" text-anchor="end">{fmt(tk)}</text>')
    s.append(f'<text class="lab" x="{L}" y="{y0-12}">{label}</text>')
    return Y
sg=lambda v: ('+' if v>0 else '−' if v<0 else '')+f'{abs(v):g}'
# A
Y=panel(30,250,-550,550,[-500,-250,0,250,500],sg,'FOLLOWING ERROR, µm &#160;·&#160; BOTH ON THE SAME SCALE')
s.append(f'<path d="{path(X(t),Y(before[:,0]*1000))}" fill="none" stroke="{B}" stroke-width="2" stroke-linejoin="round"/>')
s.append(f'<path d="{path(X(t),Y(after[:,0]*1000))}" fill="none" stroke="{A}" stroke-width="2" stroke-linejoin="round"/>')
# B zoom
Y=panel(330,130,-6,6,[-5,0,5],sg,'AFTER ONLY, µm &#160;·&#160; ZOOMED IN 100×')
s.append(f'<path d="{path(X(t),Y(after[:,0]*1000))}" fill="none" stroke="{A}" stroke-width="1.6" stroke-linejoin="round"/>')
# C cmd
y0=510;h=52
Y=lambda v: y0+h-(v/8)*h
s.append(f'<text class="lab" x="{L}" y="{y0-12}">COMMANDED POSITION, mm</text>')
for tk in (0,8):
    s.append(f'<line x1="{L}" x2="{R}" y1="{Y(tk):.1f}" y2="{Y(tk):.1f}" stroke="{GRID}"/><text x="{L-10}" y="{Y(tk)+4.5:.1f}" text-anchor="end">{tk}</text>')
s.append(f'<path d="{path(X(t),Y(after[:,2]))}" fill="none" stroke="#8ba4ad" stroke-width="1.6" stroke-linejoin="round"/>')
for tk in range(0,5):
    s.append(f'<text x="{X(tk):.1f}" y="{y0+h+22}" text-anchor="middle">{tk} s</text>')
svg=f'<svg width="{W}" height="{y0+h+30}" viewBox="0 0 {W} {y0+h+30}">{"".join(s)}</svg>'
page(f'''<div class="eyebrow">{EYE}</div>
<h1>Following error on the same test move, before and after the autotune</h1>
<div class="sub">Three passes of 0 to 8 mm and back at 1,843 mm/min. Before is the drive's own rigidity level 15 preset, feedforward off.</div>
<div class="legend"><span><i class="key" style="background:{B}"></i>Before, rigidity level 15 <b>peak {pk_b:.0f} µm</b></span><span><i class="key" style="background:{A}"></i>After 2 min 41 s of tuning <b>peak {pk_a:.1f} µm</b></span></div>
{svg}{FOOT}''','1-before-after-trace')

# ---------- chart 2: peak vs time (log)
s=[]; L=62; R=W-70; y0=64; h=380
Tm=165
X=lambda v: L+(v/Tm)*(R-L)
Y=lambda v: y0+h-(np.log10(v)-0)/(3-0)*h
def tget(kind,phase):
    return next(e['t'] for e in ev if e['kind']==kind and e['phase']==phase)
t_sff=tget('start','speed_ff'); t_sp=tget('start','speed'); t_pos=tget('start','position'); t_int=tget('start','integral'); t_ff=tget('start','feedforward')
t_end=meas[-1][0]
bands=[(0,t_sff,'Baseline','level 15 preset'),(t_sff,t_sp,'Speed FF','0 → 100 %'),(t_sp,t_pos,'Speed gain','40 → 120 Hz'),(t_pos,t_int,'Position gain','64 → 250 rad/s'),(t_int,t_ff,'Integral time','19.9 → 3 ms'),(t_ff,Tm,'FF filter, verify','318 → 1250 Hz')]
for i,(a,b,n,d) in enumerate(bands):
    if i%2==1: s.append(f'<rect x="{X(a):.1f}" y="{y0-44}" width="{X(b)-X(a):.1f}" height="{h+44}" fill="#16262e"/>')
    s.append(f'<text class="note" x="{X(a)+10:.1f}" y="{y0-22}">{n}</text><text x="{X(a)+10:.1f}" y="{y0-4}">{d}</text>')
for tk in (1,10,100,1000):
    s.append(f'<line x1="{L}" x2="{R}" y1="{Y(tk):.1f}" y2="{Y(tk):.1f}" stroke="{GRID}"/><text x="{L-10}" y="{Y(tk)+4.5:.1f}" text-anchor="end">{tk:,}</text>')
for tk in (2,5,20,50,200,500):
    s.append(f'<line x1="{L}" x2="{R}" y1="{Y(tk):.1f}" y2="{Y(tk):.1f}" stroke="{GRID}" opacity=".45"/>')
for tk in range(0,161,30):
    s.append(f'<text x="{X(tk):.1f}" y="{y0+h+24}" text-anchor="middle">{tk//60}:{tk%60:02d}</text><line x1="{X(tk):.1f}" x2="{X(tk):.1f}" y1="{y0+h}" y2="{y0+h+6}" stroke="{AX}"/>')
s.append(f'<line x1="{L}" x2="{R}" y1="{y0+h}" y2="{y0+h}" stroke="{AX}"/>')
s.append(f'<text class="lab" x="{R}" y="{y0+h+46}" text-anchor="end">TIME SINCE THE TUNE STARTED, min:s</text>')
xs=[X(m[0]) for m in meas]; ys=[Y(m[1]) for m in meas]
s.append(f'<path d="{path(xs,ys)}" fill="none" stroke="{A}" stroke-width="2" stroke-linejoin="round"/>')
for x,y in zip(xs,ys): s.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="{A}" stroke="#101c22" stroke-width="2"/>')
# labels
s.append(f'<text class="val" x="{xs[3]+14:.1f}" y="{ys[3]+5:.1f}">{meas[3][1]:.0f} µm</text>')
s.append(f'<text class="val" x="{xs[-1]+12:.1f}" y="{ys[-1]+5:.1f}">{meas[-1][1]:.1f} µm</text>')
f10=next(i for i,m in enumerate(meas) if m[1]<10)
tt=meas[f10][0]
s.append(f'<line x1="{xs[f10]:.1f}" x2="{xs[f10]:.1f}" y1="{ys[f10]-10:.1f}" y2="{ys[f10]-58:.1f}" stroke="#8ba4ad"/>')
s.append(f'<text class="note" x="{xs[f10]:.1f}" y="{ys[f10]-84:.1f}" text-anchor="middle">Under 10 µm</text><text class="val" x="{xs[f10]:.1f}" y="{ys[f10]-65:.1f}" text-anchor="middle">at {int(tt)//60}:{int(tt)%60:02d}</text>')
svg=f'<svg width="{W}" height="{y0+h+56}" viewBox="0 0 {W} {y0+h+56}">{"".join(s)}</svg>'
page(f'''<div class="eyebrow">{EYE}</div>
<h1>Peak following error after each tuning step</h1>
<div class="sub">One dot is one test move ({len(meas)} in total). The tuner changes one drive parameter, measures, and keeps the change if the axis stays stable. Log scale, µm.</div>
{svg}{FOOT}''','2-ferror-over-tune')

# ---------- chart 3: headline
sm=json.load(open(f'{RUN}/run.json'))['summary']['X']
bf,af=sm['before'],sm['after']
rows=[('Speed gain','speed_gain_hz','Hz'),('Position gain','pos_gain_rad_s','rad/s'),('Integral time','integral_ms','ms'),('Torque filter','torque_filter_hz','Hz'),('Speed feedforward','speed_ff_pct','%'),('Speed FF filter','speed_ff_filter_hz','Hz')]
tr=''.join(f'<tr><td>{n}</td><td class="n">{bf[k]:g}</td><td class="n hi">{af[k]:g}</td><td class="u">{u}</td></tr>' for n,k,u in rows)
barw=1104
css3=f"""
.hero{{display:flex;align-items:baseline;gap:26px;margin-top:26px}}
.big{{font:700 104px/1 'B612';letter-spacing:-.03em}}
.big small{{font:500 40px 'Barlow';color:#8ba4ad;margin-left:10px;letter-spacing:0}}
.arrow{{font:400 64px 'Barlow';color:#8ba4ad}}
.bars{{margin-top:30px}}
.bar{{height:20px;border-radius:0 4px 4px 0}}
.bl{{font:500 15px 'Barlow';letter-spacing:.06em;text-transform:uppercase;color:#8ba4ad;margin:12px 0 6px}}
.grid{{display:flex;gap:56px;margin-top:38px;align-items:flex-start}}
.tiles{{display:grid;grid-template-columns:1fr 1fr;gap:26px 48px;flex:1}}
.tile .k{{font:500 15px 'Barlow';letter-spacing:.06em;text-transform:uppercase;color:#8ba4ad}}
.tile .v{{font:700 38px/1.2 'B612';margin-top:4px}}
.tile .v small{{font:500 20px 'Barlow';color:#8ba4ad;margin-left:6px}}
table{{border-collapse:collapse;font:500 18px 'Barlow';width:470px}}
th{{font:500 15px 'Barlow';letter-spacing:.06em;text-transform:uppercase;color:#8ba4ad;text-align:right;padding:0 0 8px}}
th:first-child{{text-align:left}}
td{{padding:7px 0;border-top:1px solid #22353e}}
td.n{{text-align:right;font:400 17px 'B612';color:#8ba4ad;width:90px}}
td.hi{{color:#dde8eb;font-weight:700}}
td.u{{color:#8ba4ad;padding-left:10px;width:60px;font-size:16px}}
"""
dur=160.7
page(f'''<style>{css3}</style><div class="eyebrow">{EYE}</div>
<h1>From the drive's rigidity preset to single-digit microns in under 3 minutes</h1>
<div class="sub">Peak following error on a 0 to 8 mm test move at 1,843 mm/min, measured by the drive at 1 kHz.</div>
<div class="hero"><span class="big">{pk_b:.0f}<small>µm</small></span><span class="arrow">→</span><span class="big">{pk_a:.1f}<small>µm</small></span></div>
<div class="bars"><div class="bl">Before, rigidity level 15</div><div class="bar" style="width:{barw}px;background:{B}"></div>
<div class="bl">After the autotune, drawn to the same scale</div><div class="bar" style="width:{max(barw*pk_a/pk_b,4):.1f}px;background:{A};border-radius:0 2px 2px 0"></div></div>
<div class="grid"><div class="tiles">
<div class="tile"><div class="k">Tuning time</div><div class="v">2:41<small>min:s</small></div></div>
<div class="tile"><div class="k">Peak error</div><div class="v">{pk_b/pk_a:.0f}×<small>smaller</small></div></div>
<div class="tile"><div class="k">RMS error</div><div class="v">{bf['metrics']['ferr_rms']*1000:.0f} → {af['metrics']['ferr_rms']*1000:.2f}<small>µm</small></div></div>
<div class="tile"><div class="k">Test moves</div><div class="v">{len(meas)}<small>all stable</small></div></div>
</div>
<table><tr><th>Drive parameter</th><th>Before</th><th>After</th><th></th></tr>{tr}</table></div>
{FOOT}''','3-headline')
print([ (round(m[0],1),round(m[1],1)) for m in meas][:6], bands)
print(set(e['data'].get('meta',{}).get('verdict') if 'meta' in e['data'] else None for e in ev if e['kind']=='measurement'), [e['message'][60:110] for e in ev if e['kind']=='measurement'][:2])
