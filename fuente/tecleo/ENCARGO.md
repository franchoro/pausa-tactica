# Encargo: textos de práctica para las lecciones de tecleo de Pausa Táctica

Pausa Táctica es una ventana que Francisco usa mientras espera a Claude. Se le agrega un curso de
mecanografía al tacto con el mismo orden que el curso de TypingClub/EdClub (fila guía, fila superior,
fila inferior, mayúsculas, números, símbolos y niveles de velocidad). **Los textos tienen que ser
originales**: no se copia ni se parafrasea ningún texto de EdClub, TypingClub ni de ninguna otra
fuente, y no van citas célebres, letras de canciones ni fragmentos de libros.

Cada lección de velocidad es un **pasaje**: un párrafo corto que se escribe de una vez, con título.

## Temas

Variados y cotidianos: rutinas, cocina, deportes, viajes, oficios, animales, plantas, el clima, la
ciudad, el campo, el mar, la montaña, la tecnología de todos los días, el estudio, la música, el
cine, consejos para escribir mejor en el teclado, pequeñas escenas o historias con personajes
inventados. **Nada de cifras, fechas ni datos precisos que puedan estar equivocados**; si hay un dato,
que sea de cultura general sin duda posible. Nada de personas reales vivas, política ni marcas.
Que cada pasaje sea distinto de los demás (no repetir la misma idea con otras palabras).

## Juegos de caracteres por nivel (obligatorios)

Las lecciones se ordenan según lo que el alumno ya aprendió a teclear. Un pasaje **solo puede usar
los caracteres de su nivel**. Siempre ASCII para la puntuación: comillas `"` y `'` rectas, guion `-`
simple. **Prohibido**: comillas tipográficas (“ ” ‘ ’), raya o guion largo, puntos suspensivos como
un solo carácter (…), tabuladores, saltos de línea, dos espacios seguidos y espacio al principio o al
final.

| Nivel | Inglés (`en`) | Español (`es`) |
|---|---|---|
| **A** | `a-z`, espacio, `,` `.` | igual: `a-z`, espacio, `,` `.` (sin tildes, sin ñ, sin mayúsculas) |
| **B** | A + `A-Z` + `?` `:` `;` | A + `A-Z` + `á é í ó ú ü ñ Á É Í Ó Ú Ñ` + `¿` `?` `:` `;` |
| **C** | B + dígitos `0-9` | B + dígitos `0-9` |
| **D** | C + `$ & # * @ ( ) ! %` | C + `$ & # * @ ( ) ! %` + `¡` |
| **E** | D + `' " - / = + _ [ ] < >` | D + `' " - / = + _ [ ] < >` |

- En **A** todo va en minúscula, también el comienzo de las oraciones (el alumno aún no aprende
  Shift). Cada pasaje termina en punto. En español, A obliga a elegir palabras sin tilde ni ñ: es
  difícil pero posible ("la tarde era fresca y el perro dormia" no vale por la tilde de dormía:
  busca otra forma, "el perro estaba quieto").
- Desde **B**, mayúsculas normales al comienzo de cada oración y en nombres propios inventados. En
  español, ortografía completa con tildes, y las preguntas con `¿...?`.
- En **C** que la mayoría de los pasajes tenga algún número escrito con dígitos (horas, cantidades,
  pisos, kilómetros: datos inventados o cotidianos, no estadísticas).
- En **D** que la mayoría use al menos uno de `$ & # * @ ( ) ! %` de forma natural (un precio, un
  correo inventado, un paréntesis, una exclamación, un porcentaje cotidiano).
- En **E** prosa natural; el guion, las comillas y el apóstrofo (en inglés) aparecen cuando
  corresponde. Los otros símbolos de E solo de vez en cuando.
- Los **títulos** tienen hasta 28 caracteres y pueden usar cualquier letra del idioma (también
  tildes en el nivel A), sin comillas.

## Largo de cada pasaje (en caracteres, contando espacios)

| Nivel | Largo |
|---|---|
| A | 100 a 180 |
| B | 150 a 250 |
| C | 180 a 280 |
| D | 220 a 320 |
| E, primeros 80 | 250 a 350 |
| E, siguientes 90 | 300 a 450 |
| E, últimos 62 | 400 a 550 |

## Formato de salida

Un JSON en UTF-8 (sin BOM; escríbelo con la herramienta Write o con Python, nunca con
`Set-Content` de PowerShell). Para no escribir un archivo gigante de una vez, ve guardando partes de
hasta 40 pasajes en `fuente/tecleo/partes/<tu-prefijo>_NN.json` y al final únelas con un script de
Python en el archivo final que te toca. Cada pasaje es `{"titulo": "...", "texto": "..."}`.

## Validación antes de terminar

Escribe y corre un script de Python que revise el archivo final: que sea JSON válido, las cantidades
exactas, los caracteres permitidos de cada nivel, los largos, que no haya dos espacios, espacios en
los bordes ni pasajes o títulos repetidos. Corrige lo que falle hasta que pase limpio. En esta
máquina el comando es `python`. Responde con un resumen corto: cuántos de cada cosa y que la
validación pasó (o qué no se pudo).
