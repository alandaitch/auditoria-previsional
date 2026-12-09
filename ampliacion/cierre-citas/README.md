# Cierre de citas pendientes

Esta etapa cierra las citas que la corrida ampliada dejó pendientes. Una cita queda cerrada solo con tres pasos. Primero se identifica la norma. Después se recupera una versión oficial que corresponde al caso. Por último se verifica el artículo o el inciso citado. Una ficha nueva en el catálogo es un paso intermedio. No cierra la cita.

El corte normativo es el 7 de diciembre de 2026. Todas las rondas usan ese corte y el mismo ZIP oficial de Infoleg.

## Alcance

El cierre cubre el sistema previsional. Una cita está en el alcance si su norma de origen cumple una de dos condiciones:

- es una ficha de la partida (`partida/instantanea.json`, 533 fichas);
- su título resumido o su sumario en el catálogo cumple el filtro `TOPIC` de `auditar.py`.

El filtro busca jubilación, pensión, previsión, SIPA, moratoria, haber mínimo y reconocimiento de aportes. La clase `Alcance` de `cerrar.py` aplica la regla. Los CSV de cierre llevan la columna `alcance`. Las citas de fuera del sistema se cuentan, pero sus cadenas de citas no se siguen.

## Partida

`partida/` congela `formales/ampliada` antes de cualquier cambio. La reproducción dio los mismos bytes. La partida tiene 533 fichas, 392 con texto y 7.492 citas. Quedaban 738 citas fuera del catálogo y 401 citas a fichas sin texto. `pendientes.csv` lista esas 1.139 citas. `normas-pendientes.csv` las agrupa por norma para buscar cada texto una sola vez.

## Comandos

Corré todo desde la carpeta de la auditoría.

```sh
python3 ampliacion/cierre-citas/cerrar.py congelar
python3 ampliacion/cierre-citas/cerrar.py identificar --ronda N
python3 ampliacion/cierre-citas/cerrar.py descargar --ronda N --workers 3
python3 ampliacion/cierre-citas/cerrar.py externos
bash formales/reproducir-ampliada.sh
```

- `identificar --ronda N` lee la instantánea de la ronda anterior. Resuelve cada norma citada contra el catálogo. Guarda `ronda-NN/identidad.csv` y `ronda-NN/pendientes.csv`.
- `identificar --solo-previsional` suma a la ronda solo las normas citadas desde el sistema previsional. Rige desde la ronda 20.
- `descargar --ronda N` busca cada texto una sola vez. Guarda `ronda-NN/corpus.json` y `ronda-NN/descargas.csv`. Sin `--reintentar`, conserva los textos ya obtenidos y reintenta los que faltan.
- `descargar` omite las normas con texto en `externos/corpus.json`. Así un texto del Boletín Oficial no compite con otra copia.
- `descargar --solo-cache --reintentar` vuelve a analizar la caché sin descargar. Conserva las fichas de remisión que la ronda pidió.
- `reextraer_arca.py --solo-cache` vuelve a extraer las páginas ARCA de los corpus principales. Compara contra esos corpus, no contra su propia salida.
- `descargar --omitir-servidor HOST` excluye un servidor caído desde el inicio.
- `externos` arma `externos/corpus.json` con las fuentes de `externos/fuentes.json`.
- `reproducir-ampliada.sh` corre Lean con todos los corpus. Después corre `cerrar.py verificar` y prueba el cierre en Lean.
- `SIN_CIERRE=1` omite la etapa de cierre. `SALIDA_FORMAL` cambia la carpeta de salida.
- `boletin.py lote NORMAS.csv` busca y baja el aviso de cada norma de la lista. Columnas: `id`, `tipo`, `numero`, `sancion`, `boletin`. Guarda cada PDF en `externos/bo-<id>/` y el resultado en `externos/boletin-lote.csv`. Si el año no coincide, decide la fecha de publicación.
- `python3 -I facsimil.py <raíz> facsimiles/corpus.json` lee con OCR los facsímiles del lote. Usa tesseract 5.5.1 con `ocr-modelos/spa.traineddata`. `confirmados.json` guarda los encabezados confirmados a ojo. `facsimiles/cache-lecturas/` evita repetir el OCR.

## Fuentes

El orden de búsqueda es fijo:

1. argentina.gob.ar, texto actualizado y texto original.
2. servicios.infoleg.gob.ar, con las URL del catálogo.
3. Biblioteca de ARCA, con la ficha `LEY_C_` o `DEC_C_` de la norma.
4. Fuentes externas verificadas a mano, en `externos/fuentes.json`.
5. SAIJ, del Ministerio de Justicia, con su búsqueda JSON por tipo y número. Para una ley basta el tipo y el número. Para un decreto también debe coincidir la fecha.
6. Boletín Oficial, cuando las vías anteriores fallan. Las carpetas `externos/bo-<id_norma>/` guardan cada aviso.

`bases/` guarda las bases oficiales de datos.jus.gob.ar del 1 de diciembre de 2026: el catálogo de Infoleg y las bases de normas modificadas y modificatorias. `Catalogo` busca primero en `bases/`. No hay una base nacional con el texto completo de las normas.

Cada descarga guarda la URL, la versión, la huella SHA-256 y el resultado. La caché queda en `crudos/` y `crudos-arca/`. Tres fallas transitorias seguidas pausan un servidor por 300 segundos. Tras cuatro pausas, el servidor queda caído para esa corrida. Un error 500 se reintenta, pero no cuenta para la pausa. En argentina.gob.ar ese error afecta a una página puntual.

El 8 de diciembre, servicios.infoleg.gob.ar dio timeouts y después respondió 403. Las rondas lo omitieron con `--omitir-servidor`. www.infoleg.gob.ar responde, pero redirige cada texto a ese servidor.

Entre las 21:28 y las 22:26 UTC, el servidor volvió a responder. Una segunda pasada reintentó los faltantes de las rondas 1 a 13. Recuperó 34 normas. Desde las 22:29 UTC, el servidor respondió «502 Proxy Error», también en páginas que antes respondían. A las 22:55 UTC, una búsqueda en SAIJ dio el mismo error. A las 23:29 UTC, el servidor respondió de nuevo. Una tercera pasada recuperó 12 normas. Otras 11 normas dieron 502 o timeout en cada intento. Sus 26 citas quedaron abiertas hasta el 9 de diciembre.

Para 23 normas posteriores a 1997, argentina.gob.ar respondió 500 o 404 y ARCA dio una página de error. El Boletín Oficial dio el texto de las 23. Cada artículo citado quedó en `externos/fuentes.json` con su página y la huella del PDF. La Ley 24.808 llegó como imagen sin capa de texto: su art. 1 se leyó en un recorte ampliado.

El 9 de diciembre, argentina.gob.ar dio el texto de las 11 normas que servicios.infoleg no entregaba. SAIJ dio el texto de otras 14 normas. Para 62 normas, SAIJ tiene solo la ficha. Para 11 leyes del sistema previsional sin otra fuente, el Boletín Oficial dio el facsímil. `facsimil.py` leyó sus artículos con OCR y cada artículo citado se cotejó a ojo con la imagen.

`boletin.py` busca y descarga avisos del Boletín Oficial. El sitio corta con el código 429 y pide esperar 600 segundos. `externos/boletin-registro.csv` registra cada descarga.

## Decisiones documentadas

- `decisiones.csv` resuelve homónimos por fecha de sanción, fecha de publicación o materia.
- `externos/fuentes.json` transcribe artículos de textos oficiales sin versión HTML. Cada artículo lleva la lectura, la página y la huella del archivo.
- `externos/remisiones.json` registra normas que publican el artículo citado en otra ficha.
- `externos/bloqueos.json` registra los bloqueos con su evidencia oficial.
- `externos/notas.json` agrega notas verificadas a una cita sin cambiar su cierre.
- `externos/cierres-documentados.json` cierra citas del sistema previsional que la prueba Lean no cubre. Cada entrada lleva la regla, la norma, la ruta, el fragmento oficial y la evidencia. `verificar` comprueba cada entrada en cada corrida: el fragmento dentro del artículo de la ficha o la huella del archivo. Un facsímil sin capa de texto exige la lectura visual registrada.

## Correcciones del extractor

Un subagente revisó las 39 alertas «artículo presente en la fuente y no extraído». Diez eran fallas del adaptador. Veintinueve eran citas dentro de un texto transcripto de otra ley.

Cambios en el adaptador ARCA de `auditar.py`:

- Lee los artículos de cada anexo. El rótulo sale del título del anexo o del orden del ancla.
- Acepta encabezados como «ARTCULO.1º. -» y «ARTICULO.60.».
- Etiqueta «ARTÍCULO 149.1» como 149.1, no como 149.
- Arma el artículo desde el título cuando la sección solo trae una nota.
- Separa un «75 bis» derogado publicado dentro de la sección del 75.
- Descarta la sección que solo enlaza el facsímil: «Visualizar texto publicado de la Ley».
- Marca como derogado el artículo con «(Nota de redacción) (DEROGADO …)».

La caché se volvió a analizar con el adaptador nuevo. Las rondas suman 505 artículos. `arca-corregido/` pasa de 23 a 30 fichas.

Cambio en el extractor general de `auditar.py`:

- Lee el encabezado con asterisco: «*ARTICULO 5.-». Infoleg marca así el artículo modificado del texto actualizado.
- Antes, ese artículo quedaba unido al anterior. La corrección separa 49 artículos de 10 normas.
- Un segundo reanálisis de la caché aplicó el cambio a todas las rondas.

Cambios en el exportador `exportar_lean.py`:

- Una cita sin norma nombrada dentro de un texto transcripto apunta a la norma modificada.
- Ejemplo: «el artículo 8º de la presente ley», dentro del nuevo inciso j) del art. 74 de la Ley 24.156, es el art. 8 de la Ley 24.156.
- La instrucción debe abrir el párrafo y nombrar la norma antes de los dos puntos.
- La norma sale de la primera cita con norma nombrada. Si no hay cita, sale de la ley nombrada: «la Ley de Migraciones N° 25.871».
- El cambio redirige 388 citas. De ellas, 210 estaban en la partida.

Cambios en `cerrar.py`:

- Una cita de la partida se reconoce aunque cambie la norma de destino o la posición del artículo de origen.
- Las 210 citas de la partida con destino corregido pasan por los mismos criterios. El resultado queda en `cierre-corregidas.csv`.

## Criterios de cierre

Una cita se cierra con uno de estos motivos:

- artículo verificado;
- artículo e inciso verificados;
- anexo citado;
- artículo localizado en un anexo, con aparición única;
- destino derogado según el texto oficial;
- artículo verificado en el texto aprobado por la norma;
- artículo verificado en el texto al que remite la norma;
- destino inexistente según el texto oficial;
- cierre documentado, con una regla de `externos/cierres-documentados.json`.

La inexistencia sigue una regla estricta. Exige un texto oficial completo y una norma distinta de la cita de origen. El número no puede figurar en ninguna lista de artículos del destino. La numeración debe llegar completa hasta la fórmula de cierre. La regla descarta la cita dentro de un texto transcripto y la cita a un anexo.

`formales/Cierre.lean` prueba cada cierre con ruta única sobre la instantánea final. Para una remisión, la ruta se verifica en la ficha de destino.

Un cierre documentado queda fuera de `cierre.json` y de la prueba Lean. Sus reglas son estas:

- coordenada repetida: la otra copia del número transcribe otra norma;
- inciso con marca «a.», que el extractor no reconoce;
- inciso de un apartado, cuya letra se repite en otro apartado;
- inciso en la versión que fija la propia norma de origen;
- inciso por orden, cuando el texto oficial marca los ítems con guiones;
- artículo con un encabezado que el extractor no separa;
- artículo presente entre artículos sin número que repiten su rótulo;
- destino derogado, cuando una nota oficial deroga el título o el capítulo entero;
- «presente ley» dentro de un texto que se incorpora a otra ley;
- artículo incorporado después del texto original, leído en el texto actualizado;
- artículo leído a ojo en un facsímil del Boletín Oficial;
- norma extranjera, con el artículo verificado en su fuente oficial.

## Rondas

Cada ronda identifica las normas citadas sin texto y busca sus textos. Las rondas 1 a 8 recuperaron la mayor parte. La ronda 9 sumó 3 normas. La ronda 10 sumó el Decreto 834/2026. Las rondas 11 a 13 sumaron 5 normas: son destinos que aparecieron al corregir las citas transcriptas. La ronda 14 integró el Boletín Oficial. La ronda 15 no encontró normas nuevas. Después, dos pasadas por servicios.infoleg sumaron 46 textos. Sus citas llevaron a la ronda 16: 12 normas, 3 con texto. La ronda 17 no encontró normas nuevas. La ronda 18 encontró 2 normas en los textos de la tercera pasada: 1 con texto. La ronda 19 no encontró normas nuevas.

El 9 de diciembre se probó una expansión de las rondas 20 a 22. Solo las pedían citas de fuera del sistema previsional. Esas rondas se retiraron. `identificar --ronda 20 --solo-previsional` no encontró normas nuevas: el sistema previsional convergió.

## Resultado

La corrida final está en `formales/ampliada`. Tiene 1.615 fichas, 1.485 con texto y 15.269 citas.

- Sistema previsional: 2.547 citas. Cerradas: 2.547. Lean prueba 2.520. Las otras 27 son cierres documentados.
- Fuera del sistema previsional: 6.586 citas. Cerradas: 6.204. Abiertas: 382.
- Citas iniciales: 1.139. Cerradas: 1.139. La cita a la Ley 18.838 de Chile cierra con la fuente oficial chilena.
- Citas nuevas de los textos incorporados: 7.784. Cerradas: 7.402. Abiertas: 382, todas fuera del sistema previsional.
- Citas de la partida con destino corregido: 210. Cerradas: 210.
- `formales/Cierre.lean` prueba 8.724 citas cerradas y 8.887 rutas.
- Problemas jurídicos comprobados en esta etapa: 1, el crédito fiscal para capacitación de la Ley 22.317.

`cierre.csv`, `cierre-nuevas.csv` y `cierre-corregidas.csv` dan el detalle por cita. `resumen.json` reúne las cifras. Su clave `sistema_previsional` separa las citas del alcance. Su clave `cierres_documentados` cuenta las reglas aplicadas y los rechazos.

## Citas abiertas

El sistema previsional no tiene citas abiertas. Las 382 abiertas están fuera del alcance. Cada una conserva su origen, el destino buscado, las fuentes consultadas y el bloqueo. Motivos:

- 119: texto oficial no recuperado.
- 80: norma sin identidad oficial resuelta.
- 59: coordenada repetida en el texto.
- 53: inciso no localizado de forma única.
- 23: artículo que la norma citada modifica o nombra en otra ley.
- 20: artículo ausente en la versión consultada.
- 15: autorreferencia a un artículo que el texto no tiene.
- 10: artículo posiblemente en un anexo no recuperado.
- 1: párrafo no localizado.
- 1: artículo presente en la fuente y no extraído.
- 1: artículo ausente en la versión original consultada.

`cierre-nuevas.csv` da el detalle de cada cita.

## Problemas jurídicos y alertas del extractor

`resumen.json` cuenta por separado los problemas jurídicos y las alertas del extractor. Un problema jurídico es una entrada de `hallazgos.json` con `etapa: "cierre de citas"`. Una alerta describe un límite del programa, no un error de la norma.
