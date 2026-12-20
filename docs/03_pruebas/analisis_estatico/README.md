# Análisis estático de DentaGest

| Parte | Herramienta | Configuración | Antes | Después |
|---|---|---|---|---|
| Aplicación Django (`apps/`, `config/`) | Ruff 0.17.8 | `ruff.toml` | 24 hallazgos ([ruff_inicial.txt](ruff_inicial.txt)) | 0 ([ruff_final.txt](ruff_final.txt)) |
| Prototipo (`prototipo/code.js`) | ESLint 10 | `prototipo/eslint.config.js` | 239 problemas, 1 error (`prototipo/reportes/eslint_inicial.txt`) | 232 advertencias, 0 errores (`prototipo/reportes/eslint_final.txt`) |

## Ejecutar

```
ruff check apps config              # análisis
ruff check apps config --statistics # resumen por regla
ruff check apps config --fix        # corrige lo automático
```

## Reglas de Ruff

`E4`, `E7`, `E9` y `F` (errores y nombres sin usar), `I` (orden de importaciones), `SIM` (simplificaciones), `RUF` (reglas de Ruff) y `FURB` (código idiomático). Se ignoran `RUF001`, porque el texto en español usa comillas y guiones tipográficos a propósito, y `RUF012`, un falso positivo habitual en los atributos de clase de Django.

## Hallazgos y correcciones (20 dic 2026)

| Regla | Cant. | Problema | Corrección |
|---|---|---|---|
| FURB157 | 14 | `Decimal("50")` con texto innecesario | `Decimal(50)` (automática) |
| I001 | 3 | Importaciones desordenadas | Reordenadas (automática) |
| FURB188 | 1 | Recorte manual de un prefijo | `removeprefix` (automática) |
| SIM300 | 1 | Comparación "estilo Yoda" | Orden natural (automática) |
| RUF059 | 3 | Variables desempaquetadas sin usar | Prefijo `_` (manual) |
| E741 | 1 | Variable `l`, ambigua con `1` | Renombrada a `linea` (manual) |
| SIM117 | 1 | `with` anidados | Un solo `with` (manual) |

Tras las correcciones, las 406 pruebas siguen aprobadas.
