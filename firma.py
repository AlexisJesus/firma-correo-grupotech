# -*- coding: utf-8 -*-
"""Genera una firma de correo animada con la marca de una empresa de Grupotech.

    python firma.py --marca cutsecurity --nombre Ana --apellido "Pérez Soto" --cargo "Analista SOC" \
        --correo ana@cutsecurity.cl --telefono "22 869 1746"

Pasos: 1) llena plantilla.html con los datos; 2) la captura a PNG con Chrome o Edge sin ventana; 3) separa el logo en
piezas y lo anima sobre esa base; 4) escribe el GIF y el HTML para pegar en Outlook.
El primer cuadro trae el logo completo, porque Outlook de escritorio antiguo muestra solo ese cuadro.
Requiere: pip install pillow numpy opencv-python. Opcional (mejor color y menos peso): gifski y gifsicle en el PATH.
"""
import argparse
import html
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

AQUI = Path(__file__).resolve().parent
ANCHO, ALTO = 1000, 290                             # la firma se muestra a la mitad: 500 x 145
AREA_X, AREA_Y, AREA_W, AREA_H = 34, 40, 380, 210   # zona blanca donde vive el logo, antes del arco
ANCHO_LOGO = 330
FPS = 14


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def hexa(c):
    return "#%02X%02X%02X" % tuple(int(round(v)) for v in c)


def mezcla(c, blanco):
    return tuple(v + (255 - v) * blanco for v in c)


def navegador():
    rutas = [os.environ.get("NAVEGADOR", ""), shutil.which("chrome") or "", shutil.which("msedge") or "",
             shutil.which("google-chrome") or "", shutil.which("chromium") or "",
             r"C:\Program Files\Google\Chrome\Application\chrome.exe",
             r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
             r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
             "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
             "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"]
    for r in rutas:
        if r and Path(r).exists():
            return r
    sys.exit("No encontré Chrome ni Edge. Indica la ruta en la variable de entorno NAVEGADOR.")


def separar_logo(ruta):
    """Devuelve el logo ya escalado y sus piezas, clasificadas por color: texto, acento (arco y punto) y gris."""
    logo = Image.open(ruta).convert("RGBA")
    logo = logo.crop(logo.getchannel("A").getbbox())
    alto = round(logo.height * ANCHO_LOGO / logo.width)
    assert alto <= AREA_H, f"el logo queda de {alto} px de alto y la zona tiene {AREA_H}"
    logo = logo.resize((ANCHO_LOGO, alto), Image.LANCZOS)
    color_px = np.array(logo.convert("RGB"), dtype=np.float32)
    alfa = np.array(logo.getchannel("A"), dtype=np.float32) / 255
    solidos = alfa > .6
    cv2.setRNGSeed(7)   # mismo resultado en cada ejecución
    _, _, centros_k = cv2.kmeans(color_px[solidos], 3, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, .5), 5,
                                 cv2.KMEANS_PP_CENTERS)
    clase = np.linalg.norm(color_px[..., None, :] - centros_k[None, None], axis=-1).argmin(-1)   # también los bordes suaves
    gris = int(centros_k.min(axis=1).argmax())                                                    # el gris es el más claro
    marcas = np.zeros(alfa.shape, dtype=np.int32)
    piezas, sig = {}, 1
    for k in range(3):
        n, m, st, ce = cv2.connectedComponentsWithStats(((alfa > .08) & (clase == k)).astype(np.uint8), connectivity=8)
        for i in range(1, n):
            if st[i, cv2.CC_STAT_AREA] > 8:
                marcas[m == i] = sig
                piezas[sig] = {"clase": k, "area": int(st[i, cv2.CC_STAT_AREA]),
                               "caja": int(st[i, cv2.CC_STAT_WIDTH] * st[i, cv2.CC_STAT_HEIGHT]),
                               "cx": float(ce[i][0]), "cy": float(ce[i][1])}
                sig += 1
    for i, p in piezas.items():
        px = color_px[(marcas == i) & solidos]
        p["color"] = np.median(px, axis=0) if len(px) else centros_k[p["clase"]]
    arco = max((i for i in piezas if piezas[i]["clase"] != gris), key=lambda i: piezas[i]["caja"])
    acento = piezas[arco]["clase"]
    de_acento = [i for i in piezas if piezas[i]["clase"] == acento and i != arco and piezas[i]["area"] > 60]
    punto = min(de_acento, key=lambda i: piezas[i]["cy"]) if de_acento else None
    extra = [i for i in piezas if piezas[i]["clase"] == acento and i not in (arco, punto)]
    grupo = sorted((i for i in piezas if piezas[i]["clase"] == gris), key=lambda i: piezas[i]["cx"])
    texto = [i for i in piezas if piezas[i]["clase"] not in (gris, acento)]
    # Renglones del texto: se cortan en el mayor salto vertical entre letras grandes.
    grandes = sorted(piezas[i]["cy"] for i in texto if piezas[i]["area"] > 60)
    saltos = [(b - a, (a + b) / 2) for a, b in zip(grandes, grandes[1:])]
    corte = max(saltos)[1] if saltos and max(saltos)[0] > alto * .12 else alto
    fila1 = sorted((i for i in texto if piezas[i]["cy"] < corte), key=lambda i: piezas[i]["cx"])
    fila2 = sorted((i for i in texto if piezas[i]["cy"] >= corte), key=lambda i: piezas[i]["cx"])
    if len(fila1) < 2 or len(fila2) < 2:     # un punto de la «i» suelto no es un renglón
        fila1, fila2 = sorted(texto, key=lambda i: piezas[i]["cx"]), []
    assert len(texto) >= 3 and grupo, f"el logo no se separó bien: {len(texto)} letras y {len(grupo)} piezas grises"
    return {"alto": alto, "alfa": alfa, "marcas": marcas, "piezas": piezas, "arco": arco, "punto": punto, "extra": extra,
            "fila1": fila1, "fila2": fila2, "grupo": grupo, "acento": tuple(piezas[arco]["color"])}


def animar(base_png, L, halo_rgb, salida):
    base = np.array(Image.open(base_png).convert("RGB"), dtype=np.float32)
    assert base.shape[:2] == (ALTO, ANCHO), f"la captura mide {base.shape[1]} x {base.shape[0]}; debe medir {ANCHO} x {ALTO}"
    alto, alfa, marcas, P, arco = L["alto"], L["alfa"], L["marcas"], L["piezas"], L["arco"]
    ox, oy = AREA_X + (AREA_W - ANCHO_LOGO) // 2, AREA_Y + (AREA_H - alto) // 2
    tinte = np.array(halo_rgb, dtype=np.float32)

    # El arco se dibuja barriendo su ángulo. Parte en un extremo del arco: el final del mayor hueco angular.
    ys, xs = np.nonzero(marcas == arco)
    cx, cy, _ = np.linalg.lstsq(np.c_[2 * xs, 2 * ys, np.ones(len(xs))], xs ** 2 + ys ** 2, rcond=None)[0]
    yy, xx = np.indices(alfa.shape)
    angulo = np.arctan2(yy - cy, xx - cx) % (math.pi * 2)
    del_arco = np.sort(angulo[ys, xs])
    huecos = np.diff(np.r_[del_arco, del_arco[0] + math.pi * 2])
    inicio = del_arco[(huecos.argmax() + 1) % len(del_arco)]
    ang_rel = (angulo - inicio) % (math.pi * 2)
    fin = ang_rel[marcas == arco].max()

    M = 30   # halo del arco para el pulso, en una zona mayor que el logo
    halo = np.zeros((alto + 2 * M, ANCHO_LOGO + 2 * M), dtype=np.float32)
    halo[M:M + alto, M:M + ANCHO_LOGO] = alfa * (marcas == arco)
    halo = cv2.GaussianBlur(halo, (0, 0), 9)
    halo = np.clip(halo / halo.max() * 1.2, 0, 1)

    def suave(t):
        t = min(max(t, 0), 1)
        return t * t * (3 - 2 * t)

    def cuadro(t, brillo=0.0):
        """t en segundos desde que empieza el armado; None = logo completo. brillo de 0 a 1 = pulso del arco."""
        capas = []

        def agrega(i, v=1.0, sube=0.0, esc=1.0):
            m = (alfa * (marcas == i)).astype(np.float32)
            T = np.float32([[esc, 0, P[i]["cx"] * (1 - esc)], [0, esc, P[i]["cy"] * (1 - esc) + sube]])
            capas.append((cv2.warpAffine(m, T, m.shape[::-1]) * v, P[i]["color"]))

        if t is None:
            for i in P:
                agrega(i)
        else:
            barrido = suave(t / 1.1) * fin
            capas.append((alfa * (marcas == arco) * np.clip((barrido - ang_rel) / .05 + 1, 0, 1), P[arco]["color"]))

            def aparece(fila, t0, paso, dur=.35, sube=10):
                for k, i in enumerate(fila):
                    v = suave((t - t0 - k * paso) / dur)
                    if v > 0:
                        agrega(i, v, (1 - v) * sube)

            aparece(L["fila1"], .75, .09)
            aparece(L["fila2"], 1.15, min(.06, .6 / max(len(L["fila2"]), 1)), sube=8)
            aparece(L["grupo"], 1.75, .018, sube=0)
            aparece(L["extra"], 1.0, .1, sube=0)
            v = suave((t - 1.05) / .3)
            if v > 0 and L["punto"]:
                agrega(L["punto"], v, esc=v + .35 * math.sin(v * math.pi))

        arr = base.copy()
        h = halo * brillo
        zona = arr[oy - M:oy - M + halo.shape[0], ox - M:ox - M + halo.shape[1]]
        zona[...] = zona * (1 - h[..., None]) + tinte * h[..., None]
        region = arr[oy:oy + alto, ox:ox + ANCHO_LOGO]
        for a, c in capas:
            a = np.clip(a, 0, 1)[..., None]
            region[...] = region * (1 - a) + c * a
        return Image.fromarray(np.round(arr).astype(np.uint8))

    fotogramas, duraciones = [cuadro(None)], [200]
    PULSO = 13   # pausa de 1,5 s en total: primer cuadro y pulso
    for k in range(1, PULSO + 1):
        fotogramas.append(cuadro(None, .9 * math.sin(math.pi * k / (PULSO + 1)) ** 2))
        duraciones.append(100)
    completo, vacio = np.array(fotogramas[0], dtype=np.float32), np.array(cuadro(-1), dtype=np.float32)
    for k in range(1, 5):
        fotogramas.append(Image.fromarray((completo * (1 - k / 4) + vacio * k / 4).astype(np.uint8)))
        duraciones.append(50)
    fotogramas.append(cuadro(-1))
    duraciones.append(280)
    for k in range(1, int(2.3 * FPS) + 1):
        fotogramas.append(cuadro(k / FPS))
        duraciones.append(round(1000 / FPS))

    gifski, gifsicle = shutil.which("gifski"), shutil.which("gifsicle")
    if gifski and gifsicle:
        # gifski usa una sola velocidad: los tiempos se repiten a 20 cuadros por segundo.
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            lista, acumulado = [], 0
            for f, ms in zip(fotogramas, duraciones):
                acumulado += ms
                while len(lista) * 50 < acumulado:
                    r = d / f"c{len(lista):04d}.png"
                    f.save(r)
                    lista.append(r)
            subprocess.run([gifski, "--fps", "20", "--quality", "90", "--repeat", "0", "-o", str(d / "g.gif"), *map(str, lista)],
                           check=True, capture_output=True)
            subprocess.run([gifsicle, "-O3", str(d / "g.gif"), "-o", str(salida)], check=True, capture_output=True)
    else:
        # shortcut: sin gifski el GIF pesa más y el texto pierde nitidez; instalar gifski y gifsicle para la calidad final.
        print("Aviso: no encontré gifski y gifsicle; uso Pillow (más peso y menos nitidez).")
        paleta = fotogramas[PULSO // 2 + 1].quantize(255, method=Image.MEDIANCUT, dither=Image.NONE)
        cuant = [f.quantize(palette=paleta, dither=Image.NONE) for f in fotogramas]
        cuant[0].save(salida, save_all=True, append_images=cuant[1:], duration=duraciones, loop=0, optimize=False)
    final = Image.open(salida)
    primero = np.array(final.convert("RGB"), dtype=int)
    assert np.abs(primero - np.array(fotogramas[0], dtype=int)).mean() < 2, "el primer cuadro debe traer el logo completo"
    fotogramas[0].save(Path(salida).with_suffix(".png"))   # imagen fija, por si un cliente de correo no acepta GIF
    return final.n_frames, round(Path(salida).stat().st_size / 1024)


def main():
    marcas = json.loads((AQUI / "marcas.json").read_text(encoding="utf-8"))
    a = argparse.ArgumentParser(description="Firma de correo animada de Grupotech")
    a.add_argument("--marca", required=True, choices=sorted(marcas))
    a.add_argument("--nombre", required=True)
    a.add_argument("--apellido", required=True)
    a.add_argument("--cargo", required=True)
    a.add_argument("--correo", required=True)
    a.add_argument("--telefono", required=True)
    a.add_argument("--web", help="por defecto, la de la marca")
    a.add_argument("--salida", default=str(AQUI / "salida"), help="carpeta donde quedan los archivos")
    o = a.parse_args()
    m = marcas[o.marca]
    web = o.web or m["web"]
    L = separar_logo(AQUI / m["logo"])
    acento = rgb(m["acento"]) if m.get("acento") else L["acento"]
    iconos = m.get("iconos") or hexa(mezcla(acento, .55))
    halo = rgb(m["halo"]) if m.get("halo") else mezcla(acento, .8)
    persona = f"{o.nombre} {o.apellido}"
    dest = Path(o.salida).resolve()
    dest.mkdir(parents=True, exist_ok=True)

    dominio = web[4:] if web.startswith("www.") else web
    datos = {"PANEL": m["panel"], "ACENTO": hexa(acento), "ICONOS": iconos, "NOMBRE": html.escape(o.nombre),
             "APELLIDO": html.escape(o.apellido), "CARGO": html.escape(o.cargo), "CORREO": html.escape(o.correo),
             "TELEFONO": html.escape(o.telefono),
             "WEB": ("www.<b>%s</b>" % html.escape(dominio)) if web.startswith("www.") else html.escape(web)}
    pagina = (AQUI / "plantilla.html").read_text(encoding="utf-8")
    for k, v in datos.items():
        pagina = pagina.replace("{{%s}}" % k, v)
    assert "{{" not in pagina, "quedó un campo sin llenar en la plantilla"
    base_html = AQUI / "_base.html"          # junto a fonts/, para que las rutas relativas funcionen
    base_png = dest / f"Base de la firma {persona}.png"
    base_html.write_text(pagina, encoding="utf-8")
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as perfil:
            subprocess.run([navegador(), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                            f"--user-data-dir={perfil}", f"--window-size={ANCHO},{ALTO}", "--virtual-time-budget=3000",
                            f"--screenshot={base_png}", base_html.as_uri()], check=True, capture_output=True, timeout=90)
    finally:
        base_html.unlink(missing_ok=True)
    captura = Image.open(base_png)
    if captura.size != (ANCHO, ALTO):        # algunos navegadores agregan o quitan unos píxeles de alto
        captura.crop((0, 0, ANCHO, ALTO)).save(base_png)

    gif = dest / f"Firma de correo {persona}.gif"
    cuadros, kb = animar(base_png, L, halo, gif)
    tel = "".join(c for c in o.telefono if c.isdigit())
    c_enlace = hexa(acento)
    # El texto alternativo va sin web, correo ni teléfono: algunos clientes de correo rompen la imagen si los trae.
    (dest / f"Firma para copiar en Outlook {persona}.html").write_text(f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><title>Firma para copiar en Outlook</title></head>
<body style="margin:16px;background:#ffffff">
<table cellpadding="0" cellspacing="0" border="0" role="presentation" style="border-collapse:collapse">
  <tr><td><a href="https://{html.escape(web)}" style="text-decoration:none">
    <img src="{html.escape(gif.name)}" width="500" height="145" border="0" style="display:block;width:500px;height:145px"
         alt="{html.escape(persona)}, {html.escape(o.cargo)}. {html.escape(m['nombre'])}."></a></td></tr>
  <tr><td style="padding-top:8px;font:12px Arial,sans-serif;color:{c_enlace}">
    <a href="mailto:{html.escape(o.correo)}" style="color:{c_enlace};text-decoration:none">{html.escape(o.correo)}</a>
    &nbsp;·&nbsp; <a href="tel:+56{tel}" style="color:{c_enlace};text-decoration:none">{html.escape(o.telefono)}</a>
    &nbsp;·&nbsp; <a href="https://{html.escape(web)}" style="color:{c_enlace};text-decoration:none">{html.escape(web)}</a>
  </td></tr>
</table>
</body></html>
""", encoding="utf-8")
    print(f"{gif}\n{cuadros} cuadros, {kb} KB · piezas: renglón 1 {len(L['fila1'])}, renglón 2 {len(L['fila2'])}, "
          f"grupo {len(L['grupo'])}, extra {len(L['extra'])} · acento {hexa(acento)}")


if __name__ == "__main__":
    main()
