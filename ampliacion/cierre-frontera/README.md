# Cierre temático de remisiones pendientes

La pasada comienza por las remisiones que Lean clasificó como documento fuera del catálogo o documento catalogado sin texto indexado. Cruza las citas a leyes y decretos con la versión verificada del catálogo Infoleg y conserva sólo identidades elegibles según el corte de publicación. Deduplica las variantes de una cita por identificador oficial.

Un destino entra en la selección si su título o sumario tiene afinidad temática con previsión, asignaciones, desempleo, trabajo, riesgos, seguros o controles, o si lo citan al menos dos documentos distintos. Se alternan las categorías y, dentro de cada categoría, se prioriza la cantidad de documentos citantes. Las fichas ya presentes sólo se reintentan si hay una ruta oficial de ARCA que no consta en su historial.

`manifiesto.json` registra las fichas solicitadas. `seleccion.csv` muestra el criterio y la cobertura esperada. `descargas.csv` conserva el resultado de cada consulta. `corpus.json` reúne los nuevos documentos y las recuperaciones que aportaron texto indexable. `comparacion.json` mide qué pasa con las mismas remisiones de la base y cuenta aparte las aparecidas en el material nuevo.

Desde la carpeta de la auditoría, con la misma instantánea base y el ZIP oficial en caché:

```sh
SALIDA_FORMAL=ampliacion/cierre-frontera/base bash formales/verificar.sh \
  --corpus corpus.json --corpus asignaciones/corpus.json --corpus desempleo/corpus.json \
  --corpus ampliacion/corpus.json --corpus ampliacion/segunda-ronda/corpus.json \
  --corpus ampliacion/citas-nuevas/corpus.json --corpus ampliacion/recuperadas/corpus.json \
  --corpus ampliacion/tercera-etapa/corpus.json --corpus ampliacion/seguridad-laboral/corpus.json \
  --corpus ampliacion/decretos/corpus.json

python3 ampliacion/cierre-frontera/ampliar.py \
  --instantanea ampliacion/cierre-frontera/base/instantanea.json \
  --referencias ampliacion/cierre-frontera/base/referencias-lean.csv \
  --salida ampliacion/cierre-frontera/reproducida

python3 ampliacion/comparar.py ampliacion/cierre-frontera/base/referencias-lean.csv \
  ampliacion/cierre-frontera/lean/referencias-lean.csv --salida ampliacion/cierre-frontera/reproducida
```

La condición de pendiente mide disponibilidad del documento y del texto en la instantánea. Las coordenadas faltantes o ambiguas y las marcas de derogación conservan sus propios estados.

## Resultado de esta pasada

De 70 destinos consultados, se incorporaron 57 fichas nuevas y 26 textos indexados. Lean verificó 529 fichas, 381 textos y 7.145 remisiones. Entre las mismas 6.358 citas de origen, los pendientes de documento o texto bajaron de 1.443 a 1.237. Los destinos indexados subieron de 4.175 a 4.366.

Los textos nuevos aportaron 787 citas, con 137 pendientes de documento o texto. El corpus completo cerró con 1.374 pendientes, 69 menos que la corrida de partida.
