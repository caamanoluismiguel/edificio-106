# Calor por salón (`calor/`)

`calor.py` calcula cuánto calor entra de afuera a cada salón y es la única vía para rehacer los datos de `calor/index.html`. Lee el clima de `datos/` con el ajuste a Albrook del visor y las entradas de `entradas.json`. Pide Python 3 y numpy.

```
python3 fuente/calor/calor.py               # compara con la página anterior y muestra el antes y el después
python3 fuente/calor/calor.py --escribir    # rehace los datos y los grupos en calor/index.html
python3 fuente/calor/calor.py --comprobar   # falla si la página tiene otros datos
python3 fuente/calor/pruebas.py             # casos con respuesta conocida
node fuente/calor/comprobar-aleros.mjs      # aleros contra modelo/cubiertas.glb (pide fuente/node_modules)
```

El texto y el código de la página sí se editan en `calor/index.html`. No se toca a mano el bloque `<script id="calor">`.

## Qué cambia frente a la página anterior

Antes había un solo alero, a 10,5 m, que tapaba sol directo solo en el vidrio. Con ese alero el programa reproduce lo publicado (`publicado-un-alero.json`) con 0,3 % de error medio y 1,4 % de máximo. Ahora usa los tres aleros del visor, a 3,74, 7,40 y 11,10 m sobre el suelo. Tapan sol directo y cielo, en el vidrio y en el muro. Las alturas de la página cuentan desde el piso de la planta baja, 0,65 m sobre el suelo.

## Límites

- Nada está medido en sitio. El vuelo de 1,65 m sale del modelo y las medidas de los salones, de un croquis en borrador.
- El borde de los aleros en el modelo queda a 3,73, 7,39 y 11,04 m: el de arriba, 6 cm por debajo de la cota que publica el visor.
- El reflejo de la cara de abajo del alero (30 %) es un supuesto nuevo.
- `entradas.json` dice la certeza y el rango de cada supuesto. Los rangos los elegimos nosotros. El del techo (0,4 a 3,5) es el que más mueve los grupos por m²: con un techo mejor aislado, la planta baja sube de grupo y el 3.er piso baja.
- No cuenta humedad, aire que entra, gente, luces ni equipos. No sirve para escoger aire acondicionado.
