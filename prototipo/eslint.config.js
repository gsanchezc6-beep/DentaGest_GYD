// Configuración de ESLint para la práctica de análisis estático (V&V, UTEQ).
// Base: reglas recomendadas de ESLint (defectos potenciales) + reglas de
// mantenibilidad y estilo elegidas para clasificar los hallazgos según la guía.
const js = require("@eslint/js");
const globals = require("globals");

module.exports = [
  js.configs.recommended,
  {
    files: ["code.js"],
    languageOptions: {
      ecmaVersion: "latest",
      // Figma carga code.js como script, no como módulo.
      sourceType: "script",
      globals: {
        ...globals.browser,
        figma: "readonly", // API global que Figma inyecta en el plugin
      },
    },
    rules: {
      // Defectos potenciales
      eqeqeq: "error",
      "no-shadow": "warn",
      "no-unused-vars": ["error", { caughtErrors: "all" }],

      // Mantenibilidad
      complexity: ["warn", 10],
      "max-depth": ["warn", 4],
      "max-params": ["warn", 5],
      "max-lines-per-function": ["warn", { max: 60, skipComments: true }],
      "max-statements-per-line": ["warn", { max: 1 }],
      "no-nested-ternary": "warn",

      // Estilo
      "prefer-const": "warn",
      "no-var": "error",
      "max-len": ["warn", { code: 120, ignoreStrings: true }],
    },
  },
];
