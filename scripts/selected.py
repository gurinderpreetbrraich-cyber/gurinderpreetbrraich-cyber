"""Generate Selected work from the user's public repository pins."""
import json
import os
import re
import textwrap
import time
import urllib.request
from html import escape
from pathlib import Path
from motion import artwork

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

    stem = f'pin-{index}'
    images[stem] = artwork(repo, index)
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
    print('Gemini secret:', 'configured' if os.getenv('GEMINI_FREE_API_KEY') else 'absent, local mode')
    projects = [r for r in pinned_projects() if not r['isPrivate']
                and r['nameWithOwner'].lower() not in {OWNER+'/'+OWNER, OWNER+'/clone'}]
    images = {}
    cards = [card(repo, i, images) for i,repo in enumerate(projects, 1)]
    print('Selected work:', ', '.join(r['nameWithOwner'] for r in projects) or 'No public pins')
    fallback = f'[Explore my public repositories ↗](https://github.com/{OWNER}?tab=repositories)'
    return images, {'selected': '\n\n---\n\n'.join(cards) or fallback}
