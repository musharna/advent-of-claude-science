"""Pair-review HTML chooser (memory feedback_decisions_as_html_chooser.md). Input JSON: {"title","intro","tag","choices":[[key,label,color],...],
"items":[{"title","left","right","left_cap","right_cap","info"}]}. Images embedded (base64 JPEG, 560 px) so the file stands alone.
Usage: python review_chooser.py SPEC.json OUT.html"""
import json, sys, base64, io, html
from PIL import Image
spec = json.load(open(sys.argv[1]))
def b64(p):
    im = Image.open(p).convert("RGB"); im.thumbnail((560, 560)); buf = io.BytesIO(); im.save(buf, "JPEG", quality=82)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
items = [{"title": it["title"], "info": it.get("info", ""), "l": b64(it["left"]), "r": b64(it["right"]),
          "lc": it.get("left_cap", "typical"), "rc": it.get("right_cap", "candidate")} for it in spec["items"]]
page = """<!doctype html><html><head><meta charset="utf-8"><title>%(title)s</title><style>
body{font:16px system-ui,sans-serif;margin:0;background:#f4f1ea;color:#222}
header{position:sticky;top:0;background:#222;color:#fff;padding:10px 16px;display:flex;gap:14px;align-items:center;z-index:2}
header textarea{flex:1;height:40px;font:13px monospace}
button{font:15px system-ui;padding:6px 14px;border-radius:6px;border:1px solid #888;cursor:pointer;background:#fff}
.card{scroll-margin-top:76px;max-width:1180px;margin:18px auto;background:#fff;padding:12px 16px 16px;border-radius:8px;box-shadow:0 1px 4px #0002}
.card h2{margin:4px 0 6px;font-size:20px}.info{color:#555;font-size:14px;margin-bottom:8px}
.pair{display:flex;gap:12px}.pair figure{flex:1;margin:0}.pair img{width:100%%;max-height:520px;object-fit:contain;background:#eee;border-radius:4px}
figcaption{font-size:13px;color:#666;text-align:center}
.row{display:flex;gap:10px;margin-top:10px;align-items:center;flex-wrap:wrap}.row input{flex:1;min-width:200px;font:14px system-ui;padding:6px}
.card.done{outline:3px solid #27ae6055}.intro{color:#333;font-size:15px}
%(css)s</style></head><body>
<header><b id="count"></b><textarea id="out" readonly></textarea><button id="copy">Copy answer</button></header>
<div class="card intro">%(intro)s<p>Keys: %(keys)s mark the pair in view and jump to the next. A note is optional (Enter or Esc leaves the note box). Answers are saved in this browser as you go, so you can close the page and come back. When done, press <b>Copy answer</b> and paste the line to Claude.</p></div>
<div id="list"></div>
<script>
const items=%(items)s, choices=%(choices)s, tag=%(tag)s; const ans={}, notes={}; const list=document.getElementById('list');
items.forEach((it,i)=>{const c=document.createElement('div');c.className='card';c.id='c'+i;
 c.innerHTML=`<h2>${i+1}/${items.length} &nbsp; ${it.title}</h2><div class="info">${it.info}</div><div class="pair"><figure><img src="${it.l}"><figcaption>${it.lc}</figcaption></figure><figure><img src="${it.r}"><figcaption>${it.rc}</figcaption></figure></div><div class="row">`+
 choices.map(([k,l])=>`<button data-k="${k}" class="ch ch${k}">${l} (${k})</button>`).join('')+`<input placeholder="note (optional)"></div>`;
 const bs=[...c.querySelectorAll('button.ch')]; const set=k=>{ans[i]=k;bs.forEach(b=>b.classList.toggle('on',b.dataset.k===k));c.classList.add('done');upd();
  const n=document.getElementById('c'+(i+1));if(n)n.scrollIntoView({behavior:'smooth',block:'start'});};
 bs.forEach(b=>b.onclick=()=>set(b.dataset.k)); c.querySelector('input').oninput=e=>{notes[i]=e.target.value.replace(/[·\\n]/g,' ');upd();};
 c.querySelector('input').onkeydown=e=>{if(e.key==='Enter'||e.key==='Escape')e.target.blur();};
 c._set=set; list.appendChild(c);});
const KEY='chooser:'+tag; try{const sv=JSON.parse(localStorage.getItem(KEY)||'{}');Object.assign(notes,sv.notes||{});Object.entries(sv.ans||{}).forEach(([i,k])=>{ans[i]=k;const c=document.getElementById('c'+i);if(c){c.querySelectorAll('button.ch').forEach(b=>b.classList.toggle('on',b.dataset.k===k));c.classList.add('done');}});Object.entries(notes).forEach(([i,v])=>{const c=document.getElementById('c'+i);if(c)c.querySelector('input').value=v;});}catch(e){}
function upd(){try{localStorage.setItem(KEY,JSON.stringify({ans,notes}))}catch(e){};const n=Object.keys(ans).length;document.getElementById('count').textContent=n+"/"+items.length+" set";
 document.getElementById('out').value=tag+": "+items.map((it,i)=>(i+1)+" "+(ans[i]||"?")+(notes[i]?" ("+notes[i].trim()+")":"")).join(" · ");}
function inView(){let best=0,bd=1e9;items.forEach((_,i)=>{const r=document.getElementById('c'+i).getBoundingClientRect();const d=Math.abs(r.top-60);if(d<bd){bd=d;best=i}});return best;}
document.addEventListener('keydown',e=>{if(e.target.tagName==='INPUT')return;const k=e.key.toUpperCase();if(!choices.some(c=>c[0]===k))return;document.getElementById('c'+inView())._set(k);});
document.getElementById('copy').onclick=()=>{const t=document.getElementById('out');t.select();try{navigator.clipboard.writeText(t.value)}catch(e){};document.execCommand('copy');document.getElementById('copy').textContent='Copied';};
upd();
</script></body></html>"""
css = "".join(f".ch{k}.on{{background:{col};color:#fff;border-color:{col}}}" for k, _, col in spec["choices"])
keys = " / ".join(f"<b>{k}</b> = {html.escape(l)}" for k, l, _ in spec["choices"])
open(sys.argv[2], "w").write(page % {"title": html.escape(spec["title"]), "intro": spec["intro"], "keys": keys, "css": css,
    "items": json.dumps(items), "choices": json.dumps([[k, l] for k, l, _ in spec["choices"]]), "tag": json.dumps(spec["tag"])})
print("wrote", sys.argv[2], len(items), "items")
