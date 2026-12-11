# Dónde falla la letra previsional

**Auditoría piloto ampliada al 8 de diciembre de 2026.** El corpus tiene corte al 7 de diciembre. La [página explicativa](index.html) dice cuántos problemas se comprobaron, muestra cómo pueden afectar un trámite y enlaza los textos que permiten revisarlos.

Elegimos jubilación, pensiones, asignaciones familiares y seguro de desempleo. La ampliación incluye reglas de trabajo registrado vinculadas a esas prestaciones. El Sistema Integrado Previsional Argentino tenía 6.255.584 beneficiarios en septiembre de 2026, de los cuales 6.103.183 tenían beneficios no suspendidos. Para estimar cuántas personas reúne el supuesto de cada hallazgo harían falta datos de solicitudes y liquidaciones. [Boletín Estadístico de la Seguridad Social](https://www.argentina.gob.ar/trabajo/seguridadsocial/bess) · [Cuadro 2.1.1, celdas B30 y G30](https://www.argentina.gob.ar/sites/default/files/estadisticas_de_seguridad_social_pasivos_09-2026.xlsx).

## Hallazgos y cobertura

El [registro de hallazgos](hallazgos.json) es la fuente del recuento editorial. Cada caso comprobado tiene una situación concreta, la evidencia y una corrección de redacción o guía. Varias referencias que dependen del mismo error se cuentan una sola vez. El informe conserva también diferencias de texto cuyo efecto operativo requiere más evidencia y dudas descartadas en los dossiers.

El primer piloto tenía 183 fichas, 115 textos indexados y 1.240 citas. Había 473 citas a normas que faltaba incorporar. La [comparación de cobertura](formales/ampliada/cobertura.json) conserva el recuento inicial y muestra qué pasó con esas mismas citas. La [corrida ampliada en Lean](formales/ampliada/referencias-lean.csv) incluye las citas nuevas y el estado de cada destino.

La [etapa de cierre de citas](ampliacion/cierre-citas/README.md) cubre el sistema previsional. Su alcance tiene 2.547 citas y todas quedaron cerradas. Cada cita cerrada tiene la norma identificada, una versión oficial y el artículo o inciso verificado. Lean prueba 2.520 cierres con `formales/Cierre.lean`. Los otros 27 son cierres documentados. Cada corrida comprueba su evidencia oficial. La etapa también corrigió 210 citas de la partida que apuntaban a la norma equivocada. Estaban dentro de un texto transcripto de otra ley. Fuera del sistema previsional quedan 382 citas abiertas, cada una con su bloqueo documentado. Sus cadenas de citas no se siguen.

En el informe formal, una ficha es un registro oficial identificable. Cuando no se recuperó un texto, se conserva el registro y el diagnóstico. Una remisión a un artículo no indexado puede requerir otra edición de la norma, una revisión del texto original o una extracción de anexos. Verificá vigencia y transiciones antes de atribuirle a una remisión rota una consecuencia jurídica.

## Cómo se construyó

1. **Fijar las fuentes.** El piloto combina el índice oficial Infoleg, sus tablas de relaciones y textos oficiales puntuales. La expansión sigue las citas pendientes y prioriza documentos cercanos a los temas del piloto. Quedan registrados la versión, la URL y la huella SHA-256 de las respuestas utilizadas.
2. **Extraer las referencias.** Python identifica artículos y conserva sus etiquetas, listas y rangos breves. También reconoce referencias explícitas a decretos con número y año. Cada destino puede tener varios candidatos si la designación es ambigua.
3. **Probar en Lean.** El motor verifica que el fragmento aparezca en la posición de origen y que el diagnóstico encaje con el número de candidatos, la disponibilidad de texto y las marcas del destino. Las pruebas específicas consultan la misma instantánea.
4. **Corroborar y escribir.** La lectura jurídica contrasta cada caso con la disposición oficial, las modificaciones, las transiciones, los trámites y la evidencia de aplicación disponible. Las guías se contrastan por separado con sus fuentes, y los ejemplos ilustran consecuencias posibles.

El [proyecto 0746-D-2025](proyecto-0746-D-2025.md) tiene un ejemplo interactivo. Comprobamos que propone agregar como `f` un inciso cuando esa coordenada ya existe. La corrección puntual a `g` elimina esa colisión en el modelo.

## Reproducir y ampliar

Desde esta carpeta, con Python y Lean 4.8.0.

```bash
python3 -m pip install -r requirements.txt
bash formales/reproducir-ampliada.sh
python3 actualizar_informe.py
```

La corrida usa los corpus JSON incluidos. Para usar otro ejecutable de Lean, indicá su ruta con `LEAN_BIN`. Los módulos `Reglas.lean` y `Verificacion.lean` se pueden compilar por separado. El [contrato formal](formales/README.md) detalla qué comprueba cada uno.

Para sumar otro sector, creá un manifiesto con la estructura de [asignaciones familiares](sectores/asignaciones-familiares.json). Los archivos de una misma corrida comparten un corte. Cuando dos manifiestos cubren la misma norma, reutilizá la versión ya fijada con `--reuse`. El exportador detiene la unión si encuentra textos incompatibles para un mismo documento.

```bash
python3 auditar.py --manifest sectores/mi-sector.json --output mi-sector --reuse corpus.json
SALIDA_FORMAL=formales/mi-sector bash formales/reproducir-ampliada.sh --corpus mi-sector/corpus.json
```

Para repetir una descarga de fuente viva, usá `--refresh` y registrá el nuevo corte y las versiones. El [método de ampliación](ampliacion/README.md) indica cómo repetir una búsqueda por remisiones. El [registro de decretos](ampliacion/decretos/frontera.csv) documenta los homónimos pendientes y los candidatos de esa etapa.

## Sitio público

El sitio público está en https://auditoria-previsional.vercel.app.
`armar_sitio.py` copia `index.html` y cada archivo que enlaza a `../sites/auditoria-previsional`.
Esa carpeta es el repositorio público `alandaitch/auditoria-previsional`.
Vercel publica cada push a su rama `main`.

Para actualizar el sitio:

1. Corré `python3 actualizar_informe.py`.
2. Corré `python3 -I armar_sitio.py`.
3. Hacé commit y push en `../sites/auditoria-previsional`.

## Prompt para otro país

[`prompt.md`](prompt.md) tiene el pedido a Claude Code para repetir la auditoría con otras leyes.

## Dossiers

- [Acceso y PUAM](acceso.md) · [Pensiones e invalidez](sobrevivencia.md) · [Haber inicial y movilidad](movilidad.md).
- [Asignaciones familiares](asignaciones-familiares.md) · [Desempleo](desempleo.md).
- [Pensiones no contributivas y discapacidad](discapacidad.md).
- [Instantánea que lee Lean](formales/ampliada/instantanea.json) · [Motor en Lean](formales/Motor.lean) · [Extractor](auditar.py) · [Exportador](exportar_lean.py).
