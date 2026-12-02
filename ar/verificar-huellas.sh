#!/bin/bash
# Comprueba que la AR muestra el mismo edificio que el sitio. Sale con 1 si algo no cuadra.
# 1. Cada GLB de ar/modelo/ es igual byte a byte a su fuente en modelo/ (pares en ar/HUELLAS.txt), y no hay copias sin par.
# 2. El USDZ de Quick Look se generó después del último cambio de esos GLB (si no, «USDZ atrasado»: hay que correr
#    node ar/generar-usdz.mjs). Que su caja y sus triángulos cuadren con los GLB lo prueba node ar/probar-usdz.mjs.
cd "$(dirname "$0")/.." || exit 2
md5de() { if command -v md5 >/dev/null; then md5 -q "$1"; else md5sum "$1" | cut -d' ' -f1; fi; }
mal=0; pares=" "
while read -r copia fuente; do
  [[ -z "$copia" || "$copia" == \#* ]] && continue
  pares+="$copia "
  for f in "$copia" "$fuente"; do [ -f "$f" ] || { echo "FALTA     $f"; mal=1; continue 2; }; done
  if [ "$(md5de "$copia")" = "$(md5de "$fuente")" ]; then echo "igual     $copia = $fuente"
  else echo "DISTINTO  $copia ≠ $fuente (la AR quedó atrás del sitio, o se tocó la copia)"; mal=1; fi
done < ar/HUELLAS.txt
for f in ar/modelo/*.glb; do [[ "$pares" == *" $f "* ]] || { echo "SIN PAR   $f (agrégalo a ar/HUELLAS.txt)"; mal=1; }; done

U=ar/quicklook/edificio-106.usdz
if ! git rev-parse --git-dir >/dev/null 2>&1; then echo "USDZ: sin historial de git, no se puede comprobar"
elif [ -n "$(git status --porcelain -- ar/modelo)" ] && [ -z "$(git status --porcelain -- "$U")" ]; then
  echo "USDZ ATRASADO: ar/modelo tiene cambios sin comitear y el USDZ no"; mal=1
else
  g=$(git log -1 --format=%H -- ar/modelo); u=$(git log -1 --format=%H -- "$U")
  if [ -z "$g" ] || [ -z "$u" ]; then echo "USDZ: el historial no alcanza (¿clon superficial?), no se puede comprobar"
  elif git merge-base --is-ancestor "$g" "$u"; then echo "igual     USDZ generado en ${u:0:7}, después del último cambio de ar/modelo (${g:0:7})"
  else echo "USDZ ATRASADO: ar/modelo cambió en ${g:0:7}, después del USDZ (${u:0:7})"; mal=1; fi
fi
[ $mal = 0 ] && echo "huellas: la AR muestra el mismo edificio que el sitio" || echo "huellas: HAY DIFERENCIAS, no seguir"
exit $mal
