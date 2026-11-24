# Firma de correo animada de Grupotech

Generador de firmas de correo animadas para Cut Security, Aiem, Hazlo y Devits. Con un comando crea el GIF, una versión fija en PNG y el HTML para pegar en Outlook.

## Uso rápido

```
pip install -r requirements.txt
python firma.py --marca hazlo --nombre "Ana" --apellido "Pérez" --cargo "Diseñadora" --correo ana@hazlo.cl --telefono "22 869 1746"
```

Marcas disponibles: `cutsecurity`, `aiem`, `hazlo` y `devits`. Los resultados quedan en `salida/`.

Requisitos: Python 3.10 o superior y Chrome o Edge. Opcional: `gifski` y `gifsicle`, para un GIF más nítido y liviano.

## Uso como skill de Claude

Copia esta carpeta a `~/.claude/skills/firma-de-correo/` y pide: «crea mi firma de correo de Hazlo». Las instrucciones están en `SKILL.md`.

## Contenido

| Archivo | Para qué sirve |
|---|---|
| `firma.py` | Generador |
| `plantilla.html` | Diseño del panel con los datos de la persona |
| `marcas.json` | Colores, logo y sitio web de cada marca |
| `logos/` | Logos oficiales, con fondo transparente |
| `fonts/` | Tipografías Sora e Inter (licencia SIL Open Font) |
| `ejemplos/` | Una firma de muestra por marca |
| `SKILL.md` | Instrucciones de uso, instalación en Outlook y mejora |

Los logos son propiedad de Grupotech. Uso interno.
