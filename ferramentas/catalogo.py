"""Gera o catalogo.json usado em "Descobrir vídeos" (área dos pais).

Uso:  python ferramentas/catalogo.py [pasta-de-cache]
Precisa do yt-dlp. Lê só informações públicas (nome, duração, visualizações) dos canais abaixo.
Com uma pasta de cache já preenchida, não consulta o YouTube de novo.
"""
import json, re, subprocess, sys, tempfile, hashlib, unicodedata, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# Só canais de BAIXO ESTÍMULO (pedido do Felipe): ritmo calmo, poucos cortes, sem música e cores aceleradas.
# código do canal, nome mostrado, grupo padrão
CANAIS = [
    ('UCGs6qb1ohFhDzeHbYeJlsAA', 'Palavra Cantada', 'musica'),
    ('UC0cGVh96osM7yqMu0ENSKKQ', 'Mundo Bita', 'musica'),
    ('UCg1l4dRMIGqBP1LCBKXXrOg', 'Tiquequê', 'musica'),
    ('UC9l2YgG99NDmtKY9eFOrl9A', 'Grupo Triii', 'musica'),
    ('UCesnqHyrxAAubK4n_HJkgdg', 'Super Simple Português', 'musica'),
    ('UChvLhN9ujAWNx9Xsf4vi_vA', 'Hélio Ziskind', 'musica'),
    ('UCaxT_rQp11qQlHbnRIB--tw', 'Peixonauta', 'desenho'),
    ('UC-adUJnjdrRnRlOJGoDtTqw', 'O Show da Luna', 'desenho'),
    ('UCxTmdyNdj-s9t79UjVdLT_g', 'Bluey', 'desenho'),
    ('UCqRYGzyX5WlQem-h31EFpkQ', 'Oi, Duggee', 'desenho'),
    ('UC0uzSknyMFmFV6YrKyglYfQ', 'Daniel Tigre', 'desenho'),
    ('UCebOugugZn859K1Yg9McXjQ', 'Miffy', 'desenho'),
    ('UCTPR0A6Jx55KYAoplx7GcEA', 'Sarah e Pato', 'desenho'),
    ('UCqqXoSg3qoyEi0TcTI1Ubfg', 'Clifford', 'desenho'),
    ('UCxc9Eq3hOuhAbovmyTqBIig', 'Caillou', 'desenho'),
    ('UCtXVrEFdvdS5Gof7XWYw-CA', 'Quintal da Cultura', 'historia'),
    ('UCzPvR5EslYq2S-BTmxZl_iQ', 'Varal de Histórias', 'historia'),
    ('UC9fxSdFjcz5QWDEhYCk_k1w', 'Fafá conta histórias', 'historia'),
    ('UCg3F7JVu-hZ0uYh2E-qaQxA', 'Vila Sésamo', 'aprender'),
    ('UCtBOJ9bEAoMOY9keGK6p2hQ', 'Baby Einstein', 'aprender'),
    ('UCPTUmTdCebzjJJuX3tzx3Lw', 'Sleep Music for Babies', 'soninho'),
]
SO_CALMOS = {'Baby Einstein'}   # destes canais, só entram os vídeos de ninar e relaxar
# Nomes que não entram nem quando aparecem no título de um vídeo de outro canal (o aplicativo usa a mesma lista).
NOMES_FORA = ['pocoyo', 'masha', 'patati', 'ben e holly', 'ben & holly', 'galinha pintadinha', 'bob zoom', 'bobzoom', 'pequerruchos',
              'turminha paraiso', 'cleo e cuquin', 'little baby bum', 'lellobee', 'cocomelon', 'peppa', 'hey bear', 'numberblocks', 'meka']
BUSCAS = [   # reforço de vídeos calmos; só entra o que for dos canais acima
    'Palavra Cantada ninar', 'Mundo Bita hora de dormir', 'Tiquequê ninar', 'Super Simple Português dormir',
    'Hélio Ziskind boa noite', 'Baby Einstein lullaby', 'Bluey português dormir', 'Grupo Triii ninar',
]
FORA = re.compile(r'ao vivo|\blive\b|stream|trailer|teaser|making of|bastidor|entrevista|podcast|#shorts|halloween|'
                  r'dia das bruxas|bruxa|terror|zumbi|assustador|fantasma|monstro|unboxing|sorteio|\bshow completo\b', re.I)
CALMO = re.compile(r'ninar|dormir|soninho|soneca|sonolent|boa noite|lullab|bedtime|sleep|naptime|relax', re.I)

def simples(t): return ''.join(c for c in unicodedata.normalize('NFD', t.lower()) if not unicodedata.combining(c))

def baixar(pasta, nome, alvo, n):
    f = pasta / nome
    if f.exists() and f.stat().st_size: return
    r = subprocess.run(['yt-dlp', '--ignore-config', '--no-warnings', '--flat-playlist', '--encoding', 'utf-8',
        '--extractor-args', 'youtube:lang=pt', '-I', f'1:{n}',
        '--print', '%(id)s|%(duration)s|%(view_count)s|%(channel_id)s|%(title)s', alvo], capture_output=True)
    f.write_bytes(r.stdout)

def ler(pasta, nome):
    for linha in (pasta / nome).read_text('utf-8', 'replace').splitlines():
        p = linha.split('|', 4)
        if len(p) == 5 and re.fullmatch(r'[\w-]{11}', p[0]) and re.fullmatch(r'\d+(\.\d+)?', p[1]):
            yield p[0], int(float(p[1])), p[3], ' '.join(p[4].split())

def bloqueado(vid):
    """True quando o dono não deixa o vídeo tocar fora do YouTube."""
    try:
        urllib.request.urlopen('https://www.youtube.com/oembed?format=json&url=https://www.youtube.com/watch?v=' + vid, timeout=10)
    except urllib.error.HTTPError as e: return e.code in (400, 401, 403, 404)
    except OSError: pass
    return False

def main():
    pasta = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.mkdtemp())
    pasta.mkdir(parents=True, exist_ok=True)
    arq = lambda q: hashlib.md5(q.encode()).hexdigest()[:8] + '.busca'
    tarefas = [(c[1:] + '.UULP', f'https://www.youtube.com/playlist?list=UULP{c[2:]}', 100) for c, _, _ in CANAIS]
    tarefas += [(c[1:] + '.UULF', f'https://www.youtube.com/playlist?list=UULF{c[2:]}', 60) for c, _, _ in CANAIS]
    tarefas += [(arq(q), f'ytsearch25:{q}', 25) for q in BUSCAS]
    with ThreadPoolExecutor(6) as ex: list(ex.map(lambda t: baixar(pasta, *t), tarefas))

    pos = {c: i for i, (c, _, _) in enumerate(CANAIS)}
    vistos, videos = set(), []
    def por(vid, i, seg, tit, novo=None):
        calmo = CALMO.search(tit) or CANAIS[i][2] == 'soninho'
        if vid in vistos or FORA.search(tit) or seg < 40 or seg > (4 * 3600 if calmo else 65 * 60): return
        if any(n in simples(tit) for n in NOMES_FORA) or (CANAIS[i][1] in SO_CALMOS and not calmo): return
        vistos.add(vid)
        videos.append([vid, i, seg, tit[:110]] + ([novo] if novo is not None else []))
    recentes = {}
    for c, i in pos.items():
        rec = list(ler(pasta, c[1:] + '.UULF'))
        recentes[i] = {v[0]: k for k, v in enumerate(rec[:8])}
        for vid, seg, _, tit in ler(pasta, c[1:] + '.UULP'): por(vid, i, seg, tit, recentes[i].get(vid))
        for vid, seg, _, tit in rec: por(vid, i, seg, tit, recentes[i].get(vid))
    for q in BUSCAS:
        for vid, seg, canal, tit in ler(pasta, arq(q)):
            if canal in pos and CALMO.search(tit): por(vid, pos[canal], seg, tit)
    with ThreadPoolExecutor(24) as ex:
        ruins = {v[0] for v, b in zip(videos, ex.map(lambda v: bloqueado(v[0]), videos)) if b}
    total = {n: sum(v[0] in ruins and v[1] == i for v in videos) for i, (_, n, _) in enumerate(CANAIS)}
    videos = [v for v in videos if v[0] not in ruins]
    print(len(ruins), 'bloqueados fora do YouTube, retirados:', {n: q for n, q in total.items() if q})
    destino = Path(__file__).resolve().parent.parent / 'catalogo.json'
    corpo = ',\n'.join(json.dumps(v, ensure_ascii=False, separators=(',', ':')) for v in videos)
    canais = json.dumps([list(c) for c in CANAIS], ensure_ascii=False, separators=(',', ':'))
    destino.write_text(f'{{"canais":{canais},\n"fora":{json.dumps(NOMES_FORA)},\n"videos":[\n{corpo}\n]}}\n', 'utf-8', newline='\n')
    print(len(videos), 'vídeos de', len(CANAIS), 'canais;', destino.stat().st_size // 1024, 'KB')
    for i, (_, n, _) in enumerate(CANAIS): print(f'  {n}: {sum(v[1] == i for v in videos)}', end='')
    print()

if __name__ == '__main__': main()
