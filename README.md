<p align="center"><img src="docs/portada.png" alt="Firma de correo animada de Grupotech" width="100%"></p>

# Firma de correo animada de Grupotech

Generador de firmas de correo animadas para Cut Security, Aiem, Hazlo y Devits. Un comando crea el GIF, una versión fija en PNG y el HTML para pegar en Outlook.

| Cut Security | Aiem |
|---|---|
| <img src="docs/demo-cutsecurity.gif" width="400" alt="Firma de Cut Security"> | <img src="docs/demo-aiem.gif" width="400" alt="Firma de Aiem"> |
| **Hazlo** | **Devits** |
| <img src="docs/demo-hazlo.gif" width="400" alt="Firma de Hazlo"> | <img src="docs/demo-devits.gif" width="400" alt="Firma de Devits"> |

## Instalación

Requisitos: Python 3.10 o superior, y Chrome o Edge.

```
git clone https://github.com/SICG1/firma-correo-grupotech.git
cd firma-correo-grupotech
pip install -r requirements.txt
```

Opcional: instala `gifski` y `gifsicle` para un GIF más nítido y liviano. Sin ellos el generador funciona igual y avisa.

## Uso

```
python firma.py --marca hazlo --nombre "Ana" --apellido "Pérez" --cargo "Diseñadora" --correo ana@hazlo.cl --telefono "22 869 1746"
```

Marcas disponibles: `cutsecurity`, `aiem`, `hazlo` y `devits`. Los resultados quedan en `salida/`:

- `Firma de correo <persona>.gif`: la firma animada.
- `Firma de correo <persona>.png`: la misma firma, fija.
- `Firma para copiar en Outlook <persona>.html`: lista para copiar y pegar.

## Instalar la firma en Outlook

1. Abre `Firma para copiar en Outlook <persona>.html` en el navegador.
2. Selecciona todo (Ctrl+A) y copia (Ctrl+C).
3. En Outlook: Configuración, Cuentas, Firmas. Crea una firma nueva y pega (Ctrl+V).
4. Márcala como predeterminada y prueba con un correo nuevo.

## Uso como skill de Claude

Copia esta carpeta a `~/.claude/skills/firma-de-correo/` y pide: «crea mi firma de correo de Hazlo». Las instrucciones están en `SKILL.md`.

## Cómo mejorarla

| Qué cambiar | Dónde |
|---|---|
| Colores, sitio web o logo de una marca | `marcas.json` |
| Una marca nueva | Una entrada en `marcas.json` y su logo PNG transparente en `logos/` |
| Tipografía, tamaños, iconos y forma del panel | `plantilla.html` |
| Tiempos y orden de la animación | `firma.py` |

Después de cada cambio, regenera los ejemplos y míralos antes de subirlos.

## Contenido

| Archivo | Para qué sirve |
|---|---|
| `firma.py` | Generador |
| `plantilla.html` | Diseño del panel con los datos de la persona |
| `marcas.json` | Colores, logo y sitio web de cada marca |
| `logos/` | Logos oficiales, con fondo transparente |
| `fonts/` | Tipografías Sora e Inter (licencia SIL Open Font) |
| `ejemplos/` | Una firma de muestra por marca |
| `docs/` | Portada y demostraciones de este documento |
| `SKILL.md` | Instrucciones para Claude |

Los logos son propiedad de Grupotech. Uso interno.
