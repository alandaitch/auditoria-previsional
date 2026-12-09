# Ampliación por remisiones

La frontera parte de los tres corpus temáticos. Agrupa las citas explícitas a una ley nacional por número y busca ese número en el catálogo oficial de Infoleg. Una identidad única con fecha de publicación hasta el corte puede pasar a descarga. Un número ambiguo, una publicación posterior o una ficha sin fecha quedan en la frontera con su motivo.

El orden de cada ronda prioriza la menor distancia desde los corpus iniciales, los registros con URL de texto en el catálogo, la cantidad de documentos de origen y la cantidad de citas. Cada ronda incorpora las nuevas remisiones extraídas antes de preparar la siguiente. Las citas que ya tenían documento con texto indexado conservan esa versión. La ampliación es acotada por rondas y por presupuesto de fichas.

## Reproducción

Desde la carpeta de la auditoría, instalá las dependencias de `requirements.txt` y usá Lean 4.8.0. La expansión descarga el ZIP oficial y verifica la huella declarada en el corpus inicial. Podés pasar una copia del ZIP con `--catalogo` o preparar la primera frontera sin bajar los textos con `--solo-plan`.

```sh
python3 ampliar_catalogo.py \
  --corpus corpus.json --corpus asignaciones/corpus.json --corpus desempleo/corpus.json \
  --salida ampliacion --rondas 3 --limite 30

CASOS_PREVISIONALES=1 SALIDA_FORMAL=ampliacion/base-corregida bash formales/verificar.sh \
  --corpus corpus.json --corpus asignaciones/corpus.json --corpus desempleo/corpus.json

CASOS_PREVISIONALES=1 SALIDA_FORMAL=ampliacion/formales bash formales/verificar.sh \
  --corpus corpus.json --corpus asignaciones/corpus.json --corpus desempleo/corpus.json \
  --corpus ampliacion/corpus.json

python3 ampliacion/comparar.py \
  ampliacion/base-corregida/referencias-lean.csv ampliacion/formales/referencias-lean.csv
```

`base-corregida/` usa la misma regla de detección de marcas de derogación que la corrida ampliada. `base/` conserva la instantánea previa a esa corrección. `medicion-congelada/` superpone las incorporaciones a aquella instantánea para poder rastrear sus 1.240 remisiones sin volver a extraerlas. Cada `ronda-NN/` contiene su frontera y el manifiesto de selección. El `corpus.json` de esta carpeta guarda los registros nuevos o recuperados, junto con los intentos de descarga. `comparacion.json` recuenta los estados de las remisiones previas antes y después. También cuenta por separado las remisiones detectadas en el nuevo material.

La fecha de corte filtra la publicación registrada en el catálogo. La perspectiva temporal de cada artículo depende de la versión recuperada, generalmente un texto actualizado o el original. Para decidir vigencia, revisá el texto oficial, su historial y las reglas transitorias aplicables. Quedan fuera de esta expansión por remisiones las formas de cita que el extractor aún no reconoce.

## Frontera adicional

La carpeta `segunda-ronda/` conserva la pasada sobre números de la frontera inicial que quedaron sin intentar en los primeros tres manifiestos. La selección usa `--numero`, repetible, sobre la última instantánea ya normalizada. La opción `--seguir-corpus` restringe la siguiente pasada a leyes todavía fuera del catálogo que cita un conjunto recién incorporado.

La pasada `tercera-etapa/` usa como partida el cierre combinado de 330 fichas y vuelve a priorizar leyes fuera de ese catálogo. Los identificadores de `base-corregida/` fijan el origen para medir distancia en el grafo de remisiones. En un mismo nivel se priorizan títulos y sumarios de interés para los tres sectores.

```sh
python3 ampliar_catalogo.py --instantanea ampliacion/final/instantanea.json \
  --semillas ampliacion/base-corregida/instantanea.json --solo-fuera \
  --priorizar 'jubilaci|pensi[oó]n|previsi[oó]n|seguridad social|asignaciones familia|desemple|contrato de trabajo|r[eé]gimen laboral|protecci[oó]n social|riesgos? del trabajo|derecho laboral|empleo' \
  --rondas 2 --limite 45 --salida ampliacion/tercera-etapa
```

La [pasada de decretos](decretos/README.md) incorpora citas a números con año de sanción verificado y registra los homónimos. El [cierre temático](cierre-frontera/README.md) trabaja sobre la salida de esa pasada. `rezagos-iniciales/` inspecciona por separado las 473 citas del primer piloto y conserva las recuperaciones directas. Para ejecutar los corpus ya fijados, usá `bash formales/reproducir-ampliada.sh`. El [cierre de citas](cierre-citas/README.md) recupera los textos que faltaban por rondas y prueba en Lean cada cita cerrada.
