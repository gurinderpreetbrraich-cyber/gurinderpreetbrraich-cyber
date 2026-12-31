"""Generate Selected work from the user's public repository pins."""
import json
import os
import re
import textwrap
import time
import urllib.request
from html import escape
from pathlib import Path
from xml.etree import ElementTree

from toolkit import OWNER

QUERY = """
query ProfilePins($user: String!) {
  user(login: $user) {
    pinnedItems(first: 6, types: [REPOSITORY]) {
      totalCount
      nodes {
        ... on Repository {
          nameWithOwner isPrivate description
          primaryLanguage { name }
          languages(first: 5, orderBy: {field: SIZE, direction: DESC}) {
            nodes { name }
          }
          repositoryTopics(first: 5) { nodes { topic { name } } }
        }
      }
    }
  }
}
"""


def pinned_projects():
    request = urllib.request.Request(
        'https://api.github.com/graphql',
        json.dumps({'query': QUERY, 'variables': {'user': OWNER}}).encode(),
        {'Authorization': 'Bearer ' + os.environ['GH_TOKEN'],
         'User-Agent': 'CodeHolic-Profile', 'Content-Type': 'application/json'})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=25) as response:
                result = json.load(response)
            if result.get('errors'):
                raise ValueError('Pin lookup: ' + result['errors'][0]['message'])
            pins = result['data']['user']['pinnedItems']
            if len(pins['nodes']) != pins['totalCount']:
                raise ValueError('Incomplete pinned items')
            return pins['nodes']
        except (OSError, ValueError):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def artwork(index, name, language):
    # Alternate the same palette as the two hand-drawn banners.
    bg, ink, accent = (('#253FF4', '#F7F6F1', '#FFCE77') if index % 2 else
                       ('#E9E6D8', '#191B21', '#253FF4'))
    title = textwrap.shorten(name.replace('-', ' ').replace('_', ' '), 28, placeholder='…')
    if len(title) < 2:
        title = name[:25] + '…'
    title = title[:1].upper() + title[1:]
    width = sum(1.45 if c in 'MWmw' else 1 for c in title)
    size = min(70, int(645 / width))
    label = escape(language[:28].upper())
    mode = (index - 1) % 3
    if mode == 0:
        # Orbiting satellites
        shapes = ''.join(
            f'<g transform="rotate({a})"><ellipse rx="121" ry="42"/>'
            f'<circle cx="121" r="7" fill="{accent}"/></g>' for a in (-36, 0, 36))
        shapes += f'<circle r="18" fill="{accent}"/>'
        frames = '0%,100%{transform:rotate(-7deg)}50%{transform:rotate(7deg)}'
    elif mode == 1:
        # Floating isometric layers
        shapes = ''.join(
            f'<path d="M-104 {y}l104 -37 104 37-104 37Z" fill="{bg}"/>'
            for y in range(40, -41, -16))
        shapes += f'<path d="M-36 -40L0 -54 36 -40 0 -26Z" fill="{accent}"/>'
        frames = '0%,100%{transform:translateY(7px)}50%{transform:translateY(-7px)}'
    else:
        # Rotating signal dial
        shapes = ''.join(f'<path transform="rotate({a})" d="M0 -46V-{91 if a%30==0 else 76}"/>'
                         for a in range(0, 360, 6))
        shapes += f'<circle r="30"/><circle cy="-46" r="9" fill="{accent}"/>'
        frames = 'to{transform:rotate(360deg)}'
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="210" viewBox="0 0 900 210">
<style>
text{{font-family:Arial,Helvetica,sans-serif}}
.motion{{animation:move {18 if mode==2 else 7}s {'linear' if mode==2 else 'ease-in-out'} infinite}}
@keyframes move{{{frames}}}
@media(prefers-reduced-motion:reduce){{.motion{{animation:none}}}}
</style>
<rect width="900" height="210" fill="{bg}"/>
<g fill="{ink}">
<text x="40" y="43" style="font:14px monospace;letter-spacing:1.5px">{index:02} / {label}</text>
<text x="37" y="125" font-size="{size}" font-weight="700" letter-spacing="-1">{escape(title)}</text>
<text x="40" y="172" font-size="21">Selected work · CodeHolic</text></g>
<g transform="translate(706 105)" stroke="{ink if index%2 else accent}" stroke-width="2" fill="none">
<g class="motion">{shapes}</g></g></svg>'''
    ElementTree.fromstring(svg)
    return svg


def card(repo, index, images):
    full = repo['nameWithOwner']
    if not re.fullmatch(r'[a-zA-Z0-9-]+/[a-zA-Z0-9_.-]+', full):
        raise ValueError('Invalid project name')
    name = full.split('/')[1]
    if full in (OWNER+'/argus', OWNER+'/pqc-scanner'):
        original = 'argus' if name == 'argus' else 'pqc'
        svg = Path(f'assets/{original}.svg').read_text()
        images[original] = re.sub(r'>[0-9]{2} / ', f'>{index:02} / ', svg, count=1)
        return Path(f'scripts/{name}.md').read_text().strip()

    language = (repo['primaryLanguage'] or {}).get('name', 'Project')
    stem = f'pin-{index}'
    images[stem] = artwork(index, name, language)
    url = 'https://github.com/' + full
    parts = [f'<a href="{url}"><img width="100%" src="assets/{stem}.svg" alt="{full}"></a>']
    # Keep arbitrary repository descriptions out of Markdown and HTML syntax.
    desc = textwrap.shorten(repo['description'] or '', 250, placeholder='…')
    if desc:
        safe = ''.join(c if c.isalnum() or c==' ' else f'&#{ord(c)};' for c in desc)
        parts.append(f'<p>{safe}</p>')
    tags = [x['name'] for x in repo['languages']['nodes']]
    tags.extend(x['topic']['name'] for x in repo['repositoryTopics']['nodes'])
    labels = [f'<code>{escape(t)}</code>' for t in dict.fromkeys(tags) if len(t) <= 32]
    if labels:
        parts.append(' '.join(labels[:6]))
    parts.append(f'<a href="{url}">{full} ↗</a>')
    return '\n\n'.join(parts)


def selected():
    projects = [r for r in pinned_projects() if not r['isPrivate']
                and r['nameWithOwner'].lower() not in {OWNER+'/'+OWNER, OWNER+'/clone'}]
    images = {}
    cards = [card(repo, i, images) for i,repo in enumerate(projects, 1)]
    print('Selected work:', ', '.join(r['nameWithOwner'] for r in projects) or 'No public pins')
    fallback = f'[Explore my public repositories ↗](https://github.com/{OWNER}?tab=repositories)'
    return images, {'selected': '\n\n---\n\n'.join(cards) or fallback}
