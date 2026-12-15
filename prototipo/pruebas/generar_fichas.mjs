// Genera las fichas LaTeX a partir de casos.mjs y de los resultados de la última ejecución (npm test).
// Uso: node pruebas/generar_fichas.mjs  →  reportes/fichas_casos.tex, reportes/resumen_casos.tex
import { readFileSync, writeFileSync } from 'node:fs';
import { execSync } from 'node:child_process';
import { CASOS } from './casos.mjs';

const leer = (f) => JSON.parse(readFileSync(new URL('../reportes/' + f, import.meta.url), 'utf8'));
const { resultados, node, fecha } = leer('pruebas_resultados.json');
const obtenidos = leer('pruebas_obtenidos.json');
// Último commit que modificó code.js: no cambia cuando se agregan commits de pruebas.
const commit = execSync('git log -1 --format=%h -- code.js', { cwd: new URL('..', import.meta.url) }).toString().trim();
const porId = Object.fromEntries(resultados.map((r) => [r.id, r]));

// Defectos: análisis del equipo sobre los casos fallidos (ver informe, registro de defectos).
export const DEFECTOS = {
  'PU-01-CP-04': 'D-01 (robustez, latente)', 'PU-01-CP-05': 'D-02 (robustez, latente)',
  'PU-08-CP-04': 'D-03 (robustez, latente)', 'PU-11-CP-03': 'D-03 (robustez, latente)',
  'PU-15-CP-07': 'D-04 (funcional)', 'PU-18-CP-03': 'D-05 (funcional)', 'PU-20-CP-05': 'D-06 (funcional)',
};

const tex = (s) => String(s)
  .replace(/\\/g, '\\textbackslash{}').replace(/([{}$&#%_])/g, '\\$1').replace(/\^/g, '\\^{}').replace(/~/g, '\\~{}').replace(/'/g, '\\textquotesingle{}')
  .replace(/→/g, '$\\rightarrow$').replace(/⌄/g, '$\\vee$').replace(/−/g, '$-$').replace(/×/g, '$\\times$');
const fmt = (v) => {
  if (v === 'NaN') return 'NaN';
  if (typeof v === 'string') return `'${v}'`;
  if (Array.isArray(v)) return `[${v.map(fmt).join(', ')}]`;
  if (v && typeof v === 'object') return `{${Object.entries(v).map(([k, x]) => `${k}: ${fmt(x)}`).join(', ')}}`;
  return String(v);
};
const ms = (n) => n.toFixed(3).replace('.', ',') + ' ms';

const sinRegistro = CASOS.filter((c) => !porId[c.id] || !obtenidos[c.id]).map((c) => c.id);
if (sinRegistro.length) throw new Error('Casos sin resultado; ejecute npm test primero: ' + sinRegistro.join(', '));

const ficha = (c) => {
  const r = porId[c.id], o = obtenidos[c.id];
  const fallo = r.estado === 'Fallido';
  const obs = [c.obs, fallo ? `Defecto ${DEFECTOS[c.id] ?? '[PENDIENTE] sin clasificar'} registrado.` : 'Sin defectos observados.'].filter(Boolean).join(' ');
  const filas = [
    ['ID del caso', c.id], ['Nombre', tex(c.nombre)],
    ['Precondiciones', `Node.js ${node}; code.js del commit ${commit}, cargado sin cambios con figma simulado.`],
    ['Objetivo', tex(c.obj)], ['Módulo o función', `${c.unidad} / ${tex(c.funcion)}()`],
    ['Datos de entrada', '\\texttt{' + tex(c.entrada) + '}'], ['Resultado esperado', tex(c.esp)],
    ['Pasos de ejecución', `1) En la raíz del repositorio, ejecutar \\texttt{node -{}-test -{}-test-name-pattern=${c.id} pruebas/unidades.test.mjs}. 2) El caso invoca ${tex(c.funcion)}() y compara lo obtenido con lo esperado.`],
    ['Resultado obtenido', '\\texttt{' + tex(fmt(fallo ? o.obtenido : o.comparado)) + '}'],
    ['Estado', fallo ? '\\textbf{Fallido}' : 'Aprobado'], ['Tiempo de ejecución', ms(r.ms)], ['Observaciones', tex(obs)],
  ];
  return `\\begin{table}[H]\\centering\\caption{Ficha del caso ${c.id}}\\small\\renewcommand{\\arraystretch}{1.25}`
    + `\\begin{tabularx}{\\linewidth}{@{}p{3.8cm}>{\\raggedright\\arraybackslash}X@{}}\\toprule Campo & Detalle\\\\ \\midrule\n`
    + filas.map(([k, v]) => `${k} & ${v}\\\\`).join('\n')
    + '\n\\bottomrule\\end{tabularx}\\end{table}\n';
};

const cabecera = `% Generado por pruebas/generar_fichas.mjs a partir de la ejecución del ${fecha}. No editar a mano.\n`;
writeFileSync(new URL('../reportes/fichas_casos.tex', import.meta.url), cabecera + CASOS.map(ficha).join('\n'));

const aprobados = resultados.filter((r) => r.estado === 'Aprobado').length;
const resumen = cabecera
  + `\\begin{longtable}{@{}lllp{4.6cm}lr@{}}\\caption{Registro resumido de casos de prueba}\\label{tab:resumen}\\\\\\toprule ID & Función & Tipo & Nombre & Estado & Tiempo\\\\ \\midrule\\endfirsthead\n`
  + `\\toprule ID & Función & Tipo & Nombre & Estado & Tiempo\\\\ \\midrule\\endhead\n`
  + CASOS.map((c) => `${c.id} & ${tex(c.funcion)} & ${c.tipo} & ${tex(c.nombre)} & ${porId[c.id].estado} & ${ms(porId[c.id].ms)}\\\\`).join('\n')
  + `\n\\midrule\\multicolumn{6}{@{}l}{Total: ${CASOS.length} casos; ${aprobados} aprobados; ${CASOS.length - aprobados} fallidos.}\\\\\n\\bottomrule\\end{longtable}\n`;
writeFileSync(new URL('../reportes/resumen_casos.tex', import.meta.url), resumen);
console.log(`Fichas: ${CASOS.length} (${aprobados} aprobados, ${CASOS.length - aprobados} fallidos) · commit ${commit} · ${node}`);

// Identificación de unidades con su código fuente, extraído de code.js por nombre de función.
const { FICHAS_UNIDAD } = await import('./unidades.mjs');
const { UNIDADES } = await import('./casos.mjs');
const lineas = readFileSync(new URL('../code.js', import.meta.url), 'utf8').split(/\r?\n/);
const fuente = (nombre) => {
  const i = lineas.findIndex((l) => l.startsWith(`function ${nombre}(`) || l.startsWith(`const ${nombre}=`));
  if (i < 0) throw new Error('No se encontró ' + nombre + ' en code.js');
  let prof = 0, j = i;
  for (; j < lineas.length; j++) {
    for (const ch of lineas[j]) prof += ch === '{' ? 1 : ch === '}' ? -1 : 0;
    if (prof <= 0) break;
  }
  return { linea: i + 1, texto: lineas.slice(i, j + 1).join('\n') };
};
const unidadesTex = cabecera + UNIDADES.map(({ id, funcion }) => {
  const f = FICHAS_UNIDAD[id], src = fuente(funcion);
  const filas = [['Identificador', id], ['Módulo', f.modulo], ['Función', String.raw`\texttt{${tex(funcion)}}`], ['Descripción', tex(f.descripcion)],
    ['Parámetros', tex(f.parametros)], ['Reglas y restricciones', tex(f.reglas)], ['Comportamiento esperado', tex(f.comportamiento)],
    ['Casos diseñados', String(CASOS.filter((c) => c.unidad === id).length)]];
  return String.raw`\needspace{20\baselineskip}\subsection{${id}: \texttt{${tex(funcion)}}}` + '\n'
    + String.raw`\begin{table}[H]\centering\caption{Identificación de ${id}}\small\renewcommand{\arraystretch}{1.3}\begin{tabularx}{\linewidth}{@{}p{4.3cm}>{\raggedright\arraybackslash}X@{}}\toprule Campo & Detalle\\ \midrule` + '\n'
    + filas.map(([k, v]) => String.raw`${k} & ${v}\\`).join('\n') + '\n' + String.raw`\bottomrule\end{tabularx}\end{table}` + '\n'
    + String.raw`\begin{lstlisting}[caption={Código de ${id} (code.js, línea ${src.linea})}]` + '\n' + src.texto + '\n' + String.raw`\end{lstlisting}` + '\n';
}).join('\n');
writeFileSync(new URL('../reportes/unidades.tex', import.meta.url), unidadesTex);
console.log('Unidades: ' + UNIDADES.length);

// Datos de la ejecución como macros LaTeX, y salida de consola sin trazas de pila, para la sección de evidencias.
// En una terminal real el reporter spec escribe colores ANSI también en el archivo: se quitan.
const consola = readFileSync(new URL('../reportes/pruebas_consola.txt', import.meta.url), 'utf8').replace(/\x1b\[[0-9;]*m/g, '');
const duracion = Number(consola.match(/duration_ms ([\d.]+)/)?.[1]);
const cuando = new Date(fecha).toLocaleString('es-EC', { dateStyle: 'long', timeStyle: 'short', timeZone: 'America/Guayaquil' });
const macros = { pruebasTotal: CASOS.length, pruebasAprobados: aprobados, pruebasFallidos: CASOS.length - aprobados,
  pruebasFecha: cuando, pruebasNode: node, pruebasCommit: commit, pruebasDuracion: ms(duracion) };
writeFileSync(new URL('../reportes/datos_ejecucion.tex', import.meta.url),
  cabecera + Object.entries(macros).map(([k, v]) => '\\newcommand{\\' + k + '}{' + tex(v) + '}').join('\n') + '\n');
writeFileSync(new URL('../reportes/consola_evidencia.txt', import.meta.url),
  consola.split(/\r?\n/).slice(0, consola.split(/\r?\n/).findIndex((l) => l.startsWith('✖ failing tests')) >>> 0).join('\n'));
