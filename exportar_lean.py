#!/usr/bin/env python3
"""Adapta instantáneas de Infoleg al motor de referencias en Lean."""
import argparse
import hashlib
import json
import re
from pathlib import Path

from auditar import SUFFIXES, SUFFIXES_LARGOS, alias_norma, buscar_remisiones, plain, tiene_marca_de_derogacion


HERE = Path(__file__).resolve().parent


def fuente(localizador, version, sha256):
    return dict(localizador=localizador, version=version, sha256=sha256)


def ruta_articulo(zona, articulo):
    return [zona, 'artículo', articulo]


# Un inciso abre un párrafo con su etiqueta: «a)», «b)», «1)» o «inciso c)».
INCISO_INICIAL = re.compile(r'^\s*(?:inc(?:iso)?\.?\s+)?\(?(?P<etiqueta>[a-zñ]|\d{1,2})\s*\)\s*(?P<resto>\S.*)?$',
                            re.I | re.S)
INCISO_DEROGADO = re.compile(r'^[-.:—–\s]*\(?\s*(?:inciso\s+)?(?:derogado|abrogado|vetado|suprimido)\b', re.I)


# Una norma modificatoria transcribe el texto nuevo de otra norma.
# Infoleg a veces lo publica sin comillas: «Artículo 4°: ...» queda como un artículo más.
VERBO_MODIFICATORIO = re.compile(
    r'\b(?:modif[ií]ca(?:se|nse)|sustit[uú]ye(?:se|nse)|reempl[aá]za(?:se|nse)|incorp[oó]ra(?:se|nse)|'
    r'agr[eé]ga(?:se|nse)|interc[aá]la(?:se|nse)|'
    r'se\s+(?:modifica|sustituye|reemplaza|incorpora|agrega)n?)\b', re.I)
LISTA_MODIFICADA = re.compile(
    rf'\bart[ií]culos?\s+(?P<lista>\d{{1,3}}(?:[º°o])?(?:\s*(?:{SUFFIXES}))?'
    rf'(?:\s*(?:,|\by\b|\be\b)\s*\d{{1,3}}(?:[º°o])?(?:\s*(?:{SUFFIXES}))?)*)', re.I)
ETIQUETA_MODIFICADA = re.compile(rf'(\d{{1,3}})(?:[º°o])?(?:\s*({SUFFIXES}))?', re.I)
SUBDIVISION_PREVIA = re.compile(r'\b(?:incisos?|p[aá]rrafos?|apartados?|puntos?)\b[^,;:]*?\bdel\s*$', re.I)


def articulos_transcriptos(instruccion):
    """Devuelve las etiquetas que la instrucción transcribe: (artículos completos, artículos con un párrafo)."""
    if not VERBO_MODIFICATORIO.search(instruccion) or not instruccion.rstrip().endswith(':'):
        return [], []
    completos, parciales = [], []
    for encontrado in LISTA_MODIFICADA.finditer(instruccion):
        previo = instruccion[max(0, encontrado.start() - 60):encontrado.start()]
        destino = parciales if SUBDIVISION_PREVIA.search(previo) else completos
        for numero, sufijo in ETIQUETA_MODIFICADA.findall(encontrado['lista']):
            etiqueta = numero + (f' {plain(sufijo)}' if sufijo else '')
            if etiqueta not in destino:
                destino.append(etiqueta)
    return completos, parciales


# Infoleg corta etiquetas como «43 undecies»: el sufijo queda al comienzo del texto.
SUFIJO_EN_TEXTO = re.compile(rf'^\s*({SUFFIXES_LARGOS})\b', re.I)
# «Apruébase ... el siguiente texto:» transcribe una norma entera, numerada desde 1.
TRANSCRIPCION = re.compile(r'(?:\bel\s+siguiente(?:\s+texto)?|\bla\s+siguiente\s+(?:manera|forma)|\bcomo\s+sigue|'
                           r'\bdel\s+siguiente\s+modo|\bpor\s+el\s+siguiente)\s*[:.]?\s*$', re.I)
VERBO_INICIAL = re.compile(r'^[-—–.\s]*(?:apru[eé]ba(?:se|nse)|modif[ií]ca(?:se|nse)|sustit[uú]ye(?:se|nse)|'
                           r'incorp[oó]ra(?:se|nse)|der[oó]ga(?:se|nse)|comun[ií]quese|d[eé]se\s+cuenta|'
                           r'reempl[aá]za(?:se|nse))\b', re.I)
# La fórmula de cierre termina el cuerpo. Lo que sigue es otro texto publicado en la misma página.
CIERRE = re.compile(r'^[-—–.\s]*comun[ií]quese(?:\s*,\s*publ[ií]quese|\s+al\s+(?:honorable\s+)?poder\s+ejecutivo)', re.I)
TEXTOS_AGREGADOS = (
    (re.compile(r'errores\s+de\s+imprenta|fe\s+de\s+erratas', re.I), 'FE DE ERRATAS'),
    (re.compile(r'\bdecreta\s*:?\s*$', re.I), 'DECRETO DE PROMULGACIÓN'),
    (re.compile(r'\bresuelven?\s*:?\s*$', re.I), 'RESOLUCIÓN DEL CONGRESO'),
)


def numero_de(etiqueta):
    return int(etiqueta.split()[0]) if etiqueta.split()[0].isdigit() else 0


def etiqueta_de(articulo):
    etiqueta = articulo['articulo']
    sufijo = SUFIJO_EN_TEXTO.match(articulo['texto'][0]) if articulo['texto'] and ' ' not in etiqueta else None
    return etiqueta + f' {plain(sufijo[1])}' if sufijo else etiqueta


def nombre_agregado(cierre):
    final = cierre['texto'][-1] if cierre['texto'] else ''
    for patron, nombre in TEXTOS_AGREGADOS:
        if patron.search(final):
            return nombre
    return 'ANEXO SIN RÓTULO'


def rutas_de_articulos(doc):
    """Asigna una ruta a cada artículo del corpus. La posición de cada artículo no cambia.

    Un artículo transcripto por una instrucción modificatoria cuelga del artículo que lo transcribe:
    [zona, 'artículo', n, 'texto citado', 'artículo', m].
    Un texto publicado después de la fórmula de cierre recibe su propia zona:
    decreto de promulgación, resolución del Congreso, fe de erratas o anexo sin rótulo.
    """
    rutas, zona_agregada, cierre = [], None, None
    duenio, pendientes, parciales, bloque = None, [], [], None
    for articulo in doc.get('articulos', []):
        zona, etiqueta = articulo['zona'], etiqueta_de(articulo)
        numero = numero_de(etiqueta)
        texto_inicial = articulo['texto'][0] if articulo['texto'] else ''
        texto_final = articulo['texto'][-1] if articulo['texto'] else ''
        if duenio is not None and zona == duenio['zona']:
            # El artículo siguiente al del dueño, con verbo propio, es del cuerpo aunque figure en la lista.
            propio = numero == duenio['numero'] + 1 and VERBO_INICIAL.match(texto_inicial)
            if etiqueta in pendientes and not propio:
                pendientes.remove(etiqueta)
            elif etiqueta in parciales and numero != duenio['numero'] + 1:
                parciales = []
            else:
                etiqueta = None
            if etiqueta is not None:
                rutas.append(duenio['ruta'] + ['texto citado', 'artículo', etiqueta])
                completos, nuevos_parciales = articulos_transcriptos(texto_final)
                pendientes += [e for e in completos if e not in pendientes]
                parciales = nuevos_parciales
                continue
            etiqueta = etiqueta_de(articulo)
        if bloque is not None and zona == bloque['zona']:
            consecutivo = numero == bloque['numero'] + 1 or (numero == bloque['numero'] and ' ' in etiqueta)
            propio = numero == bloque['duenio'] + 1 and VERBO_INICIAL.match(texto_inicial)
            if consecutivo and not propio:
                bloque['numero'] = numero
                rutas.append(bloque['ruta'] + ['texto citado', 'artículo', etiqueta])
                continue
        bloque = None
        if zona == 'cuerpo' and cierre is not None and numero <= numero_de(cierre['articulo']):
            zona_agregada = nombre_agregado(cierre)
        cierre = None
        ruta = ruta_articulo(zona_agregada if zona == 'cuerpo' and zona_agregada else zona, etiqueta)
        rutas.append(ruta)
        if CIERRE.match(texto_inicial):
            cierre = articulo
        completos, parciales = articulos_transcriptos(texto_final)
        duenio = dict(zona=zona, ruta=ruta, numero=numero) if completos or parciales else None
        pendientes = completos
        # Una norma entera transcripta, sin artículo nombrado en la instrucción, abre un bloque numerado desde 1.
        if not duenio and any(TRANSCRIPCION.search(p) and not re.search(r'\bart[ií]culo', p, re.I)
                              for p in articulo['texto']):
            bloque = dict(ruta=ruta, zona=zona, numero=0, duenio=numero)
    return rutas


# Una instrucción modificatoria abre el párrafo y presenta el texto nuevo con dos puntos:
# «Sustitúyese el artículo 8 de la Ley 24.156 por el siguiente:». También acepta el subjuntivo «Sustitúyase».
INSTRUCCION = re.compile(
    r'^[-—–.:\s]*(?:modif[ií](?:ca|que)(?:se|nse)|sustit[uú]y[ea](?:se|nse)|reempl[aá](?:za|ce)(?:se|nse)|'
    r'incorp[oó]r[ae](?:se|nse)|agr[eé](?:ga|gue)(?:se|nse)|interc[aá]l[ae](?:se|nse)|'
    r'se\s+(?:modifica|sustituye|reemplaza|incorpora|agrega)n?)\b(?P<tramo>[^:]{0,400}):', re.I)
PROPIA = re.compile(r'\b(?:(?:la\s+)?presente|esta)\s+(?:ley|decreto|resoluci[oó]n)\b', re.I)
# La instrucción puede nombrar la ley sin una cita de artículo: «la Ley de Migraciones N° 25.871», «la ley 19.800 en sus artículos».
LEY_NOMBRADA = re.compile(r'\bley\b(?:\s+de\s+[^\d.;:,]{3,60}?)?\s+(?:n(?:[°º]|ro\.?|\.)\s*)?(\d{1,2}\.\d{3}|\d{4,5})\b', re.I)


def norma_modificada(tramo, propios, anterior):
    """Devuelve el alias de la norma que la instrucción modifica.

    La primera cita con norma nombrada indica la norma modificada. «De la presente ley» indica la propia norma.
    Una instrucción sin norma nombrada sigue con la norma anterior: «Sustitúyese el inciso c) del citado artículo».
    """
    for remision in buscar_remisiones(tramo):
        if remision.alias:
            return None if remision.alias in propios else remision.alias
    if PROPIA.search(tramo):
        return None
    ley = LEY_NOMBRADA.search(tramo)
    if ley:
        alias = f"AR:nacional:Ley:{int(ley[1].replace('.', ''))}"
        return None if alias in propios else alias
    return anterior


def tramos_transcriptos(doc, rutas, posicion, propios):
    """Devuelve, por párrafo, los tramos que transcriben otra norma: [(inicio, alias)].

    Dentro del texto transcripto, «el artículo 8 de la presente ley» nombra a la norma modificada.
    El tramo empieza tras los dos puntos de la instrucción y sigue hasta el final del artículo.
    """
    articulos = doc['articulos']
    ruta, actual = rutas[posicion], None
    if len(ruta) == 6:
        # Artículo transcripto aparte: la instrucción cierra el artículo que lo transcribe.
        duenio = next((i for i in range(posicion - 1, -1, -1) if rutas[i] == ruta[:3]), None)
        final = articulos[duenio]['texto'][-1] if duenio is not None and articulos[duenio]['texto'] else ''
        verbo = VERBO_MODIFICATORIO.search(final)
        if verbo and final.rstrip().endswith(':'):
            actual = norma_modificada(final[verbo.start():final.rstrip().rfind(':')], propios, None)
    salida = []
    for texto in articulos[posicion]['texto']:
        tramos = [(0, actual)] if actual else []
        instruccion = INSTRUCCION.match(texto)
        if instruccion:
            # La instrucción es texto de la propia norma: sus citas sin norma nombrada siguen siendo propias.
            actual = norma_modificada(instruccion['tramo'], propios, actual)
            tramos = [(0, None), (instruccion.end(), actual)]
        salida.append(tramos)
    return salida


def norma_del_tramo(tramos, inicio):
    alias = None
    for desde, valor in tramos:
        if desde <= inicio:
            alias = valor
    return alias


def ubicaciones_de_incisos(doc, rutas):
    """Agrega una ubicación por inciso detectado al comienzo de un párrafo.

    Las ubicaciones van después de los artículos. Así no cambian las posiciones de origen.
    """
    salida = []
    for articulo, ruta in zip(doc.get('articulos', []), rutas):
        for texto in articulo['texto']:
            encontrado = INCISO_INICIAL.match(texto)
            if not encontrado:
                continue
            etiqueta = encontrado['etiqueta'].lower()
            resto = encontrado['resto'] or ''
            salida.append(dict(
                ruta=ruta + ['inciso', etiqueta],
                marcaDerogacion=bool(INCISO_DEROGADO.match(resto)),
                parrafos=[],
            ))
    return salida


def exportar_documento(doc):
    identificador = doc['id']
    ubicaciones, referencias = [], []
    rutas = rutas_de_articulos(doc)
    propios = set(alias_norma(doc)) | set(doc.get('alias_por_decision', []))
    for posicion, articulo in enumerate(doc.get('articulos', [])):
        parrafos_con_remisiones = {}
        marca_derogacion = tiene_marca_de_derogacion(articulo)
        if articulo['zona'] == 'cuerpo' and not marca_derogacion:
            tramos = tramos_transcriptos(doc, rutas, posicion, propios)
            for parrafo, texto in enumerate(articulo['texto']):
                for match in buscar_remisiones(texto):
                    parrafos_con_remisiones[parrafo] = texto
                    # Una cita sin norma nombrada dentro de un texto transcripto apunta a la norma modificada.
                    transcripta = None if match.alias else norma_del_tramo(tramos[parrafo], match.inicio)
                    identificador_destino = (
                        dict(alias=match.alias) if match.alias
                        else dict(alias=transcripta) if transcripta else dict(id=identificador)
                    )
                    referencias.append(dict(
                        idOrigen=identificador, posicionOrigen=posicion,
                        parrafoOrigen=parrafo, inicio=match.inicio, fragmento=match.fragmento,
                        identificador=identificador_destino, destino=ruta_articulo('cuerpo', match.articulo),
                    ))
        ubicaciones.append(dict(
            ruta=rutas[posicion],
            marcaDerogacion=marca_derogacion,
            parrafos=list(parrafos_con_remisiones.items()),
        ))
    ubicaciones.extend(ubicaciones_de_incisos(doc, rutas))
    version = fuente(doc['url'], doc['version'], doc['sha256_html']) if 'articulos' in doc else None
    # «alias_por_decision»: la cita nombra la norma con otro número y una decisión documentada lo corrige.
    alias = list(dict.fromkeys(alias_norma(doc) + list(doc.get('alias_por_decision', []))))
    return dict(id=identificador, alias=alias,
                fuente=version, ubicaciones=ubicaciones), referencias


def leer_corpus(rutas):
    cortes, entradas, fuentes = set(), {}, {}
    for ruta in rutas:
        datos = ruta.read_bytes()
        corpus = json.loads(datos)
        cortes.add(corpus['corte'])
        for nombre, origen in corpus['fuentes'].items():
            tupla = (origen.get('url') or nombre, nombre, origen['sha256'])
            fuentes[tupla] = fuente(*tupla)
        for doc in corpus['documentos']:
            id_doc = doc['id']
            if id_doc in entradas:
                # El criterio de selección puede variar entre corpus temáticos.
                anterior = entradas[id_doc]
                # Una reextracción lee la misma fuente con el adaptador corregido y reemplaza la anterior.
                misma_fuente = all(doc.get(c) == anterior.get(c) for c in ('tipo', 'numero', 'url', 'version',
                                                                            'sha256_html'))
                if misma_fuente and (doc.get('reextraccion') or anterior.get('reextraccion')):
                    if doc.get('reextraccion') and not anterior.get('reextraccion'):
                        entradas[id_doc] = doc
                    continue
                campos = ['tipo', 'numero']
                if 'articulos' in doc and 'articulos' in anterior:
                    campos += ['url', 'version', 'sha256_html', 'articulos']
                if any(doc.get(campo) != anterior.get(campo) for campo in campos):
                    raise ValueError(f'Instantáneas incompatibles para {id_doc}')
                if 'articulos' not in doc and 'articulos' in anterior:
                    continue
            entradas[id_doc] = doc
        digest = hashlib.sha256(datos).hexdigest()
        ruta_absoluta = ruta.resolve()
        localizador = str(ruta_absoluta.relative_to(HERE)) if ruta_absoluta.is_relative_to(HERE) else str(ruta)
        tupla = (localizador, 'instantánea JSON', digest)
        fuentes[tupla] = fuente(*tupla)
    if len(cortes) != 1:
        raise ValueError('Los archivos de entrada deben compartir un mismo corte')
    return cortes.pop(), sorted(entradas.values(), key=lambda d: d['id']), [
        fuentes[k] for k in sorted(fuentes)
    ]


def exportar(rutas, salida):
    corte, docs, fuentes = leer_corpus(rutas)
    documentos, referencias = [], []
    for doc in docs:
        normalizado, remisiones = exportar_documento(doc)
        documentos.append(normalizado)
        referencias.extend(remisiones)
    instantanea = dict(formato=1, corte=corte, fuentes=fuentes,
                      documentos=documentos, referencias=referencias)
    salida.write_text(json.dumps(instantanea, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    return len(documentos), len(referencias)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--corpus', type=Path, action='append',
                        help='instantánea JSON de Infoleg; repetible con un mismo corte')
    parser.add_argument('--salida', type=Path, default=HERE / 'formales' / 'instantanea.json')
    args = parser.parse_args()
    docs, refs = exportar(args.corpus or [HERE / 'corpus.json'], args.salida)
    print(f'{docs} documentos y {refs} remisiones exportados a {args.salida}')


if __name__ == '__main__':
    main()
