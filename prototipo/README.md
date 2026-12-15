# DentaGest · Análisis estático

Módulo evaluado en la práctica de análisis estático de Verificación y Validación de Software (UTEQ, 5.º B).

| Archivo | Contenido |
|---|---|
| `code.js` | Plugin de Figma que genera el prototipo navegable de DentaGest V3 (módulo analizado) |
| `demo.html` | Versión HTML del prototipo (referencia, fuera del alcance del análisis) |
| `manifest.json` | Manifiesto del plugin de Figma |
| `eslint.config.js` | Configuración de ESLint usada en la práctica |

El primer commit contiene el código original sin cambios; las correcciones van en commits posteriores.

## Ejecutar el análisis

Requiere Node.js 20 o superior.

```
npm install
npm run lint
```

`npm run lint:json` guarda el resultado en `reportes/eslint.json`.
