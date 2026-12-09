#!/usr/bin/env python3
"""Descarga una muestra trazable de Infoleg y señala remisiones para revisar."""
import argparse
import csv
import hashlib
import io
import json
import re
import unicodedata
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple

import requests
from bs4 import BeautifulSoup, Comment, NavigableString

HERE = Path(__file__).resolve().parent
PORTAL = 'https://datos.jus.gob.ar/ar/dataset/base-de-datos-legislativos-infoleg'
NORMATIVA = 'https://www.argentina.gob.ar/normativa/nacional'
CUTOFF = '2026-12-07'
CORE_LAWS = {24241, 24463, 24476, 25413, 25994, 26153, 26222, 26417, 26425, 27260,
             27360, 27426, 27541, 27574, 27609, 27705, 27742, 27802}
CORE_DECREES = {'274/2024', '173/2023', '475/2021', '110/2018', '894/2016', '432/1997',
                '679/1995', '1290/1994', '1120/1994', '460/1999', '1451/2006', '57/2026'}
CORE_IDS = {'17727', '30932', '42422', '381849', '383763', '432767'}
# El último ID es la Res. ANSES 327/2026, posterior al corte de la descarga.
SUPPLEMENTAL_ARCA = {
    '12493': 'DEC_C_001120_1994_07_11',
    '30932': 'LEY_C_021581_1977_01_01',
    '57453': 'DEC_C_000460_1999_05_05',
    '249221': 'LEY_C_027160_2015_07_15',
    '380077': 'DEC_C_000101_2023_02_28',
    '396857': 'DEC_C_000194_2024_02_23',
    '353032': 'DEC_C_000514_2021_08_13',
    '431312': 'DEC_C_001204_2026_10_16',
}
EXCLUDE_RECORDS = {'29658'}  # Decreto de promociones homónimo del reglamentario 679/1995.
EXTRA_RECORDS = {'432767': {'tipo_norma': 'Resolución', 'numero_norma': '327',
                            'fecha_boletin': '2026-12-01', 'titulo_resumido': 'Haberes de diciembre 2026'}}
TOPIC = re.compile(r'jubilaci|pension|previsio|s\.?i\.?p\.?a\.?\b|moratoria|haber minimo|reconocimiento de aportes')
RECURRING = re.compile(r'bono extraordinario|valores vigentes|haberes minimos y maximos|movilidad de las prestaciones|haber minimo garantizado')
ALLOWED = {'Ley', 'Decreto', 'Decreto/Ley', 'Resolución', 'Resolución Conjunta',
           'Resolución General', 'Disposición', 'Acordada', 'Decisión Administrativa'}
# Los sufijos largos van primero: «ter» no debe cortar «terdecies».
SUFFIXES_LARGOS = (r'undecies|duodecies|terdecies|qu[aá]terdecies|quindecies|sexdecies|septendecies|'
                   r'octodecies|novodecies|nonodecies|vicies|unvicies|duovicies|tervicies|qu[aá]tervicies')
SUFFIXES = SUFFIXES_LARGOS + r'|bis|ter|qu[aá]ter|quinquies|sexies|septies|octies|nonies|decies'
# «ARTCULO.1º. -» (Ley 22.021) y «ARTICULO.60.»: la palabra puede perder la «í» o llevar un punto.
HEADING = re.compile(r'^\s*(?:(?:art[ií]?culo\.?|art\.)\s*|(?=\d{1,3}[º°]\s*[-—–]))'
                     r'(\d{1,3})(?:[º°o]|\s*\.\s*[º°o])?'
                     rf'(?:\s*({SUFFIXES}))?'
                     # «ARTÍCULO 149.1.-»: Infoleg numera así los artículos sin número agregados a continuación.
                     r'(?:\.(\d{1,2})(?=\s*[.:–—-]))?'
                     # «Art. 80 y Art. 81 –»: un encabezado puede unificar artículos. La etiqueta es el primero.
                     r'(?:\s*(?:,|y|e)\s*(?:art[ií]culo|art\.)?\s*\d{1,3}(?:[º°o])?(?=\s*(?:,|y|e|[.:–—-])))*'
                     # La mayúscula que sigue al número respeta la caja: «artículo 40 de» no es encabezado.
                     r'\s*(?:[.:–—-]+\s*|$|\s+(?=(?-i:[A-ZÁÉÍÓÚ(])))', re.I)
SINGULAR_ARTICLE = (r'\b(?:art[ií]culo|art\.)\s*(?P<art>\d{1,3})(?:[º°o])?'
                    rf'(?:\s*(?P<extra>{SUFFIXES}))?')
ARTICLE_LABEL = rf'\d{{1,3}}(?:[º°o])?(?:\s*(?:{SUFFIXES}))?'
NATIONAL_DESTINATION = (
    r'(?:la\s+(?:presente\s+)?ley\s*(?:n[°ºo.]\s*)?(?P<law>\d{2}\.?\d{3})(?!\d)'
    r'|(?:el\s+)?decreto\s+(?:n[°ºo.]\s*)?(?P<decree>\d{1,2}(?:\.\d{3})|\d{1,5})'
    r'(?:/(?P<short_date>\d{4}|\d{2})(?!\d)|'
    r'\s+del\s+\d{1,2}\s+de\s+\w+\s+de\s+(?P<long_date>\d{4})(?!\d))'
    r'|la\s+presente\s+ley|esta\s+ley|este\s+decreto|la\s+presente\s+resoluci[oó]n)'
)
ARTICLE_LINK = re.compile(
    SINGULAR_ARTICLE + r'(?:\s*[,º°]\s*|\s+)(?:(?:inciso|apartado|p[aá]rrafo)\s*'
    r'[^.,;]{1,28}?\s+)?(?:de\s+|del\s+(?=decreto\b))' + NATIONAL_DESTINATION, re.I,
)
LIST_DESTINATION = r'\s+(?:de\s+|del\s+(?=decreto\b))' + NATIONAL_DESTINATION
ARTICLE_LIST = re.compile(
    rf'\bart[ií]culos\s+(?P<lista>{ARTICLE_LABEL}(?:\s*,\s*{ARTICLE_LABEL})*'
    rf'\s*,?\s+(?:y|e|o)\s+{ARTICLE_LABEL})' + LIST_DESTINATION,
    re.I,
)
ARTICLE_RANGE = re.compile(
    r'\bart[ií]culos\s+(?P<first>\d{1,3})(?:[º°o])?\s+a\s+(?P<last>\d{1,3})(?:[º°o])?'
    + LIST_DESTINATION, re.I,
)
ARTICLE_LABEL_PARTS = re.compile(rf'(\d{{1,3}})(?:[º°o])?(?:\s*({SUFFIXES}))?', re.I)


class Remision(NamedTuple):
    inicio: int
    fin: int
    fragmento: str
    articulo: str
    alias: str | None


NOTICE = re.compile(r'^\s*\(\s*(?:nota\s+infoleg\b|(?:art[ií]culo|art\.)\s*\d+\b[^)]*?'
                    r'\b(?:sustituido|incorporado|derogado|abrogado|modificado)\b)', re.I)
TAGGED_END = re.compile(r'^(?:antecedentes normativos|honorable congreso de la naci[oó]n)$', re.I)
DEROGATED = re.compile(r'^\s*[-.:—–]*\s*\(?\s*(?:art[ií]culo\s+)?(?:derogado|abrogado|vetado)\b', re.I)


def plain(value):
    return ''.join(c for c in unicodedata.normalize('NFD', value.lower())
                   if unicodedata.category(c) != 'Mn')


def norm_number(value):
    return int(digits) if (digits := value.replace('.', '').strip()).isdigit() else 0


def alias_ley(numero):
    return f'AR:nacional:Ley:{numero}'


def alias_decreto(numero, anio):
    return f'AR:nacional:Decreto:{numero}/{anio}'


def alias_norma(doc):
    if doc['tipo'] == 'Ley' and (numero := norm_number(doc['numero'])):
        return [alias_ley(numero)]
    # Infoleg cataloga los decretos-leyes de 1943-1946 y 1955-1958 como «Decreto/Ley».
    # Las normas los citan como decretos: comparten el alias del decreto.
    if doc['tipo'] not in ('Decreto', 'Decreto/Ley'):
        return []
    numero, _, anio = doc['numero'].partition('/')
    sancion = doc.get('sancion', '')
    if not anio and re.fullmatch(r'\d{4}-\d{2}-\d{2}', sancion):
        anio = sancion[:4]
    numero = norm_number(numero)
    if not numero or not re.fullmatch(r'\d{2}|\d{4}', anio):
        return []
    return [alias_decreto(numero, value) for value in dict.fromkeys((anio, anio[-2:]))]


def alias_remision(match):
    if match['law']:
        return alias_ley(norm_number(match['law']))
    if match['decree']:
        return alias_decreto(norm_number(match['decree']), match['short_date'] or match['long_date'])
    return None


def buscar_remisiones(paragraph):
    encontrado = []
    for match in ARTICLE_LINK.finditer(paragraph):
        suffix = f" {plain(match['extra'])}" if match['extra'] else ''
        encontrado.append(Remision(match.start(), match.end(), match[0], match['art'] + suffix,
                                    alias_remision(match)))
    for match in ARTICLE_LIST.finditer(paragraph):
        alias = alias_remision(match)
        for number, suffix in dict.fromkeys(ARTICLE_LABEL_PARTS.findall(match['lista'])):
            articulo = number + (f' {plain(suffix)}' if suffix else '')
            encontrado.append(Remision(match.start(), match.end(), match[0], articulo, alias))
    for match in ARTICLE_RANGE.finditer(paragraph):
        first, last = int(match['first']), int(match['last'])
        if not 0 < first < last or last - first >= 50:
            continue
        alias = alias_remision(match)
        for number in range(first, last + 1):
            encontrado.append(Remision(match.start(), match.end(), match[0], str(number), alias))
    return sorted(encontrado, key=lambda record: record.inicio)


def download(url, timeout=25):
    response = requests.get(url, timeout=timeout)
    response.raise_for_status()
    return response


def zip_csv(data):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        member = next(name for name in archive.namelist()
                      if name.endswith('.csv') and not name.startswith('__MACOSX'))
        with archive.open(member) as binary:
            field = io.TextIOWrapper(binary, encoding='utf-8-sig', errors='replace', newline='')
            return list(csv.DictReader(field))


def norm_key(row):
    return row['fecha_boletin'], int(row['id_norma'])


def select_records(limit):
    page = download(PORTAL).text
    catalog = {}
    hashes = {}
    for tail in ('base-infoleg-normativa-nacional.zip', 'base-complementaria-infoleg-normas-modificadas.zip',
                 'base-complementaria-infoleg-normas-modificatorias.zip'):
        matches = re.findall(r'https://datos\.jus\.gob\.ar/[^"\s]+' + re.escape(tail), page)
        response = download(matches[0], timeout=55)
        catalog[tail] = zip_csv(response.content)
        hashes[tail] = {'url': response.url, 'sha256': hashlib.sha256(response.content).hexdigest(),
                        'filas': len(catalog[tail])}
    key = 'base-infoleg-normativa-nacional.zip'
    rows = [r for r in catalog.pop(key) if r['fecha_boletin'] <= CUTOFF and r['tipo_norma'] in ALLOWED
            and r['id_norma'] not in EXCLUDE_RECORDS]
    by_id = {r['id_norma']: r for r in rows}
    seeds = set(CORE_IDS)
    for row in rows:
        kind, number = row['tipo_norma'], row['numero_norma']
        if (kind == 'Ley' and norm_number(number) in CORE_LAWS) or (
                kind == 'Decreto' and f'{number}/{row["fecha_sancion"][:4]}' in CORE_DECREES
                and 'PROMOCIONES' not in row['titulo_resumido']):
            seeds.add(row['id_norma'])
    adjacent = set()
    for relations in catalog.values():
        for entry in relations:
            origin, target = entry['id_norma_modificatoria'], entry['id_norma_modificada']
            if target in seeds:
                adjacent.add(origin)
    selected = {}
    for sid in sorted(seeds, key=int):
        selected[sid] = (by_id[sid] if sid in by_id else dict(EXTRA_RECORDS[sid], id_norma=sid), 'núcleo')
    categories = defaultdict(list)
    for sid, row in by_id.items():
        if sid in seeds:
            continue
        title = plain(row['titulo_resumido'] + ' ' + row['titulo_sumario'])
        if not TOPIC.search(title) and sid not in adjacent:
            continue
        # Las liquidaciones mensuales tienen bajo valor marginal para esta muestra.
        recurring = bool(RECURRING.search(title)) or bool(re.search(r'\bhaber(?:es)?\b.*\b(?:minimo|maximo)\b', title))
        group = (row['tipo_norma'] not in {'Ley', 'Decreto', 'Decreto/Ley'}, recurring)
        rank = (sid in adjacent, bool(row['texto_actualizado'] or row['texto_original']), *norm_key(row))
        categories[group].append((rank, sid, row))
    for (administrative, recurring), items in sorted(categories.items()):
        quota = {(False, False): 67, (False, True): 5, (True, False): 32, (True, True): 7}[
            administrative, recurring]
        for _, sid, row in sorted(items, reverse=True)[:quota]:
            if len(selected) >= limit:
                break
            reason = 'relación declarada con el núcleo' if sid in adjacent else 'tema en título'
            selected[sid] = (row, reason)
    return list(selected.values()), hashes


def estilo_de_encabezado(raw, match):
    """Resume la forma de un encabezado: «Art. 4° —», «ARTICULO 69.-» o «Artículo 4°:».

    Cuenta la caja del prefijo y el primer signo que separa la etiqueta del texto.
    Los puntos no cuentan: «Art. 4° —» y «Art. 10. —» tienen la misma forma.
    """
    prefijo = raw[:match.start(1)].strip()
    if not prefijo:
        familia = 'sin prefijo'
    else:
        familia = 'mayúsculas' if prefijo.isupper() else 'otra caja'
    fin_etiqueta = match.end(2) if match[2] else match.end(1)
    signos = re.sub(r'[^:–—-]', '', raw[fin_etiqueta:match.end() + 4]).replace('–', '-')
    return familia, signos[:1]


def structure(html):
    soup = BeautifulSoup(html, 'lxml')
    body = soup.select_one('.infoleg-norma-body')
    if body is None:
        return None
    attachments = []
    for anchor in body.find_all('a', href=True):
        path = anchor['href']
        if path.lower().endswith('.pdf') or ('/archivo' in path and 'anexo' in plain(anchor.get_text(' ', strip=True))):
            attachments.append(path)
    def text_fragments(node):
        if isinstance(node, Comment):
            return
        if isinstance(node, NavigableString):
            yield str(node)
            return
        if node.name in {'script', 'style'}:
            return
        if node.name == 'br':
            yield '\x01'
            return
        if node.name == 'table':
            yield '\x01' + node.get_text(' ', strip=True) + '\x01'
            return
        is_block = node.name in {'p', 'div', 'li', 'blockquote', 'h2', 'h3', 'h4', 'h5'}
        if is_block:
            yield '\x01'
        for child in node.children:
            yield from text_fragments(child)
        if is_block:
            yield '\x01'

    blocks = ''.join(text_fragments(body)).split('\x01')
    articles = []
    current = None
    zone = 'cuerpo'
    inside_amendment = False
    # Una transcripción sin comilla de cierre no debe tragar los artículos siguientes.
    # Un encabezado con la forma del cuerpo y el número siguiente abre un artículo nuevo.
    estilo_cuerpo, ultimo_numero = None, 0
    declared_amendment = re.compile(r'^(?:sustit[uú]yese|reempl[aá]zase|incorp[oó]rase)\s+el\s+art[ií]culo\s+(\d+)', re.I)
    for block in blocks:
        paragraph = re.sub(r'\s+', ' ', block).strip()
        if not paragraph:
            continue
        if TAGGED_END.match(paragraph) and articles:
            break
        if re.fullmatch(r'(?:anexo|ap[eé]ndice)(?:\s+(?:[ivxlcdm]+|\d+))?', paragraph, re.I):
            zone = paragraph.upper()
            current = None
        if NOTICE.match(paragraph):
            if current is not None:
                current['notas'].append(paragraph)
            continue
        # Infoleg marca con un asterisco el artículo modificado del texto actualizado: «*ARTICULO 5.-».
        sin_marca = re.sub(r'^\*\s*', '', paragraph)
        raw = sin_marca.lstrip('“"«')
        quoted_start = raw != sin_marca
        match = HEADING.match(raw)
        sigue_al_cuerpo = bool(match) and not quoted_start and zone == 'cuerpo' and estilo_cuerpo is not None and (
            estilo_de_encabezado(raw, match) == estilo_cuerpo and int(match[1]) == ultimo_numero + 1)
        if sigue_al_cuerpo and inside_amendment:
            inside_amendment = False
        if match and current and not quoted_start and not inside_amendment and not sigue_al_cuerpo:
            instruction = declared_amendment.match(current['texto'][0])
            if instruction and match[1] == instruction[1]:
                current['texto'].append(paragraph)
                continue
        if match and not (quoted_start or inside_amendment):
            label = match[1] + (f'.{match[3]}' if match[3] else '') + (f' {plain(match[2])}' if match[2] else '')
            content = raw[match.end():]
            current = {'articulo': label, 'zona': zone, 'texto': [content], 'notas': [],
                       'marca_derogacion': bool(DEROGATED.match(content))}
            articles.append(current)
            if zone == 'cuerpo':
                estilo = estilo_de_encabezado(raw, match)
                estilo_cuerpo = estilo_cuerpo or estilo
                if estilo == estilo_cuerpo:
                    ultimo_numero = int(match[1])
        elif current is not None:
            current['texto'].append(paragraph)
        if quoted_start and not re.search(r'[”"»][.;, ]*$', raw):
            inside_amendment = True
        if inside_amendment and re.search(r'[”"»][.;, ]*$', raw):
            inside_amendment = False
    return articles, sorted(set(attachments))


def codificacion_web(contenido):
    """Elige la codificación como un navegador: UTF-8 válido o windows-1252.

    El estándar WHATWG trata las etiquetas ISO-8859-1 como windows-1252. Varias páginas de
    servicios.infoleg.gob.ar declaran ISO-8859-1 y usan el guion largo 0x97 de windows-1252.
    """
    try:
        contenido.decode('utf-8')
        return 'utf-8'
    except UnicodeDecodeError:
        return 'windows-1252'


def decodificar_web(contenido):
    if isinstance(contenido, str):
        return contenido
    return contenido.decode(codificacion_web(contenido), errors='replace')


def estructura_servicios(contenido):
    """Adapta una página de servicios.infoleg.gob.ar, sin contenedor de cuerpo, al extractor."""
    # lxml recibe los bytes: con una cadena que declara otra codificación, altera el texto.
    soup = BeautifulSoup(contenido, 'lxml', from_encoding=codificacion_web(contenido))
    cuerpo = soup.body or soup
    for nodo in cuerpo.select('#wrap, header, script, style'):
        nodo.decompose()
    return structure(f'<div class="infoleg-norma-body">{cuerpo.decode_contents()}</div>')


class TituloSinCoincidencia(ValueError):
    """El título de la Biblioteca ARCA no coincide con la ley pedida."""


# El título de cada sección nombra el artículo: «Artículo 6 Texto vigente según DECRETO Nº 70/2023:».
TITULO_ARCA = re.compile(rf'^\s*art[ií]culo\s+(\d{{1,3}})(?:\s*[º°])?(?:\s+({SUFFIXES})\b)?', re.I)
# El título nombra el artículo con su número completo: «Artículo 14:», «Artículo 133 CAPITULO V ...».
# No lo nombran «Artículo 1ro S/N ...», «Artículo 10 mo. Art. S/N ...» ni «Artículo 1000:».
TITULO_COMPLETO = re.compile(rf'^(?!.*\bs\s?/\s?n\b|.*\bsn\b)\s*art[ií]culo\s+\d{{1,3}}(?:\s*[º°])?'
                             rf'(?:\s+(?:{SUFFIXES})\b)?(?![\w/])', re.I)
ROMANOS = ((10, 'X'), (9, 'IX'), (5, 'V'), (4, 'IV'), (1, 'I'))
# Una sección sin texto propio solo enlaza el facsímil del Boletín Oficial: «Visualizar texto publicado de la Ley».
SOLO_FACSIMIL = re.compile(r'^\s*(?:visualizar|ver)\s+(?:el\s+)?texto\s+publicado\b', re.I)
# ARCA marca un artículo derogado con una nota de redacción: «*Art. 4.-(Nota de redacción) (DEROGADO L. 22.415)».
NOTA_DEROGACION = re.compile(r'\(\s*nota\s+de\s+redacci[oó]n\s*\)\s*\(\s*(?:derogad|abrogad|vetad)[oa]\b', re.I)


def titulo_arca(soup, node):
    """Devuelve el título de una sección de la Biblioteca ARCA: «Artículo 14:», «PROMULGACION»."""
    boton = soup.find(id=node['id'] + '_img')
    titulo = boton.find_parent('p', class_='titulo_seccion') if boton is not None else None
    return titulo.get_text(' ', strip=True) if titulo is not None else ''


def romano(numero):
    salida = ''
    for valor, letras in ROMANOS:
        while numero >= valor:
            salida, numero = salida + letras, numero - valor
    return salida


def zona_arca(soup, node):
    """Devuelve la zona de una sección de artículo: el cuerpo o el anexo que la contiene."""
    anexo = node.parent
    if not anexo.get('id', '').startswith('anexo'):
        return 'cuerpo'
    titulo = titulo_arca(soup, anexo)
    if re.match(r'^\s*promulgaci[oó]n\b', titulo, re.I):
        return 'DECRETO DE PROMULGACIÓN'
    # El título rotula el anexo: «ANEXO II - ...» o «ANEXO - ...» si el anexo es único.
    rotulo = re.match(r'^\s*anexo\b\s*(?:([IVXLC]+|\d{1,2})\b)?', titulo, re.I)
    if rotulo:
        marca = rotulo[1] or ''
        return 'ANEXO' + (f' {romano(int(marca))}' if marca.isdigit() else f' {marca.upper()}' if marca else '')
    # Sin rótulo en el título, el ancla numera los anexos en orden: «anexo01__» es el anexo I.
    numero = re.match(r'anexo(\d+)', anexo['id'])
    return 'ANEXO' + (f' {romano(int(numero[1]))}' if numero else '')


def etiqueta_arca(soup, node):
    """Devuelve la etiqueta del artículo de una sección de la Biblioteca ARCA.

    El ancla «articulo0008___» numera las secciones en orden, no los artículos: tras un
    artículo «bis» deja de coincidir. El botón del título de la sección lleva el id del ancla.
    """
    boton = soup.find(id=node['id'] + '_img')
    titulo = boton.find_parent('p', class_='titulo_seccion') if boton is not None else None
    if titulo is not None:
        encontrado = TITULO_ARCA.match(titulo.get_text(' ', strip=True))
        if encontrado:
            return str(int(encontrado[1])) + (f' {plain(encontrado[2])}' if encontrado[2] else '')
    anchor = re.fullmatch(r'articulo(\d+)___', node['id'])
    return str(int(anchor[1])) if anchor else None


def estructura_arca(contenido, number=0):
    """Extrae los artículos de una página de la Biblioteca ARCA."""
    soup = BeautifulSoup(contenido, 'lxml')
    if number:
        title = soup.select_one('h2.titulo_documento')
        expected_title = rf'Ley\s+N[°º.]\s*{number}'
        if title is None or not re.fullmatch(expected_title, title.get_text(' ', strip=True), re.I):
            raise TituloSinCoincidencia(number)
    articles, attachments = [], []
    # Un anexo es una sección con sus propias secciones de artículo: «anexo01__ > articulo0037___37».
    secciones = soup.select('div.info.container > div.section[id^=articulo], '
                            'div.info.container > div.section[id^=anexo] > div.section[id^=articulo]')
    for node in secciones:
        if node.get('style', '').replace(' ', '').lower() == 'display:none':
            continue
        zona = zona_arca(soup, node)
        if zona != 'cuerpo' and node.parent.get('style', '').replace(' ', '').lower() == 'display:none':
            continue
        label = etiqueta_arca(soup, node)
        name = 'infoleg-norma-body'
        version = node.get_text(' ', strip=True)
        nombrado = bool(TITULO_COMPLETO.match(titulo_arca(soup, node)))
        if label and not HEADING.match(version) and DEROGATED.match(version) and nombrado:
            node.insert(0, f'Artículo {label}. ')
        parsed = structure(f'<div class="{name}">{node}</div>')
        # La sección no da artículos y el título lo nombra: «*Art. 4.-», «rt. 14.-», «“ARTÍCULO 133.-»
        # o solo la nota «Modificado por». El encabezado sale del título.
        if label and version and nombrado and not (parsed and parsed[0]) and not SOLO_FACSIMIL.match(version):
            node.insert(0, f'Artículo {label}. ')
            parsed = structure(f'<div class="{name}">{node}</div>')
            if parsed and parsed[0] and NOTA_DEROGACION.search(' '.join(parsed[0][0]['texto'][:1])):
                parsed[0][0]['marca_derogacion'] = True
        if parsed and parsed[0] and label and parsed[0][0]['articulo'] != label:
            # Un encabezado unificado («Art. 80 y Art. 81 –») lleva el texto de los dos artículos.
            encabezado = re.match(r'^[^–—:]{0,40}', version)
            if label.split()[0] in re.findall(r'\d+', encabezado[0] if encabezado else ''):
                parsed[0][0]['articulo'] = label
        if not parsed or not parsed[0] or (label and parsed[0][0]['articulo'] != label):
            continue
        article, *embedded = parsed[0]
        propios = []
        for sub in embedded:
            # «ARTICULO 75 bis - Artículo derogado ...» en la sección del 75: ARCA publica ahí otro artículo.
            if (' ' in sub['articulo'] and sub['articulo'].split()[0] == article['articulo'].split()[0]
                    and sub['marca_derogacion']):
                propios.append(sub)
                continue
            article['texto'].append(f"Texto citado: artículo {sub['articulo']}. " + ' '.join(sub['texto']))
        for nuevo in (article, *propios):
            if zona != 'cuerpo':
                nuevo['zona'] = zona
            articles.append(nuevo)
        attachments.extend(parsed[1])
    return articles, sorted(set(attachments))


def arca_record(doc):
    path = SUPPLEMENTAL_ARCA.get(doc['id'])
    date = doc.get('sancion', '')
    number = norm_number(doc['numero']) if doc['tipo'] == 'Ley' else 0
    if not path and number and re.fullmatch(r'\d{4}-\d{2}-\d{2}', date):
        path = f"LEY_C_{number:06d}_{date.replace('-', '_')}"
    if not path:
        return doc
    try:
        response = download(f'https://biblioteca.afip.gob.ar/dcp/{path}', timeout=8)
        try:
            articles, attachments = estructura_arca(response.content, number)
        except TituloSinCoincidencia:
            doc['intentos'].append('biblioteca ARCA: título sin coincidencia')
            return doc
        if articles:
            doc.update(url=response.url, version='biblioteca ARCA', articulos=articles,
                       adjuntos=attachments, sha256_html=hashlib.sha256(response.content).hexdigest())
        doc['intentos'].append('biblioteca ARCA: 200')
    except requests.RequestException as error:
        doc['intentos'].append(f'biblioteca ARCA: {type(error).__name__}')
    return doc


def fetch_record(item):
    row, reason = item
    sid = row['id_norma']
    choices = ['actualizacion', 'texto'] if row.get('texto_actualizado') else ['texto', 'actualizacion']
    doc = {'id': sid, 'tipo': row['tipo_norma'], 'numero': row['numero_norma'], 'criterio': reason,
           'publicacion': row['fecha_boletin'], 'sancion': row.get('fecha_sancion', ''),
           'titulo': row['titulo_resumido'], 'intentos': []}
    for suffix in choices:
        url = f'{NORMATIVA}/{sid}/{suffix}'
        try:
            response = requests.get(url, timeout=12)
            doc['intentos'].append(f'{suffix}: {response.status_code}')
            if not response.ok:
                continue
            parsed = structure(response.content)
            if parsed and parsed[0]:
                doc.update(url=response.url, version=suffix, articulos=parsed[0], adjuntos=parsed[1],
                           sha256_html=hashlib.sha256(response.content).hexdigest())
                return doc
        except requests.RequestException as error:
            doc['intentos'].append(type(error).__name__)
    return arca_record(doc)


def tiene_marca_de_derogacion(article):
    if article['marca_derogacion']:
        return True
    first = next((paragraph for paragraph in article['texto'] if paragraph.strip()), '')
    return bool(DEROGATED.match(first))


def inspect(docs):
    aliases = defaultdict(list)
    indexed = {}
    for doc in docs:
        if 'articulos' in doc:
            indexed[doc['id']] = defaultdict(list)
            for article in doc['articulos']:
                if article['zona'] == 'cuerpo':
                    indexed[doc['id']][article['articulo']].append(article)
        for alias in alias_norma(doc):
            aliases[alias].append(doc)
    alerts = []
    references = Counter()
    for doc in docs:
        for article in doc.get('articulos', []):
            if tiene_marca_de_derogacion(article) or article['zona'] != 'cuerpo':
                continue
            for paragraph in article['texto']:
                for match in buscar_remisiones(paragraph):
                    target_article = match.articulo
                    targets = aliases.get(match.alias, []) if match.alias else [doc]
                    target_url = ''
                    if len(targets) != 1 or targets[0]['id'] not in indexed:
                        status = 'fuera del índice o ambiguo'
                    else:
                        target = targets[0]
                        target_id = target['id']
                        target_url = target['url']
                        matches = indexed[target_id].get(target_article, [])
                        if not matches:
                            status = 'artículo no indexado'
                        elif len(matches) > 1:
                            status = 'numeración ambigua en la extracción'
                        elif tiene_marca_de_derogacion(matches[0]):
                            status = 'destino marcado como derogado'
                        elif target_id == doc['id'] and target_article == article['articulo']:
                            status = 'autorreferencia'
                        else:
                            status = 'destino indexado'
                    references[status] += 1
                    if status != 'destino indexado':
                        alerts.append({'estado': status, 'documento': doc['id'], 'tipo': doc['tipo'],
                                       'numero': doc['numero'], 'origen': article['articulo'],
                                       'referencia': match.fragmento, 'fuente': doc['url'], 'fuente_destino': target_url,
                                       'contexto': paragraph[max(0, match.inicio - 150):match.fin + 150]})
    return references, alerts


def write_csv(path, rows, fields):
    with path.open('w', encoding='utf-8', newline='') as output:
        writer = csv.DictWriter(output, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--limit', type=int, default=145)
    parser.add_argument('--refresh', action='store_true', help='vuelve a descargar índice y textos')
    parser.add_argument('--manifest', type=Path, help='manifiesto JSON de documentos de otro sector')
    parser.add_argument('--output', type=Path, default=HERE, help='directorio de resultados')
    parser.add_argument('--reuse', action='append', type=Path, default=[],
                        help='reutiliza la extracción de IDs compartidos desde otro corpus')
    parser.add_argument('--fallback-arca', action='store_true',
                        help='recupera en la Biblioteca ARCA documentos sin texto indexado')
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    corpus_path = output / 'corpus.json'
    if args.refresh or not corpus_path.exists():
        if args.manifest:
            manifest = args.manifest.read_bytes()
            extra = json.loads(manifest)
            if extra['corte'] != CUTOFF:
                raise ValueError('El corte del manifiesto debe coincidir con el del corpus.')
            selected = [(row, extra['sector']) for row in extra['normas']]
            sources = {args.manifest.name: {'sha256': hashlib.sha256(manifest).hexdigest(),
                                            'filas': len(selected)}}
        else:
            selected, sources = select_records(args.limit)
        print(f'Ingesta de {len(selected)} registros seleccionados…', flush=True)
        with ThreadPoolExecutor(max_workers=8) as pool:
            docs = list(pool.map(fetch_record, selected))
        corpus = {'corte': CUTOFF, 'fuentes': sources, 'documentos': docs}
        corpus_path.write_text(json.dumps(corpus, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    else:
        corpus = json.loads(corpus_path.read_text(encoding='utf-8'))
        docs = corpus['documentos']
    if args.reuse:
        reused = {}
        for source in args.reuse:
            additional = json.loads(source.read_text(encoding='utf-8'))
            if additional['corte'] != corpus['corte']:
                raise ValueError('El corpus a reutilizar debe compartir el mismo corte.')
            reused.update({d['id']: d for d in additional['documentos'] if d.get('articulos')})
        docs = [dict(reused[d['id']], criterio=d['criterio'], publicacion=d['publicacion'] or
                     reused[d['id']]['publicacion']) if d['id'] in reused else d for d in docs]
    if args.fallback_arca:
        docs = [arca_record(doc) if 'articulos' not in doc or doc.get('version') == 'biblioteca ARCA' else doc
                for doc in docs if doc['id'] not in EXCLUDE_RECORDS]
    if args.fallback_arca or args.reuse:
        corpus['documentos'] = docs
        corpus_path.write_text(json.dumps(corpus, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    counts, alerts = inspect(docs)
    summary = {'corte': corpus['corte'], 'seleccionados': len(docs),
               'con_articulos_extraidos': sum('articulos' in doc for doc in docs),
               'articulos_extraidos_incluye_zonas': sum(len(doc.get('articulos', [])) for doc in docs),
               'tipos_seleccionados': Counter(doc['tipo'] for doc in docs),
               'versiones': Counter(doc.get('version', 'sin artículos extraídos') for doc in docs),
               'remisiones_explicitas': sum(counts.values()), 'resultados_remisiones': counts}
    (output / 'cobertura.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    write_csv(output / 'alertas.csv', alerts, ('estado', 'documento', 'tipo', 'numero', 'origen', 'referencia',
                                            'fuente', 'fuente_destino', 'contexto'))
    manifest = [dict(doc, cantidad_articulos=len(doc.get('articulos', [])),
                     intentos=' | '.join(doc['intentos'])) for doc in docs]
    write_csv(output / 'fuentes.csv', manifest, ('id', 'tipo', 'numero', 'publicacion', 'titulo', 'criterio',
                                               'version', 'url', 'cantidad_articulos', 'sha256_html', 'intentos'))
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)


if __name__ == '__main__':
    main()
