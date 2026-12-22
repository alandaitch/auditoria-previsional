# Verificación de remisiones normativas en Lean

El motor arma un índice de documentos y coordenadas a partir de una instantánea. Para cada cita busca primero el documento y después la ubicación. El informe conserva la cita literal, el texto fuente de origen, la versión y los candidatos de destino. La resolución funciona igual para cualquier materia.

## Reproducí las corridas

Desde la carpeta de la auditoría, con Lean 4.8.0 y Python 3.10 o posterior. El adaptador usa el extractor de `auditar.py` y sus dependencias. Podés indicar la ruta de Lean con `LEAN_BIN`.

```sh
bash formales/reproducir-ampliada.sh
python3 actualizar_informe.py

CASOS_PREVISIONALES=1 bash formales/verificar.sh

SALIDA_FORMAL=formales/asignaciones bash formales/verificar.sh \
  --corpus asignaciones/corpus.json

CASOS_DESEMPLEO=1 SALIDA_FORMAL=formales/desempleo bash formales/verificar.sh \
  --corpus desempleo/corpus.json

lean formales/Reglas.lean
```

Cada destino contiene `instantanea.json` y `referencias-lean.csv`. Los pasos de compilación trabajan en una carpeta temporal y dejan ambas salidas después de verificar la corrida. Si repetís `--corpus`, los conjuntos deben compartir una fecha de corte. Los identificadores repetidos se unifican. Si un conjunto tiene una versión indexada y el otro sólo la ficha, se conserva la versión indexada. Dos textos incompatibles para un mismo identificador detienen la unión. El generador de página compara la salida ampliada con el piloto preservado en `ampliacion/base/`.

## Qué comprueba Lean

- **Procedencia y estructura.** Los identificadores de documento son únicos. Cada texto indexado tiene localizador, versión y una huella SHA-256 con formato válido. Los duplicados de una misma coordenada se conservan para el diagnóstico.
- **Evidencia de las remisiones.** Cada fragmento coincide con su párrafo en la posición declarada. Cada estado cumple sus condiciones de número de candidatos, disponibilidad del texto, coincidencia de coordenadas y presencia de una marca de derogación.
- **Propiedades del motor.** Una coordenada con dos o más coincidencias queda ambigua. Un destino indexado exige una coincidencia única, sin marca de derogación y distinta del origen.
- **Cierre de citas.** `Cierre.lean` prueba cada cita cerrada de `ampliacion/cierre-citas/cierre.json` sobre la instantánea final. Para una remisión documentada, la ruta se verifica en la ficha de destino.
- **Reformas con veto.** `Reformas.lean` aplica las reformas del art. 4 de la Ley 22.317 con y sin el veto del Decreto 1507/98. Prueba qué párrafo queda segundo en cada caso y que el texto de ARCA ignora el veto.
- **Casos seleccionados.** La corrida ampliada activa `CASOS_PREVISIONALES`, `CASOS_DESEMPLEO` y `CASOS_SEGURIDAD_LABORAL`. Los tres módulos comprueban remisiones concretas en la misma instantánea. En `Reglas.lean` se pueden reproducir comparaciones de umbrales y topes transcritos, como el máximo de períodos de la asignación por embarazo.

Las propiedades generales de `Motor.lean` se comprueban en el núcleo de Lean. Los teoremas sobre una instantánea se evalúan con `native_decide` y confían en el compilador de Lean. Las huellas vinculan la instantánea con las fuentes que declara el extractor. La prueba valida su formato. La completitud de la extracción, el contexto jurídico de una cita y la determinación de vigencia requieren revisar el texto oficial. Una marca corresponde a una indicación observada en la versión extraída.

El reporte distingue el documento fuera del catálogo, el identificador ambiguo, el documento catalogado sin texto, la coordenada no indexada, la coordenada ambigua, la marca de derogación, la autorreferencia y el destino indexado. Una coordenada no indexada queda pendiente de comprobar en la fuente. Las posiciones de ubicación y párrafo cuentan desde cero. El desplazamiento dentro del párrafo cuenta caracteres Unicode desde cero.

Las mismas comparaciones de umbrales se escriben en Stone con testigo automático: ver [`stone/README.md`](../stone/README.md). Para sumar una comparación al chequeo de Lean, editá `reglas.json` y ejecutá `lean formales/Reglas.lean`. Cada par declara fuente, objeto, grupo, unidad, intervalo de fechas, comparación y valor. Incluí al menos un ejemplo dentro del alcance que produzca respuestas opuestas. El campo `alcance` conserva lo que asumió la transcripción y la interpretación que queda por confirmar.

## Incorporá otro sector

Si el corpus nuevo viene de Infoleg, entregalo con la misma estructura que `corpus.json`. Las reglas del motor quedan en `Motor.lean`. Para ampliar las clases de citas detectadas o incorporar otros formatos, adaptá la extracción y mantené el contrato de la instantánea.

| Campo | Contenido |
| --- | --- |
| `formato`, `corte`, `fuentes` | Versión del contrato, hoy `1`, fecha de corte y fuentes documentales de la instantánea. |
| `documentos[]` | Identificador estable `id`, lista `alias`, `fuente` y lista de `ubicaciones`. Usá `null` y una lista vacía si falta texto. |
| `fuente` | Objeto con `localizador`, `version` y `sha256`. |
| `ubicaciones[]` | `ruta`, booleano `marcaDerogacion` y pares `[número, texto]` bajo `parrafos`. |
| `referencias[]` | `idOrigen`, `posicionOrigen`, `parrafoOrigen`, `inicio`, `fragmento`, `identificador` y `destino`. |
| `identificador` | Objeto `{"id":"…"}` para identidad directa u objeto `{"alias":"…"}` para conservar todas las coincidencias de una designación. |
| `ruta`, `destino` | Lista de segmentos que identifica una ubicación. El adaptador actual usa `["cuerpo","artículo","19"]`; otros adaptadores pueden agregar segmentos para incisos o anexos. |

El adaptador reconoce artículos numerados, listas, rangos de hasta 50 artículos, autorremisiones explícitas y citas a decretos con número y año. Una cita sin norma nombrada dentro de un texto transcripto apunta a la norma modificada. Ejemplo: «el artículo 8 de la presente ley», dentro del texto nuevo de un inciso del art. 74 de la Ley 24.156, es el art. 8 de la Ley 24.156. La instrucción debe abrir el párrafo y nombrar la norma antes de los dos puntos. El tramo transcripto sigue hasta el final del artículo. Un artículo transcripto aparte toma la norma de la instrucción que lo presenta. Para los decretos usa el año de sanción de la ficha o el año escrito en el número oficial. Un alias abreviado puede corresponder a varias normas. El rastreo de decretos compara con el catálogo oficial y evita seleccionar automáticamente homónimos. Cuando la cita nombra un inciso, la corrida general verifica la coordenada del artículo. Agregar los incisos, actos derogatorios completos y anexos al índice requiere evidencia adicional. Los alias de resoluciones pueden incluir tipo, organismo y año.

Si ya tenés una instantánea normalizada, podés pasarla directamente a Lean.

```sh
INSTANTANEA_JSON=otro-sector.json SALIDA_FORMAL=formales/otro-sector \
  bash formales/verificar.sh
```
