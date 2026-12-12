import math, random, re, glob, os, html
from datetime import datetime, timedelta

OUT = '/home/user/blog/out'
SRC = '/home/user/blog/src'
BASE = 'https://raw.githubusercontent.com/gdinizcastro/GuiaAstral/claude/project-thread-v4mx8q/blog/imagens'
os.makedirs(OUT + '/imagens', exist_ok=True)
GOLD = '#DFB365'; CREAM = '#F6E9D5'
W, H = 1200, 675

def stars(seed):
    r = random.Random(seed); s = ''
    for _ in range(140):
        x, y = r.uniform(0, W), r.uniform(0, H); rad = r.choice([0.8, 1, 1.4, 2])
        s += f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rad}" fill="{CREAM}" opacity="{r.uniform(.25,.9):.2f}"/>'
    return s

def ring(cx, cy, r, n=12, w=2):
    s = f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{GOLD}" stroke-width="{w}"/>'
    for i in range(n):
        a = 2 * math.pi * i / n
        s += f'<line x1="{cx+r*.72*math.cos(a):.1f}" y1="{cy+r*.72*math.sin(a):.1f}" x2="{cx+r*math.cos(a):.1f}" y2="{cy+r*math.sin(a):.1f}" stroke="{GOLD}" stroke-width="1.5" opacity=".8"/>'
    s += f'<circle cx="{cx}" cy="{cy}" r="{r*.72}" fill="none" stroke="{GOLD}" stroke-width="1.5" opacity=".8"/>'
    s += f'<circle cx="{cx}" cy="{cy}" r="{r*.38}" fill="none" stroke="{GOLD}" stroke-width="1.2" opacity=".6"/>'
    return s

def dots(cx, cy, r, n, seed, size=7):
    rnd = random.Random(seed); s = ''; pts = []
    for _ in range(n):
        a = rnd.uniform(0, 2 * math.pi); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            if (i + j) % 3 == 0:
                s += f'<line x1="{pts[i][0]:.0f}" y1="{pts[i][1]:.0f}" x2="{pts[j][0]:.0f}" y2="{pts[j][1]:.0f}" stroke="{CREAM}" stroke-width="1" opacity=".35"/>'
    for x, y in pts:
        s += f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{size}" fill="{GOLD}"/>'
    return s

MC = [0]
def moon(cx, cy, r, fill=CREAM):
    MC[0] += 1; i = MC[0]
    return (f'<mask id="m{i}"><rect width="1200" height="675" fill="white"/><circle cx="{cx+r*.45}" cy="{cy-r*.15}" r="{r*.85}" fill="black"/></mask>'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" mask="url(#m{i})"/>')

def sun(cx, cy, r):
    s = ''
    for i in range(16):
        a = 2 * math.pi * i / 16
        s += f'<line x1="{cx+r*1.25*math.cos(a):.1f}" y1="{cy+r*1.25*math.sin(a):.1f}" x2="{cx+r*1.6*math.cos(a):.1f}" y2="{cy+r*1.6*math.sin(a):.1f}" stroke="{GOLD}" stroke-width="3" stroke-linecap="round"/>'
    return s + f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{GOLD}"/>'

def art(kind):
    cx, cy = 600, 337
    if kind == 'mapa':
        return ring(cx, cy, 250, 12, 3) + dots(cx, cy, 170, 9, 3, 9) + dots(cx, cy, 250 * .86, 12, 8, 4)
    if kind == 'historia':
        s = f'<rect x="380" y="130" width="440" height="410" rx="26" fill="#2a3552" stroke="{GOLD}" stroke-width="3"/>'
        for i in range(7):
            y = 185 + i * 48
            s += f'<line x1="430" y1="{y}" x2="{770 - (i % 3) * 60}" y2="{y}" stroke="{GOLD}" stroke-width="3" opacity=".7" stroke-dasharray="14 8"/>'
        return s + moon(300, 200, 50) + sun(900, 480, 34) + dots(cx, 337, 300, 6, 5, 4)
    if kind == 'horoscopo':
        return f'<circle cx="{cx}" cy="{cy}" r="230" fill="none" stroke="{GOLD}" stroke-width="3"/><circle cx="{cx}" cy="{cy}" r="205" fill="none" stroke="{GOLD}" stroke-width="1" opacity=".6"/>' + moon(cx - 20, cy, 130) + ''
    if kind == 'sinastria':
        return ring(480, cy, 200, 12, 3) + ring(720, cy, 200, 12, 3) + dots(480, cy, 130, 5, 2, 7) + dots(720, cy, 130, 5, 9, 7) + f'<path d="M600 300 C 560 250 520 290 600 360 C 680 290 640 250 600 300 Z" fill="{GOLD}" opacity=".9"/>'
    if kind == 'revolucao':
        s = f'<ellipse cx="{cx}" cy="{cy}" rx="330" ry="210" fill="none" stroke="{GOLD}" stroke-width="2" stroke-dasharray="10 10"/>'
        s += f'<circle cx="{cx}" cy="{cy}" r="60" fill="#9fb4e0"/>'
        s += f'<circle cx="{cx}" cy="{cy}" r="52" fill="none" stroke="{GOLD}" stroke-width="2"/>'
        return s + sun(cx + 330, cy, 40) + f'<circle cx="{cx-330}" cy="{cy}" r="10" fill="{CREAM}"/>'
    if kind == 'previsoes':
        s = ring(cx, cy, 260, 12, 3)
        for i in range(12):
            a = 2 * math.pi * (i + .5) / 12
            s += f'<circle cx="{cx+215*math.cos(a):.0f}" cy="{cy+215*math.sin(a):.0f}" r="{9 if i%3 else 14}" fill="{GOLD if i%3 else CREAM}"/>'
        return s + sun(cx, cy, 46)
    if kind == 'trio':
        s = f'<line x1="150" y1="470" x2="1050" y2="470" stroke="{GOLD}" stroke-width="3"/>'
        s += f'<path d="M870 470 A 70 70 0 0 1 1010 470 Z" fill="{GOLD}" opacity=".9"/>'
        return s + sun(300, 250, 70) + moon(600, 250, 80) + f'<text x="870" y="410" font-family="serif" font-size="40" fill="{CREAM}">↑</text>'
    if kind == 'mercurio':
        s = f'<circle cx="{cx}" cy="{cy}" r="90" fill="#9aa4bd"/><circle cx="{cx-25}" cy="{cy-25}" r="14" fill="#7c86a1"/><circle cx="{cx+30}" cy="{cy+30}" r="20" fill="#7c86a1"/><circle cx="{cx+20}" cy="{cy-40}" r="8" fill="#7c86a1"/>'
        s += f'<path d="M 280 420 A 330 220 0 0 1 920 420" fill="none" stroke="{GOLD}" stroke-width="3" stroke-dasharray="12 10"/>'
        s += f'<path d="M 305 395 L 280 420 L 318 440" fill="none" stroke="{GOLD}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>'
        return s + sun(1000, 130, 36)
    if kind == 'hora':
        s = ring(cx, cy, 250, 12, 3)
        s += f'<line x1="{cx}" y1="{cy}" x2="{cx}" y2="{cy-130}" stroke="{CREAM}" stroke-width="8" stroke-linecap="round"/><line x1="{cx}" y1="{cy}" x2="{cx+95}" y2="{cy+55}" stroke="{GOLD}" stroke-width="6" stroke-linecap="round"/><circle cx="{cx}" cy="{cy}" r="12" fill="{GOLD}"/>'
        return s + dots(cx, cy, 285, 6, 6, 5)
    if kind == 'ler':
        s = ring(450, cy, 220, 12, 3) + dots(450, cy, 150, 8, 7, 8)
        s += f'<circle cx="700" cy="300" r="120" fill="{CREAM}" fill-opacity=".08" stroke="{GOLD}" stroke-width="10"/><line x1="785" y1="385" x2="900" y2="500" stroke="{GOLD}" stroke-width="22" stroke-linecap="round"/>'
        return s + dots(700, 300, 60, 3, 12, 8)
    return ''

for n, (kind) in enumerate(['mapa', 'historia', 'horoscopo', 'sinastria', 'revolucao', 'previsoes', 'trio', 'mercurio', 'hora', 'ler']):
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs><radialGradient id="bg" cx="50%" cy="45%" r="75%"><stop offset="0" stop-color="#26335a"/><stop offset="1" stop-color="#0E1426"/></radialGradient></defs>
<rect width="{W}" height="{H}" fill="url(#bg)"/>{stars(n)}{art(kind)}</svg>'''
    open(f'{OUT}/imagens/{kind}.svg', 'w').write(svg)

# ---------- WXR ----------
def to_blocks(body):
    out = []
    for line in body.strip().split('\n'):
        line = line.strip()
        if not line: continue
        if line.startswith('<h2'): out.append(f'<!-- wp:heading -->\n{line}\n<!-- /wp:heading -->')
        elif line.startswith('<h3'): out.append(f'<!-- wp:heading {{"level":3}} -->\n{line}\n<!-- /wp:heading -->')
        elif line.startswith('<p'): out.append(f'<!-- wp:paragraph -->\n{line}\n<!-- /wp:paragraph -->')
        elif line == '<ul>': buf = ['<!-- wp:list -->', '<ul>']
        elif line.startswith('<li'): buf.append('<!-- wp:list-item -->\n' + line + '\n<!-- /wp:list-item -->')
        elif line == '</ul>': buf += ['</ul>', '<!-- /wp:list -->']; out.append('\n'.join(buf))
        else: out.append(line)
    return '\n\n'.join(out)

def cd(s): return '<![CDATA[' + s.replace(']]>', ']]]]><![CDATA[>') + ']]>'
def slugify(s):
    import unicodedata
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')

posts = []
for f in sorted(glob.glob(SRC + '/*.html')):
    head, body = open(f).read().split('\n---\n', 1)
    d = dict(l.split(': ', 1) for l in head.strip().split('\n'))
    posts.append((d, body))

cats = sorted({d['categoria'] for d, _ in posts})
x = ['<?xml version="1.0" encoding="UTF-8" ?>',
     '<rss version="2.0" xmlns:excerpt="http://wordpress.org/export/1.2/excerpt/" xmlns:content="http://purl.org/rss/1.0/modules/content/" xmlns:wfw="http://wellformedweb.org/CommentAPI/" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:wp="http://wordpress.org/export/1.2/">',
     '<channel><title>GuiaAstral</title><link>https://guiaastral.shop</link><description></description><language>pt-BR</language><wp:wxr_version>1.2</wp:wxr_version><wp:base_site_url>https://guiaastral.shop</wp:base_site_url><wp:base_blog_url>https://guiaastral.shop</wp:base_blog_url>',
     '<wp:author><wp:author_id>1</wp:author_id><wp:author_login>admin</wp:author_login><wp:author_email></wp:author_email><wp:author_display_name>GuiaAstral</wp:author_display_name></wp:author>']
for i, c in enumerate(cats, 1):
    x.append(f'<wp:category><wp:term_id>{i}</wp:term_id><wp:category_nicename>{slugify(c)}</wp:category_nicename><wp:category_parent></wp:category_parent><wp:cat_name>{cd(c)}</wp:cat_name></wp:category>')
start = datetime(2026, 12, 12, 9, 0)
for i, (d, body) in enumerate(posts):
    pid, aid = 1001 + i, 2001 + i
    dt = (start - timedelta(days=(len(posts) - 1 - i) * 2)).strftime('%Y-%m-%d %H:%M:%S')
    url = f"{BASE}/{d['imagem']}.png"
    fig = (f'<!-- wp:image {{"sizeSlug":"large","align":"center"}} -->\n<figure class="wp-block-image aligncenter size-large"><img src="{url}" alt="{html.escape(d["alt"])}"/>'
           f'<figcaption class="wp-element-caption">{html.escape(d["alt"])}</figcaption></figure>\n<!-- /wp:image -->')
    content = to_blocks(body).replace('{{IMG}}', fig) if '{{IMG}}' not in body else to_blocks(body).replace('{{IMG}}', '@@IMG@@').replace('@@IMG@@', fig)
    # {{IMG}} line goes through to_blocks as raw line; ok
    x.append(f'''<item><title>{cd(d['titulo'])}</title><link>https://guiaastral.shop/{d['slug']}/</link><pubDate>{datetime.strptime(dt,'%Y-%m-%d %H:%M:%S').strftime('%a, %d %b %Y %H:%M:%S +0000')}</pubDate><dc:creator>{cd('admin')}</dc:creator><guid isPermaLink="false">https://guiaastral.shop/?p={pid}</guid><description></description><content:encoded>{cd(content)}</content:encoded><excerpt:encoded>{cd(d['resumo'])}</excerpt:encoded><wp:post_id>{pid}</wp:post_id><wp:post_date>{cd(dt)}</wp:post_date><wp:post_date_gmt>{cd(dt)}</wp:post_date_gmt><wp:comment_status>{cd('open')}</wp:comment_status><wp:ping_status>{cd('closed')}</wp:ping_status><wp:post_name>{cd(d['slug'])}</wp:post_name><wp:status>{cd('publish')}</wp:status><wp:post_parent>0</wp:post_parent><wp:menu_order>0</wp:menu_order><wp:post_type>{cd('post')}</wp:post_type><wp:post_password>{cd('')}</wp:post_password><wp:is_sticky>0</wp:is_sticky><category domain="category" nicename="{slugify(d['categoria'])}">{cd(d['categoria'])}</category><wp:postmeta><wp:meta_key>{cd('_thumbnail_id')}</wp:meta_key><wp:meta_value>{cd(str(aid))}</wp:meta_value></wp:postmeta><wp:postmeta><wp:meta_key>{cd('_yoast_wpseo_metadesc')}</wp:meta_key><wp:meta_value>{cd(d['meta'])}</wp:meta_value></wp:postmeta><wp:postmeta><wp:meta_key>{cd('_yoast_wpseo_focuskw')}</wp:meta_key><wp:meta_value>{cd(d['palavra'])}</wp:meta_value></wp:postmeta><wp:postmeta><wp:meta_key>{cd('rank_math_description')}</wp:meta_key><wp:meta_value>{cd(d['meta'])}</wp:meta_value></wp:postmeta><wp:postmeta><wp:meta_key>{cd('rank_math_focus_keyword')}</wp:meta_key><wp:meta_value>{cd(d['palavra'])}</wp:meta_value></wp:postmeta></item>''')
    x.append(f'''<item><title>{cd(d['titulo'])}</title><link>{url}</link><pubDate>{datetime.strptime(dt,'%Y-%m-%d %H:%M:%S').strftime('%a, %d %b %Y %H:%M:%S +0000')}</pubDate><dc:creator>{cd('admin')}</dc:creator><guid isPermaLink="false">{url}</guid><description></description><content:encoded>{cd('')}</content:encoded><excerpt:encoded>{cd('')}</excerpt:encoded><wp:post_id>{aid}</wp:post_id><wp:post_date>{cd(dt)}</wp:post_date><wp:post_date_gmt>{cd(dt)}</wp:post_date_gmt><wp:comment_status>{cd('closed')}</wp:comment_status><wp:ping_status>{cd('closed')}</wp:ping_status><wp:post_name>{cd(d['imagem'])}</wp:post_name><wp:status>{cd('inherit')}</wp:status><wp:post_parent>{pid}</wp:post_parent><wp:menu_order>0</wp:menu_order><wp:post_type>{cd('attachment')}</wp:post_type><wp:post_password>{cd('')}</wp:post_password><wp:is_sticky>0</wp:is_sticky><wp:attachment_url>{cd(url)}</wp:attachment_url><wp:postmeta><wp:meta_key>{cd('_wp_attachment_image_alt')}</wp:meta_key><wp:meta_value>{cd(d['alt'])}</wp:meta_value></wp:postmeta></item>''')
x.append('</channel></rss>')
open(OUT + '/guiaastral-blog.xml', 'w').write('\n'.join(x))
print(len(posts), 'posts', cats)
