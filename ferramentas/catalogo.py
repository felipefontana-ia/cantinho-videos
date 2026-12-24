"""Gera o catalogo.json usado em "Descobrir vídeos" (área dos pais).

Uso:  python ferramentas/catalogo.py [pasta-de-cache]
Precisa do yt-dlp. Lê só informações públicas (nome, duração, visualizações) dos canais abaixo.
Com uma pasta de cache já preenchida, não consulta o YouTube de novo.
"""
import json, re, subprocess, sys, tempfile, hashlib, unicodedata, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# Pedido do Felipe: conteúdo CRISTÃO e, dos outros, só os canais mais TRANQUILOS (baixo estímulo).
# código do canal, nome mostrado, grupo padrão
CANAIS = [
    ('UCnfnFxPtXw50Zygwg9O6O2Q', 'Virtoones', 'crista'),
    ('UCrEgEisv68HIY9gRCCeiEBA', 'Smilingüido', 'crista'),
    ('UCyqktP0Td_6DHyBNiozLsPw', 'Turma do Cristãozinho', 'crista'),
    ('UCgA1r_pMI_SxBo0xATPilbw', 'Bibloos', 'crista'),
    ('UCb08zJgXapidkizIaEN5EfQ', '3 Palavrinhas', 'crista'),
    ('UCyMRcSgL__Zw5jPtO7UI_iA', 'Crianças Diante do Trono', 'crista'),
    ('UCs3YXlMLD8_SExZdR85Bt1A', 'Kids do Louvor', 'crista'),
    ('UCFy3sYiilm2SAN5XpHiRLWw', 'Gabi Soninho', 'crista'),
    ('UC3XnlrM8GnCLgf3zn7DLdBg', 'Kids Sounds', 'crista'),
    ('UC-YZo81stN7YoXvBOCINihA', 'Católicas Neném', 'crista'),
    ('UCGs6qb1ohFhDzeHbYeJlsAA', 'Palavra Cantada', 'musica'),
    ('UChvLhN9ujAWNx9Xsf4vi_vA', 'Hélio Ziskind', 'musica'),
    ('UC0uzSknyMFmFV6YrKyglYfQ', 'Daniel Tigre', 'desenho'),
    ('UCebOugugZn859K1Yg9McXjQ', 'Miffy', 'desenho'),
    ('UCTPR0A6Jx55KYAoplx7GcEA', 'Sarah e Pato', 'desenho'),
    ('UCqqXoSg3qoyEi0TcTI1Ubfg', 'Clifford', 'desenho'),
    ('UCxc9Eq3hOuhAbovmyTqBIig', 'Caillou', 'desenho'),
    ('UCzPvR5EslYq2S-BTmxZl_iQ', 'Varal de Histórias', 'historia'),
    ('UC9fxSdFjcz5QWDEhYCk_k1w', 'Fafá conta histórias', 'historia'),
    ('UCtBOJ9bEAoMOY9keGK6p2hQ', 'Baby Einstein', 'aprender'),
    ('UCPTUmTdCebzjJJuX3tzx3Lw', 'Sleep Music for Babies', 'soninho'),
]
SO_CALMOS = {'Baby Einstein', 'Sleep Music for Babies', '3 Palavrinhas', 'Crianças Diante do Trono', 'Kids do Louvor'}   # destes canais, só entram os vídeos de ninar e relaxar
# Nomes que não entram nem quando aparecem no título de um vídeo de outro canal (o aplicativo usa a mesma lista).
NOMES_FORA = ['pocoyo', 'masha', 'patati', 'ben e holly', 'ben & holly', 'galinha pintadinha', 'bob zoom', 'bobzoom', 'pequerruchos',
              'turminha paraiso', 'cleo e cuquin', 'little baby bum', 'lellobee', 'cocomelon', 'peppa', 'hey bear', 'numberblocks', 'meka']
BUSCAS = [   # reforço de vídeos calmos; só entra o que for dos canais acima
    'Palavra Cantada ninar', 'Hélio Ziskind boa noite', 'Baby Einstein lullaby', '3 Palavrinhas hora de dormir com historinha',
    '3 Palavrinhas baixo estímulo', 'Crianças Diante do Trono DT Babies', 'Virtoones baixo estímulo', 'Smilingüido dormir',
    'Turma do Cristãozinho dormir', 'Bibloos canção de ninar',
]
FORA = re.compile(r'ao vivo|\blive\b|stream|trailer|teaser|making of|bastidor|entrevista|podcast|#shorts|halloween|'
                  r'\brock\b|\brap\b|\bfunk\b|\bdance\b|dançar|remix|músicas animadas|louvor animado|playback|lobisomem|vampiro|caveira|'
                  r'dia das bruxas|bruxa|terror|zumbi|assustador|fantasma|monstro|unboxing|sorteio|\bshow completo\b', re.I)
CALMO = re.compile(r'ninar|dormir|soninho|soneca|sonolent|boa noite|lullab|bedtime|sleep|naptime|relax|dorme|dt babies|baixo est[ií]mulo', re.I)

# Vídeos curtos (Shorts, em pé). Muitos são propaganda, bastidor ou conversa com os pais: só estes canais, e o filtro do título é mais duro.
# canal: o que o título precisa ter ('' = qualquer coisa)
CURTOS = {
    'Virtoones': r'louvor sobre|louvor lindo|noite feliz|vinde adoramos|jazz de louvor|celebrar a cria|descanse em deus|deus fez tudo|qual é a música|tela baixo est|corinhos crist',
    'Varal de Histórias': r'baleia|minhoca|sapo|ratinhos|leão|animais e instrumentos|dormir|manteiga|princesas|posso ficar',
    'Smilingüido': '', 'Turma do Cristãozinho': '', 'Bibloos': '', '3 Palavrinhas': '', 'Crianças Diante do Trono': '', 'Kids do Louvor': '',
    'Kids Sounds': '', 'Católicas Neném': '', 'Palavra Cantada': '', 'Daniel Tigre': '', 'Miffy': '', 'Sarah e Pato': '', 'Clifford': '', 'Baby Einstein': '',
}
CURTO_FORA = re.compile(r"""\bpov\b|💀|🫠|😱|\blink\b|https?:|\.com|clique|inscreva|\bcanal\b|\bcurso|gr[aá]tis|\bpdf\b|\bao vivo\b|\bshow\b|novidade|vem a[ií]|em breve|contagem|
    lançamento|novo clipe|in[eé]dita|remake|confira|copa do mundo|carnaval|sambar|junina|gravação|curiosidade|brigadeiro|presente|natal finalmente|casamento|missa|
    seu (filho|bebê)|filhos|solução|convite|recado|na hora|devocional|marca os amigos|se identifica|internet|regime|inimigo|guerreia|desastros|general|cordeiro|
    se entregou|deixarem|vig[ií]lia|se separam|noite de sono|sem paciência|v[ií]rgula|rima|perguntas?\b|hoje é dia|às vezes|ajuda a gente|esse ou aquele|chame o papai|venha conhecer|
    quantas canções|natal é jesus|assistimos|preparados|liberar|part\.? ?\d|avalanche|tubarão|jeric[oó]|conheça|quando (você|querem|o pão)|personalidade|roubo|pum\b|duplo dry|chega de doces|
    lembrete|semana longa|ah[ií] lo|na loja|valiente|adora a escola|dia dos pais|dias? d[ae]s? mães|halloween|abóbora|alienígena|cruzou a estrada""".replace('\n', '').replace(' ' * 4, ''), re.I)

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

def ler_curtos(pasta, nome):
    """Nas listas de Shorts o YouTube não informa duração nem canal. Tira as hashtags e os restos de pontuação do título."""
    for linha in (pasta / nome).read_text('utf-8', 'replace').splitlines():
        p = linha.split('|', 4)
        if len(p) != 5 or not re.fullmatch(r'[\w-]{11}', p[0]): continue
        yield p[0], ' '.join(re.sub(r'#\S+', ' ', p[4]).split()).strip(' |-–.'), p[4]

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
    tarefas += [(c[1:] + '.UUSH', f'https://www.youtube.com/playlist?list=UUSH{c[2:]}', 100) for c, n, _ in CANAIS if n in CURTOS]
    tarefas += [(arq(q), f'ytsearch25:{q}', 25) for q in BUSCAS]
    with ThreadPoolExecutor(6) as ex: list(ex.map(lambda t: baixar(pasta, *t), tarefas))

    pos = {c: i for i, (c, _, _) in enumerate(CANAIS)}
    vistos, videos = set(), []
    def por(vid, i, seg, tit, novo=None):
        calmo = CALMO.search(tit)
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
    # Curtos vão no fim, com duração 0 (é assim que o aplicativo os reconhece).
    for c, i in pos.items():
        nome = CANAIS[i][1]
        if nome not in CURTOS: continue
        k = 0
        for vid, tit, cru in ler_curtos(pasta, c[1:] + '.UUSH'):
            t = simples(tit)
            if vid in vistos or len(t) < 4 or CURTO_FORA.search(tit) or FORA.search(tit) or not re.search(CURTOS[nome], tit, re.I): continue
            if any(n in t for n in NOMES_FORA) or (nome in SO_CALMOS and not CALMO.search(cru)): continue
            vistos.add(vid)
            videos.append([vid, i, 0, tit[:110]] + ([k] if k < 5 else [])); k += 1
    with ThreadPoolExecutor(24) as ex:
        ruins = {v[0] for v, b in zip(videos, ex.map(lambda v: bloqueado(v[0]), videos)) if b}
    total = {n: sum(v[0] in ruins and v[1] == i for v in videos) for i, (_, n, _) in enumerate(CANAIS)}
    videos = [v for v in videos if v[0] not in ruins]
    print(len(ruins), 'bloqueados fora do YouTube, retirados:', {n: q for n, q in total.items() if q})
    destino = Path(__file__).resolve().parent.parent / 'catalogo.json'
    corpo = ',\n'.join(json.dumps(v, ensure_ascii=False, separators=(',', ':')) for v in videos)
    canais = json.dumps([[*c, 1] if c[1] in SO_CALMOS else list(c) for c in CANAIS], ensure_ascii=False, separators=(',', ':'))
    destino.write_text(f'{{"canais":{canais},\n"fora":{json.dumps(NOMES_FORA)},\n"videos":[\n{corpo}\n]}}\n', 'utf-8', newline='\n')
    print(len(videos), 'vídeos de', len(CANAIS), 'canais;', destino.stat().st_size // 1024, 'KB')
    for i, (_, n, _) in enumerate(CANAIS): print(f'  {n}: {sum(v[1] == i and v[2] > 0 for v in videos)} + {sum(v[1] == i and not v[2] for v in videos)} curtos;', end='')
    print()

if __name__ == '__main__': main()
