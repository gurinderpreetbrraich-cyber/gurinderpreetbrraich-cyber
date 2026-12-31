"""Read only public project metadata and manifests. Never execute project code."""
import base64
import json
import os
import re
import time
import tomllib
import urllib.request
from html import escape
from pathlib import Path
from urllib.parse import quote
from xml.etree import ElementTree

OWNER = 'gurinderpreetbrraich-cyber'
# Keep established skills, including tools used outside public repositories.
BASE = {
    'Languages': 'Python|C|C++|Go|JavaScript|TypeScript',
    'Frontend': 'React|Next.js|Tailwind CSS|shadcn/ui|Vite|HTML|CSS',
    'Graphics': 'Three.js|WebGL|GSAP|SVG|Lenis',
    'Backend': 'Node.js|PostgreSQL|OpenAPI|Clerk|Vercel Functions',
    'AI & data': 'Gemini API|NumPy|pandas|Matplotlib|Seaborn',
    'Dev tools': 'Git|GitHub Actions|Docker Compose|Vercel|VS Code|ESLint',
}
# Map direct dependencies to known technologies. Unknown package names stay private.
PACKAGES = {
    'Frontend': {
        'vue':'Vue.js','nuxt':'Nuxt','svelte':'Svelte','@angular/core':'Angular',
        'astro':'Astro','react-native':'React Native','expo':'Expo','@mui/material':'MUI',
        '@tanstack/react-query':'TanStack Query','zustand':'Zustand','redux':'Redux',
        'react-router-dom':'React Router','@reduxjs/toolkit':'Redux Toolkit','sass':'Sass',
        'next':'Next.js','react':'React','vite':'Vite','tailwindcss':'Tailwind CSS',
    },
    'Graphics': {'three':'Three.js','gsap':'GSAP','lenis':'Lenis','framer-motion':'Motion',
                 'motion':'Motion','d3':'D3.js','chart.js':'Chart.js','recharts':'Recharts',
                 'pixi.js':'PixiJS','@react-three/fiber':'React Three Fiber'},
    'Backend': {
        'express':'Express','fastify':'Fastify','@nestjs/core':'NestJS','hono':'Hono',
        'django':'Django','flask':'Flask','fastapi':'FastAPI','sqlalchemy':'SQLAlchemy',
        'prisma':'Prisma','@prisma/client':'Prisma','drizzle-orm':'Drizzle','pg':'PostgreSQL',
        'redis':'Redis','ioredis':'Redis','mongoose':'MongoDB','mongodb':'MongoDB',
        'firebase':'Firebase','@supabase/supabase-js':'Supabase','graphql':'GraphQL',
        'socket.io':'Socket.IO','stripe':'Stripe','@clerk/react':'Clerk','axum':'Axum',
        'github.com/gin-gonic/gin':'Gin','github.com/jackc/pgx/v5':'PostgreSQL',
        'psycopg':'PostgreSQL','celery':'Celery','better-sqlite3':'SQLite',
    },
    'AI & data': {
        'openai':'OpenAI API','@google/genai':'Gemini API','anthropic':'Anthropic API',
        'torch':'PyTorch','tensorflow':'TensorFlow','transformers':'Transformers',
        'scikit-learn':'scikit-learn','langchain':'LangChain','polars':'Polars',
        'opencv-python':'OpenCV','scipy':'SciPy','jupyter':'Jupyter','keras':'Keras',
        'huggingface-hub':'Hugging Face Hub','peft':'PEFT','vllm':'vLLM',
    },
    'Dev tools': {
        'pytest':'pytest','jest':'Jest','vitest':'Vitest','puppeteer':'Puppeteer',
        'playwright':'Playwright','@playwright/test':'Playwright','cypress':'Cypress',
        'eslint':'ESLint','oxlint':'Oxlint','ruff':'Ruff','webpack':'webpack',
        'prettier':'Prettier','electron':'Electron','storybook':'Storybook',
    },
}
FILES = {'dockerfile':'Docker','compose.yaml':'Docker Compose','docker-compose.yml':'Docker Compose',
         'jenkinsfile':'Jenkins','go.mod':'Go modules','cargo.toml':'Cargo','pom.xml':'Maven',
         'build.gradle':'Gradle','build.gradle.kts':'Gradle','makefile':'Make','pnpm-lock.yaml':'pnpm',
         'yarn.lock':'Yarn','bun.lock':'Bun','uv.lock':'uv','package-lock.json':'npm'}
SKIP = {'vendor','node_modules','dist','build','.venv','fixtures','examples','third_party','generated'}
MANIFESTS = {'package.json','requirements.txt','pyproject.toml','cargo.toml','go.mod'}

def api(path):
    headers = {'User-Agent':'CodeHolic-Profile'}
    if os.getenv('GH_TOKEN'):
        headers['Authorization'] = 'Bearer ' + os.environ['GH_TOKEN']
    for attempt in range(3):
        try:
            request = urllib.request.Request('https://api.github.com/' + path, headers=headers)
            with urllib.request.urlopen(request, timeout=20) as response:
                return json.load(response)
        except (OSError, ValueError):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)

def dependencies(name, content):
    if name == 'package.json':
        obj = json.loads(content)
        return set(obj.get('dependencies', {})) | set(obj.get('devDependencies', {}))
    if name == 'go.mod':
        return {line.split()[0] for line in content.replace('require ', '').splitlines()
                if line.strip() and 'indirect' not in line}
    if name == 'cargo.toml':
        obj = tomllib.loads(content)
        return set(obj.get('dependencies', {})) | set(obj.get('dev-dependencies', {}))
    if name == 'pyproject.toml':
        obj = tomllib.loads(content)
        specs = list(obj.get('project', {}).get('dependencies', []))
        specs.extend(obj.get('tool', {}).get('poetry', {}).get('dependencies', {}))
    else:
        specs = content.splitlines()
    return {m[0].lower().replace('_','-') for spec in specs
            if (m := re.match(r'[a-zA-Z0-9_.-]+', spec.strip()))}

def scan():
    groups = {k:set() for k in BASE}
    packages = set()
    page = 1
    examined = 0
    while True:
        repos = api(f'users/{OWNER}/repos?type=owner&per_page=100&page={page}')
        for repo in repos:
            if (repo['private'] or repo['fork'] or repo['archived'] or repo['disabled']
                or repo['owner']['login'].lower() != OWNER or not repo['size']
                or repo['name'].lower() in {OWNER, 'clone'}):
                continue
            root = f"repos/{OWNER}/{quote(repo['name'],safe='')}"
            branch = quote(repo['default_branch'],safe='')
            tree = api(f'{root}/git/trees/{branch}?recursive=1')
            if tree['truncated']:
                raise ValueError('Incomplete Git tree')
            examined += 1
            for lang in api(root+'/languages'):
                if not re.fullmatch(r'[A-Za-z0-9.+# /-]{1,32}',lang):
                    continue
                group = 'Frontend' if lang in {'CSS','HTML','SCSS'} else 'Languages'
                if lang not in {'Dockerfile','Makefile'}:
                    groups[group].add(lang)
            for entry in tree['tree']:
                path = Path(entry['path'])
                if entry['type'] != 'blob' or SKIP.intersection(path.parts):
                    continue
                name = path.name.lower()
                if name in FILES:
                    groups['Dev tools'].add(FILES[name])
                if path.suffix == '.tf':
                    groups['Dev tools'].add('Terraform')
                if name in MANIFESTS and entry.get('size',0) < 512000:
                    blob = api(root+'/git/blobs/'+entry['sha'])
                    content = base64.b64decode(blob['content']).decode('utf-8-sig')
                    packages.update(dependencies(name,content))
        if len(repos) < 100:
            break
        page += 1
    if not examined:
        raise ValueError('No public projects returned')
    for group, mapping in PACKAGES.items():
        groups[group].update(mapping[p] for p in packages & mapping.keys())
    print('Scanned',examined,'public projects')
    return groups

ICONS = ["M4 9l-5 6 5 6m14-12 5 6-5 6M14 4L8 26","M-2 5h27v21H-2zM-2 11h27M3 8h1m4 0h1","M11 1L24 8v14L11 29-2 22V8zM-2 8l13 7 13-7M11 15v14","M-2 4h27v9H-2zM-2 17h27v9H-2zM3 8h2m-2 13h2","M-1 26V16h5v10zm10 0V4h5v22zm10 0V10h5v16z","M-2 4h27v22H-2zM3 10l5 5-5 5m9 0h7"]

def wrap(names):
    lines = []
    line = ''
    for name in names:
        candidate = (line+' · '+name) if line else name
        # Allow extra room for wide capitals and fallback fonts.
        if sum(1.45 if c in 'MW@' else 1.16 if c.isupper() else
               .55 if c in ' i.l·' else 1 for c in candidate) > 44 and line:
            lines.append(line)
            line = name
        else:
            line = candidate
    return lines+[line]

def render(groups):
    y = 74
    frames, rows = [], []
    for i,(group,names) in enumerate(groups.items()):
        lines = wrap(names)
        height = 58+28*(len(lines)-1)
        frames.append(f'{100*i/6:.3f}%{{transform:translateY({y-74}px)}}')
        body = ''.join(f'<text x="250" y="{36+j*28}">{escape(line)}</text>'
                       for j,line in enumerate(lines))
        rows.append(f'''<g transform="translate(0 {y})">
<rect class="highlight" style="animation-delay:{-15+i*2.5}s" x="26" y="1" width="840" height="{height-2}" fill="#253FF4" opacity="0"/>
<path d="{ICONS[i]}" transform="translate(52 14)" fill="none" stroke="#253FF4" stroke-width="2.5" stroke-linejoin="round"/>
<text x="99" y="36" class="label">{escape(group)}</text>{body}
<path d="M26 0H866" stroke="#191B21" opacity=".16"/></g>''')
        y += height
    art = f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="{y+80}" viewBox="0 0 900 {y+80}">
<title>CodeHolic — Developer tools</title>
<style>
text{{font-family:Arial,Helvetica,sans-serif;fill:#191B21;font-size:21px}}
.label{{font-size:22px;font-weight:700;letter-spacing:-.6px}}
.mono{{font:16px monospace;letter-spacing:1px}}
.select{{animation:browse 15s steps(1,end) infinite}}
.highlight{{animation:light 15s steps(1,end) infinite}}
@keyframes light{{0%{{opacity:.1}}16.6667%,100%{{opacity:0}}}}
@keyframes browse{{{''.join(frames)}100%{{transform:translateY(0)}}}}
@media(prefers-reduced-motion:reduce){{.select,.highlight{{animation:none}}}}
</style>
<rect width="900" height="{y+80}" fill="#E9E6D8"/>
<rect x="32" y="30" width="842" height="{y+26}" fill="#191B21"/>
<g stroke="#191B21" stroke-width="2"><rect x="25" y="23" width="842" height="{y+26}" fill="#F7F6F1"/>
<path d="M25 74H867M25 {y}H867M43 40h17v17H43z" fill="none"/>
<path d="M75 40H303M589 40H849M75 45H303M589 45H849M75 50H303M589 50H849M75 55H303M589 55H849"/></g>
<text x="446" y="56" text-anchor="middle" class="label">Developer Toolkit</text>
{''.join(rows)}
<g class="select"><rect x="26" y="75" width="6" height="56" fill="#253FF4"/>
<path d="M827 95v27l7-7 6 11 5-3-6-11h10z" fill="#FFCE77" stroke="#191B21" stroke-width="2"/></g>
<text x="47" y="{y+31}" class="mono">06 GROUPS</text><text x="844" y="{y+31}" class="mono" text-anchor="end">SYSTEM 01 / GB</text></svg>'''
    ElementTree.fromstring(art)
    return art

def toolkit():
    found = scan()
    groups = {}
    for key, values in BASE.items():
        known = values.split('|')
        groups[key] = known + sorted(found[key].difference(known), key=str.lower)
    md = '\n'.join(f'- **{k}** — {" · ".join(names)}' for k,names in groups.items())
    return {'toolkit':render(groups)}, {'toolkit':md}
