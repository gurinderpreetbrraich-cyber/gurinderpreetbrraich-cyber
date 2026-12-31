"""Regenerate profile images from public data. Run from the repository root."""
from toolkit import toolkit
from selected import selected
from snake import snake
import json
import re
import time
import urllib.request as req
import urllib.parse as url
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

USER = 'gurinderpreetbrraich-cyber'
NOW = datetime.now(timezone.utc).strftime('%d %b %Y · %H:%M UTC')
q='{matchedUser(username:"GP_Singh"){profile{ranking} languageProblemCount{languageName problemsSolved} badges{name} submitStatsGlobal{acSubmissionNum{difficulty count}} tagProblemCounts{advanced{tagName problemsSolved} intermediate{tagName problemsSolved} fundamental{tagName problemsSolved}} userCalendar{streak}}}'

def fetch(endpoint, query=None):
    headers = {'User-Agent':'CodeHolic-Profile'}
    body = None
    if query:
        headers.update({'Content-Type':'application/json','Referer':'https://leetcode.com/u/GP_Singh/'})
        body = json.dumps(dict(query=query)).encode()
    for attempt in range(3):
        try:
            with req.urlopen(req.Request(endpoint,body,headers),timeout=25) as response:
                return json.load(response)
        except (OSError, ValueError):
            if attempt == 2:
                raise
            time.sleep(3 * (attempt+1))

def svg(h,body,css):
    result=f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {h}" width="900" height="{h}">
<style>text{{font-family:Arial,Helvetica,sans-serif}}.m{{font:14px monospace;letter-spacing:1px}}.b{{font-weight:bold;letter-spacing:-3px}}{css}
@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
{body}</svg>'''
    ET.fromstring(result)
    return result

def leetcode():
    raw=fetch('https://leetcode.com/graphql/',q)
    if raw.get('errors'):
        raise ValueError('Incomplete LeetCode response')
    data=raw['data']['matchedUser']
    rank=int(data['profile']['ranking'])
    badges=len(data['badges'])
    streak=int(data['userCalendar']['streak'])
    lang={x['languageName']:int(x['problemsSolved']) for x in data['languageProblemCount']}
    counts={x['difficulty']:int(x['count']) for x in data['submitStatsGlobal']['acSubmissionNum']}
    topics={x['tagName']:int(x['problemsSolved']) for group in data['tagProblemCounts'].values() for x in group}
    if min(rank,lang['C++'],counts['All'],badges,max(topics.values()))<=0:
        raise ValueError('Empty statistics')
    labels={'Array':'Arrays','String':'Strings','Hash Table':'Hash tables','Tree':'Trees','Dynamic Programming':'Dynamic programming','Math':'Mathematics','Two Pointers':'Two pointers','Monotonic Stack':'Monotonic stacks','Divide and Conquer':'Divide and conquer'}
    bars=''
    for i,k in enumerate(list(labels)[:5]):
        y=149+i*39
        bars+=f'<text x="474" y="{y}" class="m">{labels[k]}</text><text x="839" y="{y}" fill="#FFCE77" text-anchor="end" class="m">{topics[k]}</text>'
        for j in range(28):
            lit=j<round(28*topics[k]/max(topics.values()))
            attr=f'class="pixel" style="animation-delay:{j*.055+i*.13:.3f}s" fill="#FFCE77"' if lit else 'fill="#3445c5"'
            bars+=f'<rect x="{475+j*13}" y="{y+7}" width="10" height="8" {attr}/>'
    art=svg(408,f'''<rect width="900" height="408" fill="#1726AE"/>
<g fill="#F7F6F1"><text x="38" y="40" fill="#FFCE77" class="m">LEETCODE / GP_SINGH</text>
<text x="858" y="40" text-anchor="end" class="m">ALGORITHMS &amp; DATA STRUCTURES</text>
<path d="M38 62H862M38 354H862" stroke="#fff" opacity=".35"/>
<text x="32" y="128" font-size="59" class="b">Problem</text>
<text x="32" y="192" style="font:italic 73px Georgia,serif;letter-spacing:-3px">solving.</text>
<text x="36" y="295" font-size="95" class="b" fill="#FFCE77">{lang['C++']}</text>
<rect class="cursor" x="{48+51*len(str(lang['C++']))}" y="279" width="32" height="10" fill="#FFCE77"/>
<text x="40" y="326" class="m">PROBLEMS SOLVED IN C++</text>
<rect x="455" y="88" width="405" height="246" fill="#1222B5" stroke="#8591e6"/>
<rect x="455" y="88" width="405" height="32"/>
<rect x="467" y="97" width="12" height="12" fill="none" stroke="#191B21"/>
<path d="M491 98H566M491 103H566M491 108H566M748 98H846M748 103H846M748 108H846" stroke="#191B21"/>
<text x="657" y="109" text-anchor="middle" class="m" fill="#191B21">Skill Monitor</text>
{bars}
<text x="39" y="386" class="m">RANK {rank:,}</text>
<text x="350" y="386" class="m">{badges:02} BADGES</text>
<text x="856" y="386" text-anchor="end" class="m" fill="#FFCE77">100 DAYS / 2026 ✳</text></g>''',
    '.pixel{animation:load 7s ease-in-out infinite}@keyframes load{0%,100%{opacity:.2}15%,85%{opacity:1}}.cursor{animation:blink 1.2s steps(1) infinite}@keyframes blink{50%{opacity:0}}')
    md=f"""**{counts['All']} problems solved** · {counts['Easy']} easy · {counts['Medium']} medium · {counts['Hard']} hard

C++ · {lang['C++']} &nbsp; C · {lang.get('C',0)} &nbsp; Streak · {streak} days

| Topic | Problems |
| --- | ---: |
"""
    md+=''.join(f'| {labels[k]} | {topics[k]} |\n' for k in sorted(labels,key=topics.get,reverse=True))
    md+=f'\n🏅 50 Days Badge 2026 · 100 Days Badge 2026\n\n_Last updated {NOW}_'
    return {'leetcode':art},{'leetcode':md}

def activity(prs):
    dates=sorted({d for d,_,_,_ in prs})[-7:]
    total=Counter(d for d,_,_,_ in prs if d in dates)
    outside=Counter(d for d,r,_,_ in prs if d in dates and not r.startswith(USER+'/'))
    repos={r for d,r,_,_ in prs if d in dates}
    bars=''
    step=min(14,199/max(total.values()))
    for i,d in enumerate(dates):
        x=106+i*106
        n=total[d]
        label=datetime.fromisoformat(d).strftime('%b %d').upper()
        for j in range(n):
            color='#FFCE77' if j>=n-outside[d] else '#F7F6F1'
            bars+=f'<rect class="pixel" style="animation-delay:{i*.89+j*.038:.3f}s" x="{x}" y="{404-j*step-step*.79:.2f}" width="52" height="{step*.79:.2f}" fill="{color}"/>'
        bars+=f'<text x="{x+26}" y="{399-n*step:.1f}" text-anchor="middle" class="m">{n}</text><text x="{x+26}" y="432" class="m" text-anchor="middle">{label}</text>'
    grid=''.join(f'<path d="M82 {406-i*14}H818" stroke="#F7F6F1" stroke-opacity=".13" stroke-dasharray="4 5"/>' for i in range(16))
    return svg(555,f'''<rect width="900" height="555" fill="#E9E6D8"/>
<rect x="32" y="30" width="840" height="500" fill="#191B21"/>
<rect x="25" y="23" width="840" height="500" fill="#F7F6F1" stroke="#191B21" stroke-width="2"/>
<rect x="40" y="37" width="15" height="15" fill="none" stroke="#191B21" stroke-width="2"/>
<path d="M68 38H256M68 42H256M68 46H256M68 50H256M635 38H850M635 42H850M635 46H850M635 50H850" stroke="#191B21"/>
<text x="445" y="51" text-anchor="middle" class="m" fill="#191B21">Activity Monitor — GitHub HD</text>
<rect x="26" y="65" width="838" height="421" fill="#1222B5"/>
<g fill="#F7F6F1"><text x="64" y="150" font-size="80" class="b">{sum(total.values())}<tspan fill="#FFCE77">.</tspan></text>
<text x="67" y="175" class="m">PULL REQUESTS</text>
<g text-anchor="end"><text x="817" y="107" class="m">{len(repos):02} REPOSITORIES</text>
<text x="817" y="134" class="m">{sum(outside.values()):02} EXTERNAL PRs</text>
<text x="817" y="161" class="m" fill="#FFCE77">● ACTIVITY LOG</text></g>
{grid}{bars}
<g class="scanner"><path d="M83 188V409" stroke="#FFCE77" stroke-width="2"/><path d="M77 188H89L83 196Z" fill="#FFCE77"/></g>
<rect x="67" y="455" width="12" height="12"/><text x="89" y="466" class="m">PERSONAL REPOS</text>
<rect x="321" y="455" width="12" height="12" fill="#FFCE77"/><text x="343" y="466" class="m">OPEN SOURCE</text></g>
<text x="43" y="510" class="m">{sum(total.values())} ITEMS / {len(dates):02} ACTIVE DATES</text>
<text x="846" y="510" text-anchor="end" class="m">{dates[0]} — {dates[-1]}</text>''',
    '.scanner{animation:scan 10s linear infinite}.pixel{animation:load 10s ease-in-out infinite}@keyframes load{0%,100%{opacity:.32}8%,85%{opacity:1}95%{opacity:.6}}@keyframes scan{0%{transform:translateX(0);opacity:0}3%{opacity:1}75%{transform:translateX(733px);opacity:1}80%,100%{transform:translateX(733px);opacity:0}}')

def github():
    prs={}
    for page in range(1,11):
        params=dict(q=f'author:{USER} is:pr is:public -repo:{USER}/clone',sort='created',order='desc',per_page=100,page=page)
        data=fetch('https://api.github.com/search/issues?'+url.urlencode(params))
        if data['incomplete_results'] or data['total_count']>1000:
            raise ValueError('Incomplete PR list')
        for item in data['items']:
            r='/'.join(item['repository_url'].split('/')[-2:])
            if not re.fullmatch(r'[\w.-]+/[\w.-]+',r):
                raise ValueError('Invalid repository')
            n=int(item['number'])
            status='merged' if item['pull_request']['merged_at'] else item['state']
            prs[r,n]=(item['created_at'][:10],r,n,status)
        if len(prs)==data['total_count']:
            break
    if len(prs)!=data['total_count'] or not prs:
        raise ValueError('Incomplete data')
    external=[p for p in prs.values() if not p[1].startswith(USER+'/')]
    merged=Counter(r for _,r,_,s in external if s=='merged')
    if not merged:
        raise ValueError('Missing merged contributions')
    art=svg(178,f'''<rect width="900" height="178" fill="#F7F6F1"/>
<text x="36" y="39" class="m" fill="#494C55">OPEN SOURCE / CONTRIBUTION RECORD</text>
<text x="34" y="130" class="b" font-size="70" fill="#253FF4">{sum(merged.values()):02}</text>
<g font-size="20" fill="#191B21" font-weight="bold"><text x="152" y="104">Merged pull</text><text x="152" y="132">requests</text>
<path d="M349 62V145" stroke="#191B21" opacity=".3"/>
<text x="383" y="130" class="b" font-size="70" fill="#253FF4">{len(merged):02}</text>
<text x="495" y="104">External</text><text x="495" y="132">projects</text></g>
<g stroke="#253FF4" stroke-width="5" fill="#F7F6F1"><path d="M724 57V126M796 57V81Q796 101 776 101H745Q724 101 724 120" fill="none"/>
<circle cx="724" cy="49" r="9"/><circle cx="796" cy="49" r="9"/><circle cx="724" cy="134" r="9"/></g>
<circle class="packet" cx="796" cy="64" r="7" fill="#FFCE77" stroke="#191B21" stroke-width="1.5"/>''',
    '.packet{animation:merge 4s ease-in-out infinite}@keyframes merge{0%{transform:translate(0,0);opacity:0}12%{opacity:1}32%{transform:translate(0,22px)}66%{transform:translate(-67px,38px)}85%{transform:translate(-72px,57px);opacity:1}100%{transform:translate(-72px,57px);opacity:0}}')
    projects={'huggingface/peft':'FourierFT selection guidance','laaielichter/Godotwright':'Static analysis and Punjabi localization','deftinfer/llm-mini-infer':'Server process lifecycle helper'}
    descriptions={4187:'FourierFT guidance',204:'Process lifecycle',343:'Constant assignment detection',347:'Extended static analysis',457:'Punjabi localization',459:'Self-comparison detection'}
    md='| Repository | Contribution | Merged |\n| --- | --- | ---: |\n'
    for r in sorted(merged,key=lambda k:list(projects).index(k) if k in projects else 3):
        md+=f'| [**{r}**](https://github.com/{r}) | {projects.get(r,"Public pull requests")} | {merged[r]} |\n'
    md+='\n<details>\n<summary><code>$ git log --oneline</code> &nbsp; Contribution history</summary>\n\n'
    for _,r,n,s in external:
        if s=='closed':
            continue
        desc=descriptions.get(n,'Pull request') if r in projects else 'Pull request'
        md+=f'- [{r.split("/")[-1]} #{n}](https://github.com/{r}/pull/{n}) — {desc} ({s})\n'
    return {'activity':activity(list(prs.values())),'open-source':art},{'github':md+'\n</details>','updated':f'_Last updated {NOW}_'}

def run():
    readme=Path('README.md')
    failures=[]
    for source in (selected,github,leetcode,toolkit,snake):
        try:
            images,sections=source()
            md=readme.read_text()
            for name,value in sections.items():
                start,end=f'<!-- {name} -->',f'<!-- /{name} -->'
                first,tail=md.split(start)
                _,last=tail.split(end)
                md=first+start+'\n\n'+value+'\n\n'+end+last
            for name,value in images.items():
                Path(f'assets/{name}.svg').write_text(value)
            readme.write_text(md)
            if source is selected:
                for stale in Path('assets').glob('pin-[1-6].svg'):
                    if stale.stem not in images:
                        stale.unlink()
            print('Updated',source.__name__)
        except Exception as error:
            print(f'::warning::{source.__name__} update failed: {error}')
            failures.append(source.__name__)
    if failures:
        raise SystemExit('Refresh failed for '+', '.join(failures))

if __name__=='__main__':
    run()
