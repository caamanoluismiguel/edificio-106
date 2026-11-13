#!/usr/bin/env python3
"""Escribe resumen.html (página de solo texto, sin JavaScript, para buscadores y lectores de IA)
a partir de llms.txt, que es la única fuente. Uso: python3 fuente/para-ia.py desde la raíz.
Solo entiende lo que usa llms.txt: # y ## títulos, > entrada, - listas, párrafos y [texto](enlace)."""
import html, re, pathlib

RAIZ = pathlib.Path(__file__).resolve().parent.parent
md = (RAIZ / "llms.txt").read_text(encoding="utf-8")

def enlinea(t):
    t = html.escape(t, quote=False)
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>', t)

cuerpo, lista, titulo, entrada = [], False, "", ""
for linea in md.splitlines():
    if not linea.startswith("- ") and lista:
        cuerpo.append("</ul>"); lista = False
    if linea.startswith("# "):
        titulo = linea[2:].strip(); cuerpo.append(f"<h1>{html.escape(titulo)}</h1>")
    elif linea.startswith("## "):
        cuerpo.append(f"<h2>{enlinea(linea[3:].strip())}</h2>")
    elif linea.startswith("> "):
        entrada = linea[2:].strip(); cuerpo.append(f'<p class="intro">{enlinea(entrada)}</p>')
    elif linea.startswith("- "):
        if not lista: cuerpo.append("<ul>"); lista = True
        cuerpo.append(f"<li>{enlinea(linea[2:].strip())}</li>")
    elif linea.strip():
        cuerpo.append(f"<p>{enlinea(linea.strip())}</p>")
if lista: cuerpo.append("</ul>")

desc = html.escape(entrada.split(". Sirve")[0] + ".", quote=True)
pagina = f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(titulo)} · resumen en texto</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="https://caamanoluismiguel.github.io/edificio-106/resumen.html">
<link rel="alternate" type="text/markdown" href="llms.txt">
<!-- Generado por fuente/para-ia.py desde llms.txt. No editar a mano. -->
<style>
:root {{ color-scheme: dark; --noche: #0a1216; --cal: #efe9de; --cal-2: #b6bdb9; --sol: #f4b545; --linea-2: rgba(239, 233, 222, 0.2); }}
body {{ margin: 0; background: var(--noche); color: var(--cal); font: 16px/1.55 "Atkinson Hyperlegible Next", "Atkinson Hyperlegible", system-ui, -apple-system, "Segoe UI", sans-serif; }}
main {{ max-width: 46rem; margin: 0 auto; padding: 16px 16px 48px; }}
h1 {{ font-size: 26px; line-height: 1.25; margin: 16px 0 12px; }}
h2 {{ font-size: 18px; margin: 32px 0 8px; padding-top: 12px; border-top: 1px solid var(--linea-2); }}
.intro {{ color: var(--cal); border: 1px solid var(--linea-2); border-radius: 12px; padding: 12px 14px; }}
p, li {{ color: var(--cal-2); }}
li {{ margin: 6px 0; }}
a {{ color: var(--sol); overflow-wrap: anywhere; }}
:focus-visible {{ outline: 2px solid var(--sol); outline-offset: 3px; border-radius: 8px; }}
</style>
</head>
<body>
<main>
{chr(10).join(cuerpo)}
</main>
</body>
</html>
"""
(RAIZ / "resumen.html").write_text(pagina, encoding="utf-8")
print("resumen.html escrito,", len(pagina), "bytes")
