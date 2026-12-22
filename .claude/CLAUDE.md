# Edificio 106 · Isthmus: instrucciones del proyecto

Visor 3D de sol y clima del Edificio 106 de Isthmus (Ciudad del Saber, Panamá). En vivo en https://caamanoluismiguel.github.io/edificio-106/ (GitHub Pages desde `main`, raíz). Repo público. Dueño: LM (Luis Miguel Caamaño); habla español, con tuteo.

Lo usan docentes, estudiantes y pares académicos de arquitectura. **Lo que más importa es la credibilidad:** cada número y cada regla tienen que tener una fuente real y verificable.

## Mapa

- **Raíz = sitio publicado.** `index.html` y `js/app.js` son generados; `modelo/*.glb`, `datos/` (clima empaquetado), `texturas/`.
- **`fuente/`** tiene el código:
  - `cuerpo.html` es la página, con todo el texto y el CSS;
  - `src/` es la app: `main.js` (interfaz), `escena.js` (three.js con WebGPU y WebGL 2), `sol.js`, `clima.js`, `confort.js`, `luna.js`, `interiores.js`;
  - los scripts que tocan los GLB: `entrada.mjs`, `portico.mjs`, `barandas.mjs`, `arbustos.mjs`, `contexto.mjs`, `arboles.mjs`, `arboles-cds.mjs` (todos los árboles en `modelo/arboles.glb` y `arboles_movil.glb`, instancias de `molde-arbol.glb`; los 13 cercanos de `arboles_reales.json`, acomodados por `arboles-acomodar.mjs`; las copas de `arboles_cds.geojson`, que sale de `arboles-chm/`, menos `arboles_excluidos.json`), `arboles-reales.mjs` (quita el anillo de relleno de `vegetacion.glb`);
  - el clima: `descargar_era5.py` y `clima_bin.py`;
  - las pruebas: `verificar.mjs`, `guardia.mjs` y `verificar-geometria.mjs`.
- **`ar/`** es la realidad aumentada sobre la tarjeta impresa, autocontenida. No usa el build de `fuente/`: tiene import map y la carpeta `vendor/`.

## Armar

- `bash fuente/armar-raiz.sh`: compila con Vite, copia `js/app.js` y escribe `index.html` desde `cuerpo.html` con la huella `?v=`.
- **Nunca** editar `js/app.js` ni `index.html` a mano.
- **Nunca** fusionar `app.js` como texto en un rebase: se recompila.
- `fuente/node_modules` puede ser un enlace simbólico a otro worktree. No se comitea nunca: `git add` solo con rutas explícitas.

## Antes de publicar (sin excepciones)

1. `git fetch` y comprobar las dos direcciones contra `origin/main`. Codex y otras sesiones de Claude empujan a main en paralelo. Si main avanzó, rebase y recompilar.
2. Si se tocó un GLB: `cd fuente && node estado.mjs --comprobar` contra la foto de `fuente/estado/` (pieza por pieza); solo pueden aparecer las piezas que el cambio dice tocar. Al aprobarse, `node estado.mjs` rehace la foto. Checklist legible en `fuente/estado/ESTADO.md`.
3. `cd fuente && node guardia.mjs`: git (avance rápido, sin borrados), modelo (GLB byte a byte y nodo a nodo), 18 cuadros píxel a píxel contra main y la carga (`probar-carga.mjs`: el sitio como teléfono y como computador, todos los grupos deben llegar). «ALGO NO CARGA» bloquea siempre. Con un efecto nuevo, correrlo también con `--url=<param>=0`. Los cuadros y `verificar.mjs` son solo de computador: todo cambio en la carga de grupos, la calidad o `main.js` se prueba también como teléfono.
4. Si se tocó la escena: `cd fuente && node verificar.mjs` (7 comprobaciones, unos 6,5 min). Los controles que deben fallar: `--control-sesgo=0.35` (comprobación 2) y `--control-bias=-0.004` (comprobación 7).
   Si se tocó el sol, el corte del alero o las horas de sol de la ficha: `node fuente/probar-horas-sol.mjs` (sin navegador). El corte del alero (`CORTE`, `estadoCorte`) vive solo en `src/horas-sol.js`; `ar/sol.js` es copia de `src/sol.js`, así que lo nuevo no va en sol.js.
5. Si se tocó `ar/`: `node ar/probar.mjs --video=<cámara falsa>.y4m`, `node ar/probar-mesa.mjs`, `node ar/silueta.mjs`, `node ar/probar-usdz.mjs` y `bash ar/verificar-huellas.sh` (cada GLB de `ar/modelo/` igual a su fuente en `modelo/`, pares en `ar/HUELLAS.txt`, y el USDZ no atrasado).
6. Escanear secretos en lo que se va a comitear (`AIza`, `sk_`, `sbp_`, `whsec_`).
7. **Publicar solo cuando LM dice «publica» en ese turno.** El clasificador bloquea el push a main sin esa autorización.

Hay un hook `pre-push` en `.git/hooks`, compartido por todos los worktrees. Bloquea un push a main que no contenga el main remoto o que borre archivos. Para borrar a propósito: `PERMITIR_BORRADOS=1`.

Después del push, Pages tarda de 1 a 3 minutos. Comprobar que lo que está en vivo es igual a lo local (md5 de los archivos servidos).

## El modelo no se daña

- **Nunca reexportar grupos desde un `.blend`.** El sitio salió de `Isthmus_v016.blend` y después se corrigieron en los GLB el pórtico, la entrada, las barandas y los setos. Ningún `.blend` tiene esas correcciones: el modelo más nuevo son los `modelo/*.glb` de main.
- Una pieza se corrige con su script (`portico.mjs`, `entrada.mjs`…), partiendo del GLB de main. Después se prueba que no regresó nada: `--medir`, `verificacion/entrada/comparar.mjs` nodo a nodo y el guardia.
- El pórtico correcto: columnas en x 11,70 y 13,90 (2,20 m entre ejes), columna trasera en 11,46, capitel a 2,40 m, viga, zapatas y cinco cabios.

## Reglas de contenido (de LM)

- **Verificador siempre (`.claude/agents/verificador.md`).** Toda cifra, fuente, regla, recomendación o texto nuevo o cambiado pasa por el verificador antes de publicarse, también los informes del panel de expertos y los cálculos propios. Comprueba que cada número se recalcule, que cada fuente diga lo que se le atribuye, que las cifras cuadren en todo el visor y que nada sea subjetivo. Lo FALSO, INCOHERENTE o lo que presente un modelo como medición bloquea la publicación.
- **Panel de expertos antes de publicar información nueva** (cifras, recomendaciones, capas): expertos del tema con contexto de Panamá, uno de visualización o UX y un crítico que cruce los informes. Las fuentes se verifican contra el original (DOI, URL oficial, página) y los números clave se comprueban con los datos del visor. Se prefieren las fuentes panameñas: IMHPA, ETESA, la Guía de Construcción Sostenible de 2016, la UTP.
- **Clima de Panamá:**
  - estación seca de diciembre a marzo, con alisios del norte y el noroeste, que a veces se extiende hasta abril (decisión de LM, 6 de octubre de 2026; ERA5 da menos de 60 mm en abril en 8 de los 25 años de 2001 a 2025; los 60 mm son un criterio del proyecto, tomado de Köppen). ETESA (Cruz y Ramírez, 2012, Tocumen) pone diciembre, abril y mayo como transición; la página del IMHPA da la seca de diciembre a abril: nunca decir que el IMHPA respalda diciembre a marzo;
  - lluvias de mayo a noviembre;
  - abril es de transición: no entra en las comparaciones de seca contra lluvias (viento, «Ir a…»), solo en el año. Una sola definición: `fuente/src/temporadas.json`, que leen `clima.js` (`SECA`, `LLUVIAS`, `esSeca`, `esLluvias`, `SECA_TXT`), `consultas.py` y `reloj_lluvia.py`. El umbral de lluvia (1 mm hasta marzo, 1,5 mm desde abril) es otra cosa y no cambia. Excepción: en Confort (`conviene` en main.js) `seca` sigue de diciembre a abril, porque ahí es el sesgo de humedad de ERA5 contra Albrook (0,57 a 0,92 g/kg de diciembre a abril, 0,18 a 0,27 de mayo a noviembre, `ajuste_albrook.json`), no la temporada;
  - veranillo en julio;
  - humedad alta todo el año;
  - dos días sin sombra (abril y agosto).
- **Texto:**
  - tuteo, nunca voseo;
  - nada de guiones como separadores;
  - nada de ritmo de IA (tríadas, antítesis, frases eslogan);
  - lenguaje técnico: «incide», «se proyecta»;
  - números con coma decimal y punto de miles (`num()` en main.js; `toLocaleString('es-PA')` da formato de EE. UU.).
- **Interfaz:**
  - paneles planos y opacos en todos los tamaños (21 dic 2026): `--panel` (#131e23, botones y píldoras) y `--panel-2`/`--solido` (#0e171b, paneles), sin `backdrop-filter`, `filter: blur()`, brillos ni degradados. La separación la dan el borde y la sombra. Las únicas rampas son escalas de datos: la regla del día (luz del cielo) y las leyendas de las formas de ver. Texto con contraste de 4,5:1 o más;
  - lo que no llega por la red se dice: cada pedido va por `pedirJSON` o `binario` (datos.js, dos reintentos) y, si falla, por `traer`/`falta` (main.js), que lo muestran en `#falta` con «Reintentar». «Modelo cargado» solo si llegaron todas las partes;
  - solo se renombran los botones listados en el glosario de `edificio-106-UX-MANUAL.md` (fuera del repo, ver «Referencias fuera del repo»); «Confort» no cambia;
  - no sobrecargar;
  - poco esfuerzo y alto valor primero;
  - ámbar (`--sol`) solo para lo que es el sol (brújula, regla, lente Sol), la acción primaria (`.primario`, play), los enlaces y los eyebrows de los paneles; lo seleccionado o encendido va en crema (`--cal`) y los bordes de panel en `--linea-2`;
  - excepción estrecha: la pieza elegida en Diseño industrial va en tinta gruesa y `--teja` (solo en el dibujo; el conmutador y todo control elegido siguen en crema). Confort nunca convive con el dibujo: con `lectura=di` está cerrado y oculto;
  - escala de letra: 11 · 12 · 13 · 14 · 15 · 16 · 18 · 22 px (26, 30 y 46 para títulos y la hora); radios: 8 chips · 12 tarjetas · 18 paneles · 999 píldoras. Nada de medios píxeles;
  - las fuentes de Google se cargan en los pesos que el CSS pide (Plex Mono 400/500/600): un peso que no está cargado sale como negrita sintética.
- **Honestidad:** decir lo que no hace (interior, CFD, desagües). ERA5 es una celda de ~28 km: marca de 0,2 a 0,9 g/kg más de humedad que Albrook (2017–2025) y aplana la oscilación del día (4 a 6 °C; Albrook, 5 a 8). Albrook es un aeropuerto a 4,1 km: nunca decir «medido en Clayton» ni «llueve aquí» por un parte de Albrook. Tampoco «llovieron» ni «llueve» por un dato de ERA5: «ERA5 da». «Fuerte» es la clase de la OMM (10 mm/h o más, WMO-No. 8, 2023, vol. I, p. 484), la misma del parte. Lavers et al. (2022) usa lluvia diaria: no citarlo para la hora de la lluvia. No afirmar el año de construcción, el uso original ni el autor del 106: en una foto del libro de construcción del fuerte (CERL, fig. 3.46, p. 3-24), el «106» era un galpón de equipo de la artillería, y el informe no dice de qué material era.
- **Descartado por LM, no proponer de nuevo:** recorridos con sombra, lluvia de la ACP, consumo eléctrico, captación de agua, el catálogo retocado con IA, la reexportación desde Blender y la AO horneada (+842 KB, casi invisible).

## Datos

- **Serie:** ERA5 por la API de archivo de Open-Meteo, celda 9,000° N 79,500° O, 2001–2025, en hora de Panamá (UTC−5 todo el año).
- **Formato binario C107:**
  - lluvia en uint16 a 0,1 mm;
  - temperatura `/6+10`;
  - humedad en %;
  - directa y difusa ×4;
  - viento en km/h;
  - dirección ×2.
- `descargar_era5.py` reproduce el binario byte a byte.
- **Ajuste a Albrook (`fuente/ajuste_albrook.py` → `datos/ajuste_albrook.json`, aplicado al leer en `src/ajuste.js` y en `confort.mjs`):** temperatura por cuantiles por mes y hora, humedad menos el sesgo de cada mes; calibración 2017–2025; ERA5 y METAR desredondeados con ruido fijo (sin eso, los empates de los pasos de 1/6 °C mueven las horas de 30 °C un 1,4 % con los 23 nudos publicados y un 5 % con 99; prueba cruzada en `docs/validacion/albrook-cruzada.md`). Solo 2001–2025. El binario C107 no cambia. `resultado.hora_calor` es la hora más calurosa ajustada (27/03/2010 14:00, 35,6 °C): el chip de «25 años» la usa en lugar de la cruda de `clima_resumen.json` (32,8 °C, que queda como referencia). `?era5=crudo` lo apaga en la lectura por hora (la carta de 25 años va ajustada y muestra lo crudo como referencia). Los METAR (IEM) están fuera del repo, en `edificio-106-estaciones/metar/` (ver «Referencias fuera del repo»); al archivo le faltan las lluvias de 2011, 2015 y 2016, así que las cifras de lluvia contra Albrook usan 2017–2025.
- **«Ahora» con Albrook (`cargarVivo` en clima.js):** último parte de MPMG en `mesonet.agron.iastate.edu/api/1/currents.json` (deja leer desde el navegador), vigente 90 min (provisional: medir la latencia). Temperatura, humedad y viento del parte; lluvia solo si lo hizo un observador (de 23 a 5 h es AUTO). VC y TS solo no son lluvia (WMO-No. 306). Nubes, luz y los mm para la lluvia con viento, del modelo.
- **Umbral de lluvia (`umbralLluvia` en clima.js):** 1 mm en la hora de diciembre a marzo y 1,5 mm de abril a noviembre, el mismo en escena, textos y Confort. Por debajo, «lluvia débil en la celda». Mientras la escena dibuja lluvia (dato desde el umbral, parte de Albrook con observador o la capa «Aguacero»; `lluviaDibujada` en main.js) no dibuja sol directo (kSol = 0); la DNI del dato sigue en el dock y en la lente Sol. Solo moja la lluvia desde el umbral (`mojado` en clima.js). Con 90 % de nubes o más y 120 W/m² o más, los textos dicen «sol a ratos» (`solARatos`). La regla del día pinta llenas las barras desde el umbral y tenues las de 0,1 mm al umbral. Excepción aceptada por el verificador: la probabilidad típica (`probLluvia` de `clima_resumen.json`, que sale de `clima_bin.py` con las descargas crudas) cuenta 1 mm todo el año; el texto lo dice («1 mm o más») y en lo típico la escena no llueve.
- **Reloj de la lluvia (`fuente/reloj_lluvia.py` → `datos/reloj_lluvia.json`, en «25 años», `pintarReloj` en main.js):** mayo a noviembre de 2017–2025. ERA5: % de horas desde el umbral (1,5 mm), la hora que termina a las h. Albrook: % de partes de rutina del observador con RA (RA, SHRA, TSRA, con «-» o «+») en el tiempo presente; VC, TS solo, DZ y la lluvia reciente (RE) no cuentan; una hora se compara solo si al menos la mitad de sus partes los hizo un observador (quedan fuera de 23 a 5 h). **Miden cosas distintas: cada curva va a escala de su propio máximo (radio lineal desde el centro) y solo se compara la hora del máximo, nunca las alturas.** Cima de Albrook = horas a menos de 1 punto de su máximo (14 a 16 h); el desfase es «algo más de 1 h» (remuestreo del verificador: mediana 1,22 h, 95 % entre 0,43 y 1,93). Umbrales en décimas de mm enteras (en float, 1,0 mm sumado daba 0,9999…). El JSON trae también las tardes del hallazgo de la lluvia (ERA5 88 de cada 100, 2001–2025; Albrook 46 de cada 100 con el criterio del reloj, 2017–2025) y el 53,6 % (cantidad de ERA5 de 12 a 18 h, 2001–2025), que no va en el reloj. La frase del adelanto cita a Watters et al. (2021), resumen, p. 5063: media global sobre tierra de junio a agosto contra IMERG, no un dato de Panamá.
- **Sol:** NOAA/Meeus, verificado contra Michalsky y SPA. `Date.UTC` trunca los minutos fraccionarios: se suman aparte.

## Realidad aumentada (`ar/`)

- **Cómo funciona:** MindAR 1.2.5 (en `vendor/`, sin modificar) se usa solo como `Controller`, porque su envoltorio de three importa `sRGBEncoding` y no carga con three 0.186. La escena va en metros y la cámara se mueve con la inversa de la pose.
- **Gotcha de MindAR:** el video necesita los atributos `width` y `height`. Sin ellos, MindAR dibuja 0 × 0 y no encuentra nada, sin dar ningún error.
- **La tarjeta:** carta apaisada que también cabe en A4, plano a 1:320 (83,1 × 48 m del sitio).
  - Se regenera con `node ar/generar-tarjeta.mjs`, que falla si el plano tiene menos de 1.000 puntos de rastreo.
  - El techo del plano usa las tejas livianas: con las completas, MindAR no lo reconoce.
  - Si cambia la imagen del plano, cambia `plano.mind` y las tarjetas impresas antes dejan de servir.
- **Filtro:** `filterMinCF` 0,0001 por defecto (lo eligió LM porque temblaba); `?suave=0` vuelve al anterior. La cámara falsa no reproduce el temblor real: el temblor se juzga en el celular.
- **Probado** por LM en Android con Chrome, vertical y girado, también apuntando a la pantalla del computador. **iPhone sin probar.**
- **Pendiente:** selector de fechas (solsticios y días sin sombra), mensajes de error y ayuda, `visibilitychange`.

## Interfaz (plan de 4 fases, publicado el 3 de octubre de 2026)

- **Tres diseños según la pantalla:**
  - hasta 760 px, una hoja inferior con alturas cerrada, media, completa y oculta (`ponerHoja`, `#hoja-asa`);
  - desde 900 px de ancho y 501 de alto, un panel lateral fijo a la izquierda (`html.panel-lateral`);
  - entre medias, y con el teléfono en horizontal, el diseño anterior (dock abajo, modos y vistas en el HUD).
- **Las piezas se mueven, no se copian.** `acomodarHoja()` en main.js lleva `.vistas`, `.lentes`, `#leyenda` y la lámina de Capas al `#dock` en la hoja y en el panel, y las devuelve en el diseño intermedio. Sus eventos siguen igual. Cualquier pieza nueva del dock necesita su área en las tres `grid-template-areas` (teléfono, panel e intermedio).
- **El narrador (`#rotulo`) es la primera fila del dock.** Plegado da una frase (`primeraFrase`, o la del dato de lluvia, del aguacero o del sol a ratos si la escena no dibuja una sombra exacta). `#ahora` va en su cabecera y dice «En vivo · Albrook HH:MM» o «pronóstico HH:MM».
- **Procedencia siempre a la vista:** el resumen `#lect-resumen` en la hoja, `#l-fuente` en el panel, y `#ley-sello` en la tarjeta compacta de la hoja cerrada. Al ocultar algo en una altura, comprobar que no quede una cifra sin su fuente.
- **El panel lateral corre la cámara** con `setViewOffset` (en `encuadreMovil`, en horizontal). `?panel=0` lo apaga. **La línea base del guardia ya incluye el panel.** Para probar que un cambio no toca la escena, correr también `node guardia.mjs --url=panel=0`.
- **Llegada (21 dic 2026):** la misma intro de 4,5 s para todos (`empezarIntro`); espera al modelo, se salta con «Saltar» y con movimiento reducido no hay armado. **Ninguna ventana se abre sola**: la guía (`guia()`, cuatro pasos que terminan en la oferta del recorrido), el recorrido, «Construir el 106» y «Para la clase» salen del menú «Edificio 106». `?guia` la abre al llegar. De noche en Panamá abre a las 9:00 del mismo día con el aviso `#aviso-hora` y «Ver ahora» (`horaDeApertura`); un enlace con `#…`, `?edificio=` o `?lectura=` manda sobre eso.
- **Dos lecturas del mismo rango (fase 3 de D.I.Visor, `src/lectura-di.js`):** el conmutador `#lecturas` «Arquitectura y clima | Diseño industrial» vive en la primera fila del `#hud` y `acomodarHoja()` lo lleva al panel lateral (área `lectura`). Cambiar de lectura no toca la cámara, la hora ni la forma de ver; en el teléfono `encuadreMovil` no deja que el edificio salte. Diseño industrial oculta todo lo de la luz y usa las mismas piezas (`.lentes`, `#leyenda`, `#recorrido`). Ya no hay entrada doble ni oferta automática de «Construir el 106»: las dos lecturas se explican en el primer paso de la guía y «Construir» es una de sus formas de ver. URL: `?lectura=di&pieza=…&corte=<eje>:<metros>&contexto=solido&etapa=N&meca=<clave>:<pos>&mopc=<id>.<valor>,…` (los metros y las posiciones con punto; `mopc` se lee del texto crudo porque un valor puede llevar coma codificada).
- **Fase 4a de D.I.Visor (solo en Diseño industrial):** el deslizador del corte vive en la caja «Corte» de `#ley-di` (`#di-corte-pos`, paso 0,1 m, rango de `dibujo.rangoCorte()`: la caja del alero al decímetro y en planta hasta la cumbrera de `familias.json`). Al arrastrar va por `dibujo.moverCorte()` (solo `plane.constant` y el marco trasladado) y la URL se escribe al soltar. La posición en palabras sale de `dibujo.posCorte()` (x positivo hacia la NE, z positivo hacia la SE). Los 17 mecanismos de `src/mecanismos/` abren de cerca desde la lente «Mecanismos», «Ver de cerca» de la ficha (`MECA_FAMILIA`) y de la etapa (`MECANISMOS_ETAPA`): escena propia de `dibujo.js` con cámara de 30° y OrbitControls (`verDetalle`/`verEdificio`), con el anfitrión `mecanismos/anfitrion.js` (materiales Node; three/webgpu no dibuja `LineLoop`). **El detalle nunca toca la cámara del 106:** main.js apaga sus controles y su teclado y al cerrar devuelve la pose guardada. El alero usa `perfil()` de `cartasolar.js` (la misma fórmula del corte del alero, que ya no tiene copia) y su deslizador mueve la hora como `#hora`.
- **Auditoría de que nada se pierde:** el inventario de 196 elementos contra `d81073d` (antes del plan) pasó en 390, 820 y 1440 px. Ante un cambio grande de interfaz, repetirla: LM exige que todo siga conectado y que no se pierda el objetivo pedagógico (recorrido del sol, sombras, incidencia de sol, lluvia y viento, y sus análisis, Confort incluido).

## Luz y sombra (fieles al dato, 3 de octubre de 2026)

- El sol del dato se compara con lo más despejado de ERA5 (`DESPEJADO_ERA5 = 0.8` de Meinel en sol.js, el p95 de 2001–2025), no con Meinel.
- El relleno de cielo se ata a la difusa del dato (`fRel` en escena.js, Hay-Davies): solo baja, sin lluvia ni de noche. `KAPPA` sale de una sola medición; si se toca la luz, hay que medir de nuevo la razón sol/sombra en escena (con la salida AgX invertida) contra (DNI·sen h + DHI)/(DHI·(1 − Ai)).
- La franja bajo el alero es `aoNode` (oclusión de cielo): nunca debe apagar el sol directo que entra bajo el alero.
- **Nunca un contraste fijo en «Cómo se ve»:** pintaría un día nublado como despejado. Los realces van en las lentes analíticas y rotulados.

## Gotchas

- **Entorno (`contexto.glb`):** se rehace con `node contexto.mjs` (ver README, «El entorno»). Una malla grande pierde precisión al cuantizar (17 cm en 6 km): lo cercano va en mallas propias. `dedup` funde materiales iguales aunque cambie el nombre. En WebGPU no cambiar `mesh.geometry` de algo ya dibujado. Los barcos son ilustrativos (1 cada 2 h por vía).
- Los `.bin.gz` se sirven como `application/gzip` sin `Content-Encoding`, y la app los abre con `DecompressionStream`. Las rutas son siempre relativas (`/edificio-106/`).
- **Navegación libre (`src/navegar.js`):** usa `datos/ciudad_mapa.json` (límite, suelo con los nudos de la rejilla de la escena y huellas con número, tipo y certeza). Se rehace con `cd fuente && node ciudad-mapa.mjs` cada vez que cambian `docs/ciudad/edificios.json`, el límite o el terreno. Decisiones en `edificio-106-ciudad-revision/navegacion/PANEL.md` (fuera del repo).
- `?prueba` expone `window.__e106` y `?rapido` acorta la intro. En las capturas, fijar el momento (`#m-…`) y esperar a que aparezca la fecha.
- La comprobación 5 («en reposo») toma el peor cuadro: no es fps. Nunca correr dos pruebas de rendimiento en paralelo.
- **`sw.js` (raíz, a mano, no lo genera el armado):** service worker que guarda los archivos con `?v=` y sirve la página primero desde la red. No se registra con `?prueba`, así que el guardia y las pruebas miden siempre desde la red. Si se cambia su lógica, cambiar también el nombre de `CACHE`.
- **Carga:** las letras de Google van como hoja `media="print"` que pasa a `all` al llegar (no bloquean la primera pintura) y `arrancar()` espera un cuadro y un `setTimeout`. El armado minifica de verdad (`minify: true` en `rollupOptions.output` de `vite.config.js`; el modo librería no quitaba espacios).
- El stash de git es compartido entre worktrees. Nada de `git stash` a secas: se usa un commit temporal.

## Evaluaciones de Codex para continuar el trabajo

- **Criterio de LM, 8 oct 2026:** al informar a Claude sobre este GLB, dejar explícito si vale la pena usarlo y por qué. **Dictamen actual: NO vale la pena integrarlo en Edificio 106.** Repite datos existentes, requiere reconstruir vías y revisar alturas, no aporta parques y no se demostró beneficio del contexto exterior. Conservar como referencia; la muestra analizada no es una integración recomendada. Decisión y evidencia en `docs/ciudad/comparacion-glb/PROCEDENCIA-Y-PILOTO.md`.
- `docs/ciudad/GLB-DESCARGAS-USOS.md`: inspección del GLB de Descargas, huella SHA-256, usos posibles, límites y prueba de alineación propuesta (7 oct 2026). No está integrado ni acreditado como levantamiento.
- `docs/ciudad/comparacion-glb/README.md`: comparación realizada por Codex, con script reproducible, pares por OSM ID, transformación y plano. Coinciden las 322 huellas del inventario; las 325 piezas sin correspondencia tienen centro fuera de la consulta OSM. No usar la escala horizontal como escala vertical ni interpretar los residuos como exactitud en sitio.
- `docs/ciudad/comparacion-glb/CALLES-Y-PARQUES.md`: 811 polilíneas recuperadas, 660 pares OSM, 151 líneas exteriores y ausencia de parques identificables en el GLB. Incluye prueba de GLTFLoader, fuentes de calles y copas existentes, y referencia oficial de espacios verdes (8 oct 2026).
- `docs/ciudad/comparacion-glb/PROCEDENCIA-Y-PILOTO.md`: LM confirmó que generó el GLB con map3d. Sus reglas reproducen las alturas de los 666 pares OSM y explican la escala horizontal. Seis nodos exteriores seleccionados y cribado nominal de encuadres; no es prueba de visibilidad renderizada ni validación de alturas reales (8 oct 2026).
- `docs/analisis/CBE-CLIMA.md`: CBE SÍ sirve como herramienta externa. Codex verificó localmente la carga original de los EPW 2024/2025 (8.760 filas, cero diferencias en 14 campos); recuperó el cierre ERA5 2025, exclusivo del EPW, sin cambiar C107. Ajuste mensual prolongado una hora y declarado. CBE usa calendario 2019 y etiqueta 2020–2030: conservar año real. Evidencia reproducible en `docs/analisis/epw/`; navegador público de CBE no probado (8 oct 2026).
- Estas notas documentan opciones; no autorizan por sí mismas integrarlas o publicarlas.

## Referencias fuera del repo (en la máquina de LM)

Están en la carpeta de proyectos de LM, la misma donde van los worktrees, salvo la que dice otra cosa. El repo se publica entero (también esta carpeta): en ningún archivo versionado van rutas absolutas de la máquina, nombres de usuario, carpetas temporales ni el nombre de la carpeta privada de la ciudad. Se escribe el nombre de la carpeta y «fuera del repo»; en los scripts, una variable o un argumento.

- `edificio-106-AR-PLAN.md`: plan y lecciones de la AR.
- `edificio-106-auditoria-2026-09-30.md`: auditoría de expertos de lo publicado.
- `edificio-106-UX-PLAN.md`: plan de interfaz en 4 fases, glosario aprobado y pendientes en espera.
- `edificio-106-UX-MANUAL.md`: manual de interfaz con la investigación y las fuentes.
- `edificio-106-UX-prototipo.html`: prototipo de comportamiento (no es código para copiar).
- `edificio-106-ux-capturas-2026-10-03/`: capturas de cada fase y el informe de la prueba con estudiantes SIMULADA (no real).
- `libros-climatizacion/` (en la carpeta Web de LM, junto al clon del repo, no en la de proyectos): las fuentes en PDF y `REGLAS_EXTRAIDAS.md`, las reglas con su página.
- La carpeta privada de la ciudad (su nombre y ubicación están en la memoria del proyecto, no en el repo): la investigación de la ciudad con Street View (inventario con panorámicas, informes de cada paso, ruta de verificación). No va al repo (LM, 5 oct 2026): `generar-observado.mjs` rehace desde ahí `fuente/ciudad-observado.json`, sin ids, posiciones ni método de captura. El resumen público es `docs/ciudad/CIUDAD.md`.
- `edificio-106-ciudad-revision/`: paneles de decisión de la ciudad (`navegacion/PANEL.md`, `encuadres/PANEL.md`).
- `edificio-106-estaciones/`: los METAR de Albrook (`metar/`, por defecto de `ajuste_albrook.py` y `reloj_lluvia.py`) y los informes del ajuste.
- `edificio-106-arboles/`: el CHM (`chm_cds.tif`, por defecto de `fuente/copa.py`), su `.venv`, `copas.py`, `recortar.py` y `arboles_cds.geojson`.
- `edificio-106-radiance/inst/radiance`: la instalación de Radiance que usa `docs/validacion/luz/medir.sh` por defecto (otra con `RADIANCE=<carpeta>`).
- `divisor/`: el clon de D.I.Visor que `fuente/familias.mjs` lee por defecto.
