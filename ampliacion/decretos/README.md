# Ampliación de remisiones a decretos

La corrida parte de la instantánea combinada y relee los corpus de origen con el extractor de citas a decretos. Comprueba las huellas de esas fuentes y la del ZIP oficial de Infoleg. Incluye el corpus de seguridad laboral como fuente adicional.

En el catálogo, la sanción aporta el año de cada decreto. La fecha del Boletín Oficial determina si la publicación entra en el corte. Para dar de alta un candidato se exigen ambas fechas e identidad única. Las variantes con dos y cuatro dígitos se agrupan por identificador de Infoleg. El orden de descarga prioriza la presencia de citas en más sectores de partida, el número de remisiones temáticas y la cantidad de documentos citantes.

`fechas-sancion.csv` registra las fechas oficiales y el motivo de incorporación. Si la fecha verificada habilitaría un alias homónimo, el registro conserva la evidencia y la fecha queda fuera de la capa que alimenta Lean. Por ejemplo, `90/2023` corresponde a dos fichas diferentes en el catálogo. `frontera.csv` registra ambas identidades. El día de sanción y el tipo de decreto pueden aportar contexto para resolver estos casos cuando el texto de la cita los explicita.

`seleccion.csv` identifica los decretos elegidos y las variantes de la cita. `corpus.json` agrega las fichas nuevas y ofrece una capa de actualización para las fichas conocidas con sanción verificada. Las fichas nuevas se conservan con el resultado de la descarga incluso cuando no se pudo indexar el texto.

## Reproducción

Desde la carpeta de la auditoría, con el ZIP oficial en la caché de Infoleg o con su ruta en `--catalogo`.

```sh
SALIDA_FORMAL=ampliacion/decretos/base bash formales/verificar.sh \
  --corpus corpus.json --corpus asignaciones/corpus.json --corpus desempleo/corpus.json \
  --corpus ampliacion/corpus.json --corpus ampliacion/segunda-ronda/corpus.json \
  --corpus ampliacion/citas-nuevas/corpus.json --corpus ampliacion/recuperadas/corpus.json \
  --corpus ampliacion/tercera-etapa/corpus.json

python3 ampliacion/decretos/ampliar.py \
  --instantanea ampliacion/decretos/base/instantanea.json \
  --corpus ampliacion/seguridad-laboral/corpus.json \
  --reutilizar ampliacion/decretos/corpus.json --salida ampliacion/decretos/reproducida
```

`--solo-plan` guarda la selección sin descargar textos. Para integrar los resultados en una verificación formal, pasá `--corpus ampliacion/decretos/corpus.json` después de todos los corpus de origen.
