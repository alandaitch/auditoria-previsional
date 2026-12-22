# Qué cubre Stone en esta auditoría

Las 4 entradas de `formales/reglas.json` comparan una norma con una guía que fijan el mismo objeto. Las 4 están en `stone/umbrales.stone`.

| Hallazgo | id (`hallazgos.json` o `reglas.json`) | Prueba |
| --- | --- | --- |
| Para evaluar la PUAM, una norma sigue apuntando a un monto que desapareció | `puam` | Lean, instantánea de citas |
| Con 66% de incapacidad pasás el umbral legal. Una ficha pública exige más | `invalidez` | Stone (`stone/umbrales.stone`) |
| Tres artículos de pensiones mandan a párrafos vetados | `pension` | Lean, instantánea de citas |
| Podés tener derecho a pensión aunque tu familiar ya hubiera dejado de trabajar | `cese-laboral-pension` | Revisión documental (texto de la guía contra la norma) |
| Una guía habla de seis meses de asignación por embarazo. La ley prevé hasta nueve | `asignacion-embarazo` | Stone (`stone/umbrales.stone`) |
| Una guía manda a ANSES a personas notificadas para ir a otra oficina | `rehabilitacion-pnc` | Revisión documental (texto de la guía contra la norma) |
| Los meses con seguro de desempleo cuentan para ciertos trámites. Una cita clave quedó derogada | `meses-desempleo` | Lean, instantánea de citas |
| Si naciste en Argentina, la PUAM no te exige diez años de residencia previa | `residencia-puam` | Revisión documental (texto de la guía contra la norma) |
| Las trabajadoras de casas particulares siguen en una lista de excluidos que quedó vieja | `desempleo-casas-particulares` | Revisión documental (texto de la guía contra la norma) |
| Dos páginas de ARCA dan plazos distintos para el mismo certificado | `certificado-art-80` | Revisión documental (texto de la guía contra la norma) |
| La protección del trabajo adolescente cita tres artículos derogados | `trabajo-adolescente` | Lean, instantánea de citas |
| Un incentivo para contratar cita una exención derogada en 1998 | `incentivos-empleo-1998` | Lean, instantánea de citas |
| Para saber qué parte de dos sueldos cuenta, la ley manda al párrafo de otro límite | `tope-dos-sueldos` | Lean, instantánea de citas |
| Una regla sobre deuda de autónomos cita un inciso que no existe | `fonavi` | Lean, instantánea de citas |
| Dos decretos sobre asignaciones rurales todavía usan una categoría derogada | `asignaciones-trabajo-rural` | Lean, instantánea de citas |
| La regla sobre asignaciones entre trabajos eventuales cita un decreto derogado | `asignaciones-servicios-eventuales` | Lean, instantánea de citas |
| El instructivo de construcción conserva un papel que el banco ya reemplazó | `fondo-cese-construccion` | Revisión documental (texto de la guía contra la norma) |
| Una guía de alta laboral todavía exige un libro que la reforma dejó de pedir | `registracion-trabajo-adolescente` | Revisión documental (texto de la guía contra la norma) |
| La ley de concursos sigue listando indemnizaciones laborales derogadas | `pronto-pago-laboral` | Lean, instantánea de citas |
| El crédito fiscal para capacitación cuenta párrafos como si un veto de 1998 no existiera | `credito-fiscal-capacitacion` | Lean, instantánea de citas |
| Una guía en revisión pide 76% para una pensión cuyo umbral es 66% | `pnc-invalidez-guia-en-revision` (en `otras`) | Stone (`stone/umbrales.stone`) |
| A los 17 años, una guía del IAF y la regla general dan edades distintas | `ayuda-escolar-iaf` (en `otras`) | Stone (`stone/umbrales.stone`) |

Los otros 4 casos de `otras` quedan fuera de `reglas.json` y de esta carpeta.

Esta carpeta no modela las fechas de vigencia ni el campo `grupo` de `reglas.json`. Stone 0.2.0 tiene `@in_force(since=, until=)` y `--at AAAA-MM-DD` para las versiones en vigor, y `@amends` para enmiendas; se pueden sumar cuando una comparación dependa de la fecha.

Ver `stone/resultado.txt` para la salida de la corrida y `stone/mutaciones.sh` para la prueba de que un umbral movido hace fallar el test.
