# Stone: comparaciones de reglas con testigo automático

`umbrales.stone` transcribe en [Stone](https://stonelang.org) las cuatro
comparaciones de `formales/reglas.json`. Stone 0.2.0 es software libre con
licencia MIT y se instala con un binario precompilado por plataforma
(<https://github.com/remorses/stone-lang/releases>).

## Correrlo

```sh
stone --version                 # stone 0.2.0 o posterior
sh stone/verificar.sh           # o: stone check stone/umbrales.stone && stone test stone/umbrales.stone
```

`stone check` prueba cada propiedad sobre todos los valores del dominio. Si
los dos textos no coinciden, imprime un testigo (un valor donde difieren)
sin que haya que escribirlo a mano. El archivo acepta esos cuatro
hallazgos conocidos con `@expect("check-failed", razón)`: así `stone check`
termina con código 0. Los tests concretos fijan valores a ambos lados
de cada límite: `stone/mutaciones.sh` mueve la guía de 16 a 15 años y
`stone test` falla.

| id en `formales/reglas.json` | propiedad | testigo |
| --- | --- | --- |
| `retiro-invalidez` | `retiro_invalidez_coinciden` | `incapacidad = 66%` |
| `ayuda-escolar-iaf` | `ayuda_escolar_coinciden` | `edad = 17` |
| `asignacion-embarazo` | `embarazo_coinciden` | `meses = 7` |
| `pnc-invalidez-guia-en-revision` | `pnc_invalidez_coinciden` | `incapacidad = 66%` |

`stone test` corre además los cuatro casos concretos con nombre, como
documentación ejecutable de cada hallazgo.

`umbrales.stone` replica a mano las cuatro entradas de `reglas.json`: si cambia
una entrada del JSON, actualizá el modelo y los tests.
`stone/resultado.txt` guarda la salida de la corrida y `stone/mutaciones.sh`
comprueba que un umbral movido (por ejemplo, la guía de 16 a 15 años) hace
fallar el test. `stone/cobertura.md` dice qué problemas de los 20 confirmados (más 2 de `otras`)
cubre Stone y cuáles prueba Lean o la revisión documental.

## Qué agrega a `Reglas.lean`

Para los cuatro umbrales, Stone no agrega testigos: `Reglas.lean` tiene la
función `testigos`, que los calcula a partir de los valores de cada regla. Al
llamarla con `#eval` da 66, 17, 9 y 7, y 66 y 67. Stone llega a 66, 17, 7 y 66.
Lo que suma Stone es esto:

- **Unidades.** `Percent`, `Money` y fechas son tipos del lenguaje. Confundir
  un porcentaje con una cantidad de años no compila.
- **Comparaciones entre más de dos reglas, huecos y choques.** Un grupo de
  `rule` marca casos sin regla y solapamientos que ninguna regla resuelve;
  `beats` resuelve el solapamiento cuando una regla tiene prioridad. Esta
  carpeta todavía no modela un grupo así; el `prompt.md` pide usarlo cuando
  la auditoría encuentre reglas en conflicto.
- **Rastreo.** `stone run archivo.stone funcion --input caso.json --trace`
  muestra qué cita ganó y su texto, y `--at AAAA-MM-DD` aplica las versiones
  vigentes en una fecha.

## Dónde sigue mandando Lean

Lean verifica las propiedades generales del motor en su núcleo y prueba la
instantánea (2.520 cierres de citas) con `native_decide`, que confía en el
compilador de Lean. Stone confía en Z3, en su codificador SMT y en su
compilador Rust, modela listas de hasta 3 elementos y desenrolla la recursión
hasta 8 veces. Los dos son
complementarios: Lean prueba que la cita existe en su lugar; Stone prueba que
las reglas no se contradicen o dice con qué caso se contradicen (comparación
publicada en <https://stonelang.org/docs/stone-vs-lean>).

Como en el resto de la auditoría, una falla de `stone check` muestra una
contradicción del modelo con la propiedad. Antes de llamarla error de
redacción hay que leer el texto oficial de las dos fuentes.
