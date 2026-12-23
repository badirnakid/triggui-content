#!/usr/bin/env python3
"""Que el inglés no traiga español, ni el español inglés, en lo que la gente lee de cada libro.

El 22 de diciembre de 2026, al tomar las capturas de la app en inglés, salieron 74 líneas que empezaban en inglés y
terminaban en español. Este guion compara cada palabra con la frecuencia que tiene en los dos idiomas: una palabra rara
en el idioma de la línea y común en el otro es una fuga. No corrige nada: dice dónde está.

Uso:  pip install wordfreq  ·  python3 -I auditoria-editorial/idiomas.py [carpeta del catálogo]
Sale con 1 si encuentra algo.
"""
import json, os, re, sys
from wordfreq import zipf_frequency as z

CARPETA = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CATALOGOS = ("contenido", "contenido_manual", "contenido_publico", "contenido_kids", "contenido_kids_manual", "contenido_kids_publico")
EN = re.compile(r"^(tarjeta(_base|_presentacion)?_en|frases(_og)?_en|palabras_en|edition_blocks_en|og_phrases_en|emotional_words_en)$")
ES = re.compile(r"^(tarjeta(_base|_presentacion)?|frases(_og)?|palabras|edition_blocks_es|og_phrases_es|emotional_words_es)$")
# Del núcleo solo se lee lo que la app, Tu Espiral y el correo enseñan.
NUCLEO = ("edition_blocks_es", "edition_blocks_en", "og_phrases_es", "og_phrases_en", "emotional_words_es", "emotional_words_en")
CALLADAS = ("style", "rol_sinfonico", "role_symphonic", "pilar", "pillar", "gesture_type", "sensory_anchor", "eje_valor", "value_axis", "lens", "lente", "punto_optimo")
PRESTADAS = {"grit", "checklist"}  # palabras que el español de estos libros usa a propósito


def palabras(t):
    return re.findall(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ’']+", re.sub(r"\[/?H\]", " ", t))


def lineas(x, idioma, ruta):
    if isinstance(x, dict):
        for k, v in x.items():
            if k in CALLADAS:
                continue
            if k == "_nucleus":
                v = {c: v.get(c) for c in NUCLEO if v.get(c)}
            yield from lineas(v, "en" if EN.match(k) else "es" if ES.match(k) else idioma, f"{ruta}.{k}")
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from lineas(v, idioma, f"{ruta}[{i}]")
    elif isinstance(x, str) and idioma:
        yield idioma, ruta, x


def fugas(libro):
    propios = set(w.lower() for w in palabras(" ".join(str(libro.get(k) or "") for k in ("titulo", "titulo_es", "titulo_en", "autor"))))
    for idioma, ruta, texto in lineas(libro, None, ""):
        otro = "es" if idioma == "en" else "en"
        malas = [w for w in palabras(texto) if w.lower() not in propios | PRESTADAS and not w[0].isupper() and len(w) > 2 and z(w.lower(), idioma) < 2.3 and z(w.lower(), otro) > 3.2]
        if malas:
            yield idioma, ruta, malas, texto


def main():
    vistas, leidas = {}, 0
    for c in CATALOGOS:
        ruta = os.path.join(CARPETA, c + ".json")
        if not os.path.exists(ruta):
            continue
        d = json.load(open(ruta, encoding="utf-8"))
        for libro in d["libros"] if "libros" in d else [d]:
            leidas += sum(1 for _ in lineas(libro, None, ""))
            for idioma, r, malas, texto in fugas(libro):
                vistas.setdefault((idioma, texto), (c, libro.get("titulo"), r, malas))
    for (idioma, texto), (c, titulo, r, malas) in sorted(vistas.items(), key=lambda e: (e[0][0], str(e[1][1]))):
        print(f"🔴 {idioma} · {c} · {titulo} · {r[1:]} · {', '.join(malas[:6])}\n      {texto[:200]}")
    print(f"{'🔴' if vistas else '🟢'} {leidas} líneas leídas, {len(vistas)} con palabras del otro idioma")
    return 1 if vistas else 0


if __name__ == "__main__":
    sys.exit(main())
