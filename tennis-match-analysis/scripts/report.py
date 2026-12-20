"""Offline, filterable singles point index and coverage report."""
import argparse
from html import escape
from match import read, stats, seconds

def build(rows, names, heading='', notes='', labels=None):
    results = stats(rows)
    labels = labels or {}
    names = {k:escape(v) for k,v in zip('AB', names)}
    names.update({'':'—','none':'无','both':'双方'})
    def phase(key):
        return escape(labels.get(key,key))
    def fmt(v):
        if isinstance(v,dict):
            return f"{v['n']} / {v['total']} · {v['pct']}%" if v['total'] else '—'
        return '—' if v is None else str(v)
    def row(cells,tag='td'):
        return '<tr>'+''.join(f'<{tag}>{cell}</{tag}>' for cell in cells)+'</tr>'
    def summary(block):
        lines = [row(['指标',names['A'],names['B']],'th')]
        for key,title in [('service_points','发球样本'),('reception_points','接发样本'),('returned','接发回场 / 已判接发'),('unknown_return','接发未定（不含已知双误）'),('third_played','发球后打到第三拍 / 已判'),('single_clip','单段 / 有时间的发球分'),('median_s','发球末段中位秒数'),('short_s','发球末段 ≤ 6 秒'),('long_s','发球末段 ≥ 15 秒'),('first_in','一发进 / 发球次序已判'),('first_won','一发得分 / 已判'),('second_won','二发得分 / 已判（含双误）'),('serve_won','发球得分 / 已判'),('receive_won','接发得分 / 已判'),('front_seen','近端前移命中 / 已筛查'),('net_points','有上网记录的分数'),('net_won','上网得分 / 已判'),('1_4','1–4 拍得分 / 已判'),('5_8','5–8 拍得分 / 已判'),('9_plus','9 拍以上得分 / 已判')]:
            if key in ('serve_won','receive_won','net_won','first_won','second_won','1_4','5_8','9_plus') and block['unknown_winner'] * 2 > block['count']:
                continue
            if key in ('short_s','long_s') and not any(block[x]['timed'] for x in 'AB'):
                continue
            values = [fmt(block[x][key]) for x in 'AB']
            if values != ['—','—']:
                lines.append(row([title,*values]))
        n=block['count']
        if block['classified']:
            for key, title in [('winners_including_aces','制胜分（含 ACE）'), ('ace','其中 ACE'),
                               ('forced','受迫失误'), ('unforced_including_df','非受迫失误（含双误）')]:
                lines.append(row([title, *[str(block[x][key]) for x in 'AB']]))
        return (f"<p>共 {n} 分，结束方式已分类 {block['classified']} 分，得主已标 {n-block['unknown_winner']} 分，发球次序未定 {block['unknown_serve']} 分，上网情况未定 {block['unknown_net']} 分。</p>"
                +'<table>'+''.join(lines)+'</table>')
    html = '''<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>单打复盘</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f2f5f3;color:#153530;font:15px/1.68 system-ui,sans-serif}main{max-width:1100px;margin:auto;padding:24px 14px}
header,section{background:white;border-radius:18px;padding:22px;margin:0 0 18px}
header{background:#103e37;color:white}h1{font-size:clamp(24px,5vw,40px);margin:10px 0}
h2{font-size:20px;margin:0 0 12px}strong{color:#deff87;font-size:18px}p{margin:8px 0 14px}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}td,th{text-align:left;padding:9px;border-bottom:1px solid #e2ece6}td:first-child{color:#24574f}th{background:#edf5f0}details{padding:10px 0}summary{cursor:pointer;font-weight:bold}select,input,button{font:inherit;padding:6px;border:1px solid #abbdb5;background:white;border-radius:8px;margin:3px;max-width:100%}button{cursor:pointer;color:#136656}small{color:#526b64}#scroll{max-height:66vh;overflow:auto}#points{min-width:820px;font-size:14px}#points th{position:sticky;top:0}#points td:last-child{width:39%}tr:hover{background:#f2f8fb}video{max-height:400px;width:100%;background:#13272c}#count{margin:8px} @media(max-width:550px){section{padding:13px}td,th{padding:6px;font-size:13px}}@media print{#scroll{max-height:none;overflow:visible}#points{min-width:0}button,select,input,video{display:none}}
</style><main><header> SINGLES &nbsp; / &nbsp; MATCH REVIEW <h1>''' + names['A']+' &nbsp;×&nbsp; '+names['B']+'</h1><strong>'+escape(heading)+'</strong></header>'
    if notes:
        html+='<section>'+''.join('<p>'+escape(line)+'</p>' for line in notes.splitlines() if line)+'</section>'
    html+='<section><h2>统计与覆盖范围</h2><p>各项只纳入已判读记录。容易看清的球可能集中在某一类结果，覆盖不足时请勿外推。末段从最后一段开始算，时长含准备和片尾。单段比例不能当作一发成功率。得主缺失过半时隐藏该组得分率。</p>'
    for title,block in [('全部样本',results['all'])]+[(phase(k),v) for k,v in results['phases'].items()]:
        html+='<details'+(' open' if block is results['all'] else '')+'><summary>'+title+'</summary>'+summary(block)+'</details>'
    html+='''</section><section><h2>逐分复核</h2><p>可选取与表格时间轴一致的本地视频，点击时间跳到发球前。文件仅在浏览器中播放。</p>
<input type="file" accept="video/*" id="local"><video hidden controls playsinline></video><small id="hint"></small><p>
<select id="phase"><option value="">全部阶段</option>''' + ''.join(f'<option value="{escape(k)}">{phase(k)}</option>' for k in results['phases'])+'</select>'
    html+='<select id="srv"><option value="">全部发球人</option>'+''.join(f'<option value="{x}">{names[x]}发球</option>' for x in 'AB')+'</select>'
    html+='''<select id="mode"><option value="">全部记录</option><option value="yes">打到第三拍</option><option value="no">未打第三拍</option><option value="won">已判得主</option><option value="unknown">得主待判</option></select><input type="search" placeholder="查编号或记录" id="find"><span id="count"></span></p>
<div id="scroll"><table id="points"><thead>''' + row(['编号','开始','阶段','近端','发球','接发','第三拍','得主','结束方式','判读记录'],'th')+'</thead><tbody>'
    for r in rows:
        t=seconds(r['start']) if str(r['start']) else None
        time = f'<button data-t="{t}">{int(t)//60:02d}:{int(t)%60:02d}</button>' if t is not None else '—'
        code = r["finish"]
        category = {"ace":"ACE（计入制胜分）","df":"双误（计入非受迫失误）",
                    "winner":"制胜分","forced":"受迫失误","unforced":"非受迫失误",
                    "net":"下网","out":"出界","return":"接发失误","other":"其他","":"待判"}[code]
        if code == "ace" and r["serve"]:
            category = ("一发" if r["serve"] == "1" else "二发") + category
        if code not in ("", "other"):
            actor = r["winner"] if code in ("ace","winner") else ("B" if r["winner"] == "A" else "A")
            category = names[actor] + " · " + category
        cells=[escape(str(r['point'])),time,phase(r['phase']),names[r['near']],names[r['server']],{'in':'回场','miss':'未回','':'—'}[r['returned']],{'yes':'有','no':'无','':'—'}[r['third']],names[r['winner']],category,escape(r['evidence'])]
        html+=row(cells).replace('<tr>',f"""<tr data-p="{escape(r['phase'])}" data-s="{r['server']}" data-m="{r['third']} {'won' if r['winner'] else 'unknown'}">""")
    return html+'''</tbody></table></div></section></main><script>
const by=id=>document.getElementById(id), video=document.querySelector('video')
function filter(){let n=0;for(let r of document.querySelectorAll('tbody tr')){
let {p,s,m}=r.dataset,q=by('find').value.trim(),ok=(!by('phase').value||by('phase').value===p)&&(!by('srv').value||by('srv').value===s)&&(!by('mode').value||m.split(' ').includes(by('mode').value))&&(!q||r.cells[0].textContent===q||r.cells[8].textContent.includes(q))
r.hidden=!ok;if(ok)n++}by('count').textContent=n+' 分'}
for(let k of ['phase','srv','mode','find'])by(k).oninput=filter
filter()
by('local').onchange=e=>{let f=e.target.files[0];if(!f)return;if(video.src)URL.revokeObjectURL(video.src);video.src=URL.createObjectURL(f);video.hidden=false;by('hint').textContent=''}
for(let b of document.querySelectorAll('button'))b.onclick=()=>{if(!video.src){by('hint').textContent='请先选择与表格对应的视频。';by('local').click();return}video.currentTime=Number(b.dataset.t);video.scrollIntoView({block:'center'});video.play()}
</script></html>'''

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('csv')
    p.add_argument('output')
    p.add_argument('--names',nargs=2,default=['A','B'])
    p.add_argument('--score',default='')
    p.add_argument('--notes',default='')
    args=p.parse_args()
    page=build(read(args.csv),args.names,args.score,args.notes)
    with open(args.output,'x',encoding='utf8') as f:
        f.write(page)
