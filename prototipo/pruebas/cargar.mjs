// Carga code.js sin modificar el archivo: lo lee como texto, añade en memoria una línea que expone
// sus funciones y lo ejecuta en un contexto aislado (node:vm) con un objeto figma simulado.
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

export const RUTA = new URL('../code.js', import.meta.url);
const FUNCIONES = ['rgb', 'rect', 'frame', 'text', 'bind', 'button', 'pill', 'panel', 'field', 'rule', 'cell',
  'message', 'screen', 'reminder', 'bk', 'booking', 'payment', 'amtModal', 'paymentSuccess', 'serviceForm'];
// Las constantes (const) aún no existen al inicio del cuerpo: se exponen con getters.
const CONSTANTES = ['paint', 'C', 'PAGES', 'LINKS', 'FICHAS', 'seq'];
const ANCLA = "'use strict';";

export function figmaSimulado() {
  let id = 0;
  const nodo = (type) => ({
    type, id: String(++id), children: [],
    appendChild(c) { c.parent = this; this.children.push(c); },
    resize(w, h) { this.width = w; this.height = h; },
    async setReactionsAsync(r) { this.reactions = r; },
  });
  const avisos = [];
  const figma = {
    createRectangle: () => nodo('RECTANGLE'),
    createFrame: () => nodo('FRAME'),
    createText: () => nodo('TEXT'),
    createPage: () => nodo('PAGE'),
    loadFontAsync: async () => {},
    async setCurrentPageAsync(p) { figma.currentPage = p; },
    currentPage: nodo('PAGE'),
    viewport: { scrollAndZoomIntoView() {} },
    notify: (mensaje, opciones = {}) => avisos.push({ mensaje, opciones }),
    closePlugin() { figma.cerrado = true; },
  };
  return { figma, avisos };
}

export async function cargar() {
  const fuente = readFileSync(RUTA, 'utf8');
  if (fuente.split(ANCLA).length !== 2) throw new Error('No se encontró una única ancla ' + ANCLA);
  const exponer = `globalThis.__dg={${FUNCIONES.join(',')},${CONSTANTES.map((c) => `get ${c}(){return ${c}}`).join(',')}};`;
  const { figma, avisos } = figmaSimulado();
  const contexto = vm.createContext({ figma, console });
  await vm.runInContext(fuente.replace(ANCLA, ANCLA + exponer), contexto, { filename: 'code.js' });
  const fallo = avisos.find((a) => a.opciones.error);
  if (fallo) throw new Error('El plugin terminó con error: ' + fallo.mensaje);
  return { u: contexto.__dg, figma, avisos, fuente };
}
