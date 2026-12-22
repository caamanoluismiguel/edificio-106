# Prueba cruzada del ajuste de ERA5 al aeropuerto de Albrook

Hecha el 21 de diciembre de 2026 con el método que publica el visor (`fuente/ajuste_albrook.py`: 23 nudos, ERA5 y METAR desredondeados). Reemplaza como referencia al ensayo de octubre de 2026, que usaba 99 nudos. Las tablas completas están en [`albrook/resultado.txt`](albrook/resultado.txt).

## Pregunta

¿El ajuste acerca ERA5 a lo que midió Albrook en años que no se usaron para calibrarlo? ¿Lo hace mejor que una corrección simple?

## Respuesta

- **Contra la media por mes, sí.** En las pruebas A y B el método tiene menos MAE y RMSE, reparte mejor las temperaturas y cuenta mejor las horas de 30 °C.
- **Contra la media por mes y hora, depende de para qué se use.** El método reproduce mejor el reparto de temperaturas y el número de horas de 30 °C. La temperatura de una hora concreta la acierta peor: su RMSE es 0,08 °C mayor (0,06 a 0,09 en la prueba A) y pierde en los nueve años; en la B pierde en los ocho.
- **De junio a noviembre no mejora la hora concreta** ni siquiera frente a ERA5 sin ajustar: el RMSE queda igual o algo mayor. Lo que mejora en esos meses es el conteo de horas de calor.
- **En 2009–2016 la tabla publicada se queda corta:** cuenta un 10 % menos de horas de 30 °C que Albrook (5 a 16 %).

El ajuste sirve entonces para conteos y porcentajes de muchos años. La lectura de una hora suelta sigue siendo una estimación, con un error típico (RMSE) de 1 °C en el conjunto y de 1,4 a 1,6 °C entre las 13 y las 16 h.

## Datos y procedencia

- **Modelo:** ERA5 por la API de archivo de Open-Meteo, celda 9,000° N 79,500° O, 2001–2025, tal como está en `datos/clima_horario.bin.gz` (temperatura en pasos de 1/6 °C).
- **Medido:** partes METAR de rutina (minuto 00) del aeropuerto de Albrook (MPMG), a 4,1 km del edificio, del archivo del [Iowa Environmental Mesonet](https://mesonet.agron.iastate.edu/request/download.phtml?network=PA__ASOS) (IEM). La temperatura y el rocío vienen en grados enteros. Se excluyen 5 partes de 37 °C o más, como en el ajuste publicado.
- **Cobertura:** de 2017 a 2025 hay partes en el 64 a 98 % de las horas de cada año, y las noches (de 23 a 5 h) solo desde 2019, casi completas desde 2020. De 2009 a 2016, del 42 al 64 %, sin noches. De 2001 a 2008, del 4 al 28 %: esos años no se usan como prueba.
- **Redistribución:** los partes no se copian a este repositorio. El [aviso del IEM](https://mesonet.agron.iastate.edu/disclaimer.php) dice que sus materiales son de dominio público y de uso libre (leído el 21 de diciembre de 2026 en la [copia del 19 de diciembre](https://web.archive.org/web/20261219081906/https://mesonet.agron.iastate.edu/disclaimer.php), porque la página no respondía). No comprobamos las condiciones del emisor original en Panamá. `descargar.py` los baja de la fuente. El 21 de diciembre se bajaron de nuevo los 25 años y el resultado salió idéntico, con la misma huella SHA-256 (está en `resultado.txt`).

## Método

El script vuelve a calibrar con años completos fuera y mide en ellos. Antes comprueba que, calibrado con 2017–2025, da la misma tabla que `datos/ajuste_albrook.json`.

| Prueba | Se calibra con | Se mide en | ¿Fuera de muestra? |
|---|---|---|---|
| A | 2017–2025 menos un año, nueve veces | el año que quedó fuera | Sí. Prueba la receta |
| A2 | 2017–2025 menos tres años seguidos | esos tres años | Sí. Comprueba si pesan los años vecinos |
| B | 2017–2025 (la tabla publicada) | 2009–2016 | Sí. Prueba la tabla que usa el visor |
| B2 | 2009–2016 | 2017–2025, solo horas del día | Sí, al revés |
| C | 2017–2025 | 2017–2025 | **No.** Solo sirve para comparar |

Un matiz: los 23 nudos y el período 2017–2025 se eligieron en octubre después de mirar estos mismos datos. La calibración queda fuera de muestra, pero la elección del método no.

**Referencias:** ERA5 sin ajustar; la corrección media de cada mes (12 números); la corrección media de cada mes y hora (288 números); y la media y la dispersión de cada mes y hora (576 números). La tabla publicada tiene 23 pares de nudos en cada una de las 288 celdas.

**Medidas:** el sesgo, el MAE y el RMSE se calculan contra el parte en grados enteros. Las horas de 30 °C y los cuantiles, contra el parte desredondeado con el mismo ruido del ajuste publicado, porque un «30» del parte va de 29,5 a 30,5 °C. La «distancia entre cuantiles» es la diferencia media entre los percentiles 1 a 99 de la serie y los de Albrook, en cada año y hora del día.

**Intervalos:** del 95 %, con 10.000 remuestreos de años enteros. Son nueve años en A y ocho en B, así que pueden quedarse algo estrechos.

**Cómo leer la prueba A:** al dejar fuera cada año por turno, los errores de unos años se cancelan con los de otros, y el total de los nueve sale cerca de cero casi por construcción. Un sesgo de 0,00 o un error del total de 0 % no demuestran nada. Lo que informa es el error por año, el MAE, el RMSE, la distancia entre cuantiles y la prueba B.

## Resultados de temperatura

### Prueba A: un año fuera, 2017–2025 (68.085 horas)

| Serie | Sesgo, °C | MAE, °C | RMSE, °C | Horas ≥ 30 °C, error del total | Error por año, h | Distancia entre cuantiles, °C | ASHRAE 55, puntos de más |
|---|---|---|---|---|---|---|---|
| ERA5 sin ajustar | −0,34 (−0,40 a −0,28) | 0,88 (0,84 a 0,93) | 1,15 (1,10 a 1,21) | −64 (−71 a −58) % | 848 | 0,67 (0,62 a 0,72) | +20,3 (+18,5 a +21,9) |
| Media por mes | 0,00 (−0,07 a +0,07) | 0,83 (0,81 a 0,85) | 1,07 (1,04 a 1,09) | −46 (−51 a −40) % | 602 | 0,60 (0,56 a 0,64) | +15,0 (+13,2 a +16,6) |
| Media por mes y hora | 0,00 (−0,05 a +0,05) | 0,69 (0,68 a 0,70) | 0,94 (0,92 a 0,96) | −16 (−18 a −14) % | 208 | 0,37 (0,34 a 0,39) | +4,4 (+3,4 a +5,2) |
| Media y dispersión por mes y hora | +0,01 (−0,11 a +0,12) | 0,76 (0,74 a 0,78) | 1,02 (0,99 a 1,04) | −4 (−10 a +2) % | 115 | 0,20 (0,17 a 0,23) | +1,7 (0,0 a +3,4) |
| **Método publicado** | 0,00 (−0,10 a +0,09) | 0,75 (0,73 a 0,76) | 1,01 (0,99 a 1,03) | 0 (−5 a +4) % | 84 | 0,17 (0,14 a 0,20) | +0,2 (−1,3 a +1,6) |

### Prueba B: la tabla publicada en 2009–2016 (38.734 horas)

| Serie | Sesgo, °C | MAE, °C | RMSE, °C | Horas ≥ 30 °C, error del total | Error por año, h | Distancia entre cuantiles, °C | ASHRAE 55, puntos de más |
|---|---|---|---|---|---|---|---|
| ERA5 sin ajustar | −0,65 (−0,73 a −0,58) | 1,08 (1,03 a 1,13) | 1,38 (1,31 a 1,44) | −68 (−76 a −61) % | 890 | 0,90 (0,84 a 0,96) | +25,8 (+23,0 a +28,3) |
| Media por mes | −0,31 (−0,39 a −0,24) | 0,97 (0,92 a 1,02) | 1,24 (1,18 a 1,30) | −50 (−57 a −43) % | 649 | 0,74 (0,68 a 0,79) | +19,6 (+17,4 a +21,7) |
| Media por mes y hora | −0,17 (−0,24 a −0,12) | 0,81 (0,76 a 0,85) | 1,09 (1,02 a 1,15) | −24 (−28 a −20) % | 306 | 0,47 (0,42 a 0,52) | +8,4 (+7,0 a +9,9) |
| Media y dispersión por mes y hora | −0,17 (−0,31 a −0,04) | 0,86 (0,82 a 0,91) | 1,16 (1,10 a 1,22) | −14 (−21 a −8) % | 181 | 0,34 (0,27 a 0,41) | +5,8 (+3,8 a +7,7) |
| **Método publicado** | −0,17 (−0,29 a −0,05) | 0,85 (0,80 a 0,90) | 1,16 (1,08 a 1,22) | −10 (−16 a −5) % | 143 | 0,30 (0,23 a 0,37) | +4,2 (+2,5 a +6,0) |

«ASHRAE 55, puntos de más» es el porcentaje de horas de clase dentro de la banda del 80 % con aire quieto, menos el que da la temperatura de Albrook.

### ¿Se gana su complejidad?

- **Media por mes:** queda superada. El RMSE del método es 0,05 °C menor en A (0,03 a 0,08) y 0,09 °C menor en B (0,04 a 0,13). La media por mes pierde casi la mitad de las horas de 30 °C.
- **Media por mes y hora:** gana en la hora concreta y pierde en el reparto. Deja la serie con menos variación que Albrook, por eso le falta un 16 % de las horas de 30 °C en A y un 24 % en B. El método cuenta mejor en los 9 años de A y en los 8 de B.
- **Media y dispersión por mes y hora:** es casi tan buena como el método. El RMSE no se distingue; la distancia entre cuantiles del método es menor en todos los años, pero por 0,03 a 0,04 °C. Casi toda la mejora viene de corregir la dispersión; los 23 nudos agregan poco.
- **La excepción es B2.** Calibrada con 2009–2016 y medida en 2017–2025, la media por mes y hora acierta el total de horas de 30 °C (0 %) y el método cuenta un 12 % de más. Nuestra lectura es que ahí se compensan dos errores: la media por mes y hora resta variación y los años viejos piden una corrección mayor.

Con tres años fuera (A2) el RMSE del método sube de 1,01 a 1,04 °C y las conclusiones son las mismas. Dentro de muestra (C) es 0,99 °C: el sobreajuste es pequeño.

### Horas de 30 °C o más, año por año (prueba A, solo horas con parte)

| Año | Antes | Media por mes y hora | Método | Albrook | Error del método |
|---|---|---|---|---|---|
| 2017 | 408 | 1.006 | 1.233 | 1.203 | +2 % |
| 2018 | 283 | 941 | 1.067 | 1.196 | −11 % |
| 2019 | 478 | 1.167 | 1.406 | 1.403 | 0 % |
| 2020 | 502 | 1.116 | 1.306 | 1.324 | −1 % |
| 2021 | 285 | 937 | 1.082 | 1.179 | −8 % |
| 2022 | 190 | 824 | 856 | 983 | −13 % |
| 2023 | 738 | 1.494 | 1.874 | 1.772 | +6 % |
| 2024 | 813 | 1.388 | 1.713 | 1.556 | +10 % |
| 2025 | 559 | 1.137 | 1.363 | 1.270 | +7 % |

### Por mes (prueba A)

En las dos tablas que siguen, «sesgo después» y el conteo «después» son totales de los nueve años y salen cerca de lo medido casi por construcción. Mira sobre todo el MAE, el RMSE y el ancho de los intervalos.

| Mes | Sesgo antes | Sesgo después | MAE antes | MAE después | RMSE antes | RMSE después | ≥ 30 °C al año: antes / después / Albrook |
|---|---|---|---|---|---|---|---|
| enero | −0,41 | +0,01 (−0,14 a +0,16) | 0,83 | 0,59 (0,56 a 0,61) | 1,07 | 0,78 (0,73 a 0,83) | 45 / 148 / 148 |
| febrero | −0,81 | −0,01 (−0,20 a +0,16) | 1,02 | 0,59 (0,55 a 0,63) | 1,33 | 0,79 (0,72 a 0,86) | 54 / 168 / 170 |
| marzo | −0,92 | +0,01 (−0,19 a +0,22) | 1,14 | 0,70 (0,64 a 0,76) | 1,48 | 0,94 (0,85 a 1,02) | 84 / 204 / 206 |
| abril | −0,66 | −0,01 (−0,14 a +0,11) | 1,03 | 0,75 (0,70 a 0,80) | 1,35 | 1,07 (0,99 a 1,16) | 87 / 172 / 171 |
| mayo | −0,39 | 0,00 (−0,14 a +0,18) | 0,88 | 0,80 (0,76 a 0,85) | 1,14 | 1,09 (1,04 a 1,15) | 48 / 112 / 111 |
| junio | −0,18 | −0,01 (−0,33 a +0,23) | 0,83 | 0,85 (0,78 a 0,95) | 1,06 | 1,11 (1,02 a 1,23) | 22 / 70 / 69 |
| julio | −0,12 | 0,00 (−0,12 a +0,14) | 0,81 | 0,81 (0,80 a 0,83) | 1,07 | 1,10 (1,07 a 1,13) | 38 / 91 / 90 |
| agosto | −0,10 | 0,00 (−0,17 a +0,18) | 0,83 | 0,83 (0,79 a 0,86) | 1,08 | 1,11 (1,05 a 1,16) | 25 / 81 / 80 |
| septiembre | −0,13 | 0,00 (−0,15 a +0,15) | 0,85 | 0,84 (0,82 a 0,86) | 1,08 | 1,11 (1,08 a 1,14) | 16 / 64 / 63 |
| octubre | −0,17 | +0,01 (−0,14 a +0,18) | 0,82 | 0,81 (0,78 a 0,83) | 1,05 | 1,07 (1,03 a 1,09) | 7 / 49 / 48 |
| noviembre | −0,04 | −0,01 (−0,18 a +0,17) | 0,73 | 0,74 (0,72 a 0,76) | 0,95 | 1,00 (0,98 a 1,02) | 10 / 43 / 43 |
| diciembre | −0,18 | +0,01 (−0,12 a +0,15) | 0,82 | 0,68 (0,64 a 0,72) | 1,06 | 0,92 (0,88 a 0,97) | 37 / 120 / 121 |

### Por hora del día (prueba A, hora de Panamá)

| Hora | Sesgo antes | Sesgo después | MAE antes | MAE después | RMSE antes | RMSE después | ≥ 30 °C al año: antes / después / Albrook |
|---|---|---|---|---|---|---|---|
| 0:00 | +0,10 | +0,01 (−0,11 a +0,12) | 0,54 | 0,59 (0,55 a 0,64) | 0,68 | 0,75 (0,70 a 0,81) | 0 / 0 / 0 |
| 1:00 | +0,05 | 0,00 (−0,14 a +0,12) | 0,54 | 0,60 (0,55 a 0,64) | 0,68 | 0,77 (0,71 a 0,83) | 0 / 0 / 0 |
| 2:00 | +0,08 | 0,00 (−0,09 a +0,10) | 0,55 | 0,60 (0,56 a 0,64) | 0,69 | 0,77 (0,72 a 0,80) | 0 / 0 / 0 |
| 3:00 | +0,10 | +0,01 (−0,13 a +0,14) | 0,55 | 0,62 (0,58 a 0,66) | 0,70 | 0,79 (0,74 a 0,84) | 0 / 0 / 0 |
| 4:00 | +0,10 | 0,00 (−0,14 a +0,14) | 0,55 | 0,62 (0,59 a 0,66) | 0,70 | 0,79 (0,75 a 0,85) | 0 / 0 / 0 |
| 5:00 | +0,28 | +0,01 (−0,12 a +0,16) | 0,56 | 0,57 (0,54 a 0,61) | 0,72 | 0,73 (0,70 a 0,77) | 0 / 0 / 0 |
| 6:00 | +0,33 | 0,00 (−0,08 a +0,10) | 0,57 | 0,56 (0,53 a 0,58) | 0,73 | 0,70 (0,68 a 0,73) | 0 / 0 / 0 |
| 7:00 | +0,30 | 0,00 (−0,09 a +0,10) | 0,57 | 0,57 (0,55 a 0,58) | 0,72 | 0,72 (0,70 a 0,74) | 0 / 0 / 0 |
| 8:00 | −0,30 | +0,01 (−0,07 a +0,10) | 0,57 | 0,57 (0,55 a 0,59) | 0,73 | 0,73 (0,71 a 0,75) | 0 / 0 / 0 |
| 9:00 | −0,64 | 0,00 (−0,09 a +0,09) | 0,84 | 0,66 (0,64 a 0,68) | 1,02 | 0,86 (0,84 a 0,88) | 0 / 14 / 12 |
| 10:00 | −0,83 | +0,01 (−0,10 a +0,13) | 1,05 | 0,75 (0,72 a 0,78) | 1,25 | 0,98 (0,95 a 1,01) | 7 / 88 / 87 |
| 11:00 | −1,10 | 0,00 (−0,10 a +0,12) | 1,35 | 0,84 (0,80 a 0,88) | 1,56 | 1,11 (1,08 a 1,14) | 29 / 171 / 170 |
| 12:00 | −0,99 | 0,00 (−0,09 a +0,10) | 1,34 | 0,91 (0,87 a 0,96) | 1,57 | 1,21 (1,17 a 1,25) | 89 / 208 / 207 |
| 13:00 | −0,96 | −0,01 (−0,11 a +0,09) | 1,44 | 1,07 (1,02 a 1,13) | 1,70 | 1,42 (1,35 a 1,51) | 109 / 210 / 210 |
| 14:00 | −0,84 | −0,01 (−0,15 a +0,11) | 1,52 | 1,20 (1,14 a 1,25) | 1,79 | 1,58 (1,50 a 1,65) | 98 / 190 / 191 |
| 15:00 | −0,74 | +0,01 (−0,14 a +0,16) | 1,46 | 1,19 (1,14 a 1,23) | 1,73 | 1,55 (1,50 a 1,59) | 74 / 162 / 161 |
| 16:00 | −0,56 | −0,01 (−0,18 a +0,16) | 1,31 | 1,09 (1,06 a 1,12) | 1,58 | 1,42 (1,38 a 1,46) | 52 / 139 / 139 |
| 17:00 | −0,79 | −0,01 (−0,13 a +0,11) | 1,22 | 0,89 (0,86 a 0,92) | 1,48 | 1,16 (1,11 a 1,20) | 13 / 101 / 102 |
| 18:00 | −0,51 | 0,00 (−0,11 a +0,11) | 0,91 | 0,74 (0,71 a 0,77) | 1,12 | 0,96 (0,92 a 1,00) | 2 / 37 / 38 |
| 19:00 | −0,14 | −0,02 (−0,13 a +0,08) | 0,64 | 0,64 (0,62 a 0,67) | 0,81 | 0,83 (0,80 a 0,86) | 0 / 4 / 4 |
| 20:00 | +0,02 | −0,01 (−0,12 a +0,08) | 0,57 | 0,60 (0,57 a 0,64) | 0,73 | 0,77 (0,73 a 0,82) | 0 / 0 / 1 |
| 21:00 | +0,03 | −0,01 (−0,10 a +0,07) | 0,55 | 0,57 (0,54 a 0,60) | 0,69 | 0,73 (0,70 a 0,77) | 0 / 0 / 0 |
| 22:00 | +0,01 | 0,00 (−0,08 a +0,08) | 0,53 | 0,56 (0,53 a 0,58) | 0,67 | 0,71 (0,68 a 0,74) | 0 / 0 / 0 |
| 23:00 | +0,08 | 0,00 (−0,13 a +0,12) | 0,53 | 0,57 (0,56 a 0,59) | 0,68 | 0,73 (0,72 a 0,75) | 0 / 0 / 0 |

De noche ERA5 ya estaba cerca de Albrook y el ajuste no reduce el error. La ganancia está de 9 a 18 h y sobre todo de diciembre a abril. El conteo de horas de 30 °C de cada mes suelto mejora en los doce meses: en julio, por ejemplo, el error medio por año baja de 53 a 12 horas. En enero y febrero la media por mes y hora cuenta algo mejor que el método (15 contra 20 horas de error en enero). Los intervalos de las columnas «antes» están en `resultado.txt`.

## Humedad

El método resta un número por mes. La referencia simple es una sola resta para todo el año.

| Prueba | Serie | Sesgo, g/kg | MAE, g/kg | RMSE, g/kg |
|---|---|---|---|---|
| A | ERA5 sin ajustar | +0,44 (+0,28 a +0,58) | 0,83 (0,77 a 0,89) | 1,05 (0,98 a 1,13) |
| A | Una resta para todo el año | 0,00 (−0,18 a +0,15) | 0,74 (0,68 a 0,82) | 0,97 (0,88 a 1,07) |
| A | Método publicado | −0,01 (−0,19 a +0,15) | 0,72 (0,67 a 0,78) | 0,93 (0,86 a 1,02) |
| B | ERA5 sin ajustar | +0,91 (+0,76 a +1,10) | 1,15 (1,05 a 1,29) | 1,47 (1,34 a 1,66) |
| B | Una resta para todo el año | +0,47 (+0,32 a +0,66) | 0,95 (0,88 a 1,05) | 1,25 (1,14 a 1,41) |
| B | Método publicado | +0,47 (+0,32 a +0,65) | 0,90 (0,83 a 1,01) | 1,19 (1,09 a 1,34) |

Separar por mes ayuda poco frente a una sola resta (0,04 g/kg menos de RMSE en A y 0,06 en B). En 2009–2016 la serie ajustada queda 0,47 g/kg más húmeda que Albrook.

## Confort fuera de muestra

- **ASHRAE 55, horas de clase, aire quieto.** En A, el método se aparta de Albrook 1,9 puntos por año en promedio, y ERA5 sin ajustar, 20,3. En B da 4,2 puntos de más (2,5 a 6,0): el porcentaje publicado puede ser alto para los primeros años de la serie.
- **UTCI de 38 °C o más al sol.** El método se aparta 1,5 puntos por año en A y 1,3 en B; ERA5 sin ajustar, 8,7 y 8,9. Esto solo prueba la temperatura y la humedad: el viento y la radiación son los de ERA5 en todas las series. En B los errores de temperatura (algo fresca) y de humedad (algo alta) van en sentidos opuestos.

## Las cifras que publica el visor

Rehechos desde los METAR, `datos/ajuste_albrook.json` y `datos/confort.json` salen **idénticos byte a byte**. El margen es el error estándar por jackknife de los nueve años de calibración: dice cuánto depende la cifra de los años elegidos. No incluye el error de ERA5, el de la estación ni la distancia al edificio.

| Cifra, 2001–2025 | Lo que dice el visor | Recalculado | Margen |
|---|---|---|---|
| Horas de 30 °C o más al año | unas 1.300 | 1.310 | 29 |
| Año con menos y año con más | de ~900 a ~1.950 | 896 y 1.952 | 33 y 23 |
| Las mismas horas sin ajustar | unas 440 | 442 | |
| Sol del lado de la SO en esas horas, % | 71 | 70,7 | 0,4 |
| Ídem, con 120 W/m² o más de directa, % | 69 | 69,2 | 0,4 |
| Máxima ajustada, °C | 35,6 | 35,6 | 0,3 |
| ASHRAE 55, aire quieto, % | hasta 63 | 63,4 | 0,4 |
| ASHRAE 55, 0,6 m/s, % | hasta 81 | 80,8 | 0,7 |
| Givoni, aire quieto, % | 3 | 3,1 | 0,3 |
| Givoni, con brisa, % | 44 | 43,8 | 3,0 |
| UTCI al sol, estrés muy fuerte, % | 28 | 28,1 | 0,6 |
| UTCI bajo el alero, estrés fuerte, % | 43 | 43,0 | 0,8 |

- Remuestreando los años de calibración, las horas de 30 °C van de 1.258 a 1.377 al año y ASHRAE 55, de 62,3 a 64,4 %.
- El período elegido pesa más que ese margen. Con 2009–2025 salen 1.379 horas, y por períodos (2009–2016 hasta 2016 y 2017–2025 después), 1.407. Givoni con brisa va de 43,8 a 49,1 y 52,5 %.

**1.386 contra 1.310.** El ensayo de octubre usaba 99 nudos sobre ERA5 redondeado a 1/6 °C, con muchos valores empatados, y daba 1.386 horas al año. Con ERA5 desredondeado salen 1.312 con 99 nudos y 1.310 con los 23 publicados: la diferencia viene del redondeo. Con 23 nudos y sin desredondear, el efecto de los empates era de 1.334 contra 1.316.

## Límites

- Albrook es un aeródromo a 4,1 km. Esta prueba dice cuánto se parece la serie a Albrook, no al edificio.
- Hay una sola estación de calibración y no se probó contra una tercera.
- La diferencia entre ERA5 y Albrook se fue achicando con los años y no se sabe por qué. Antes de 2009 los partes son pocos: donde los hay, la serie ajustada queda 0,6 °C más fresca de 12 a 17 h y 1,0 g/kg más húmeda.
- Las horas sin parte no se pueden comparar. Son sobre todo noches, que casi nunca llegan a 30 °C.
- En ASHRAE 55, para Albrook se usa la media de siete días de la serie ajustada, porque hasta 2018 faltan las noches. Donde se puede usar la del propio Albrook (19.957 horas), los dos dan 63,1 %.
- Givoni se recalculó, pero no se comparó con Albrook.

## Reproducir

Hacen falta Python con numpy (aquí, 2.4.3) y Node (aquí, 22). Desde la raíz del repositorio:

```
python3 docs/validacion/albrook/descargar.py <carpeta>       # 25 archivos, 12 MB, unos 2 minutos
python3 docs/validacion/albrook/cruzada.py <carpeta>         # menos de 1 minuto
```

`cruzada.py` escribe `resultado.txt` y `resultado.json` en [`albrook/`](albrook/) y no toca `datos/`: rehace los archivos publicados en una carpeta temporal. `visor.mjs` le da el sol y el UTCI con el código del propio visor.
