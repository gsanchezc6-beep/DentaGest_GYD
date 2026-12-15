// Ejecuta los casos de casos.mjs con node:test. Guarda lo obtenido en reportes/pruebas_obtenidos.json;
// el estado y el tiempo de cada caso los escribe reporte-json.mjs.
import { test, after } from 'node:test';
import assert from 'node:assert/strict';
import { writeFileSync } from 'node:fs';
import { cargar } from './cargar.mjs';
import { ayudas } from './ayudas.mjs';
import { CASOS, prepararCasos } from './casos.mjs';

const h = ayudas(await cargar());
prepararCasos(h);

const objeto = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
// Solo se comparan las claves que el caso declara como esperadas.
const comparable = (obtenido, esperado) =>
  objeto(obtenido) && objeto(esperado) ? Object.fromEntries(Object.keys(esperado).map((k) => [k, obtenido[k]])) : obtenido;

const obtenidos = {};
for (const c of CASOS) {
  test(`${c.id} ${c.nombre}`, () => {
    const obtenido = structuredClone(c.ejecutar(h)); // copia al contexto de la prueba (los objetos de vm son de otro «realm»)
    obtenidos[c.id] = { obtenido, comparado: comparable(obtenido, c.esperado) };
    assert.deepStrictEqual(obtenidos[c.id].comparado, c.esperado);
  });
}

after(() => {
  // Con --test-name-pattern solo corren algunos casos: no sobrescribir los datos de la ejecución completa.
  if (Object.keys(obtenidos).length !== CASOS.length) return;
  const texto = JSON.stringify(obtenidos, (_, v) => (Number.isNaN(v) ? 'NaN' : v), 2);
  writeFileSync(new URL('../reportes/pruebas_obtenidos.json', import.meta.url), texto);
});
