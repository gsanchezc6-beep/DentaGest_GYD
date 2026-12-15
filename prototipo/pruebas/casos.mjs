// Casos de prueba de las 20 unidades. Cada caso declara su resultado esperado ANTES de ejecutarse;
// ejecutar(h) devuelve lo observado y la prueba compara solo las claves que figuran en «esperado».
// Las mismas definiciones alimentan las fichas del informe (generar_fichas.mjs).

const forma = (n) => ({
  nombre: n.name, x: n.x, y: n.y, ancho: n.width, alto: n.height,
  fondo: H.color(n.fills), borde: H.color(n.strokes), grosor: n.strokeWeight ?? null,
  radio: n.cornerRadius, recorta: n.clipsContent ?? null,
});
const letra = (t) => ({
  nombre: t.name, contenido: t.characters, fuente: t.fontName.style, tam: t.fontSize, color: H.color(t.fills),
  x: t.x, y: t.y, ancho: t.width, alto: t.height, alineacion: t.textAlignHorizontal, autoajuste: t.textAutoResize,
});
let H; // ayudas activas; las fija prepararCasos()
export const prepararCasos = (h) => { H = h; };

export const UNIDADES = [];
export const CASOS = [];
function unidad(id, funcion, casos) {
  UNIDADES.push({ id, funcion });
  casos.forEach((c, i) => CASOS.push({ id: `${id}-CP-${String(i + 1).padStart(2, '0')}`, unidad: id, funcion, ...c }));
}

unidad('PU-01', 'rgb', [
  { tipo: 'Positivo', nombre: 'Convierte un color de la paleta', obj: 'Comprobar que un color hexadecimal de 6 dígitos con «#» se convierte a componentes entre 0 y 1.',
    entrada: "hex = '#13858A'", esp: '{r: 19/255, g: 133/255, b: 138/255}',
    esperado: { r: 19 / 255, g: 133 / 255, b: 138 / 255 }, ejecutar: (h) => h.u.rgb('#13858A') },
  { tipo: 'Límite', nombre: 'Negro, valor mínimo', obj: 'Comprobar el extremo inferior del rango de cada componente.',
    entrada: "hex = '#000000'", esp: '{r: 0, g: 0, b: 0}', esperado: { r: 0, g: 0, b: 0 }, ejecutar: (h) => h.u.rgb('#000000') },
  { tipo: 'Límite', nombre: 'Blanco sin «#», valor máximo', obj: 'Comprobar el extremo superior y que el «#» es opcional.',
    entrada: "hex = 'FFFFFF'", esp: '{r: 1, g: 1, b: 1}', esperado: { r: 1, g: 1, b: 1 }, ejecutar: (h) => h.u.rgb('FFFFFF') },
  { tipo: 'Excepcional', nombre: 'Notación abreviada de 3 dígitos', obj: 'Comprobar que la notación abreviada de CSS (#RGB) se interpreta como #RRGGBB.',
    entrada: "hex = '#FFF'", esp: '{r: 1, g: 1, b: 1}, igual que #FFFFFF', esperado: { r: 1, g: 1, b: 1 }, ejecutar: (h) => h.u.rgb('#FFF'),
    obs: 'Hoy el plugin solo llama a rgb() con los colores de 6 dígitos de la constante C; el defecto está latente.' },
  { tipo: 'Negativo', nombre: 'Caracteres no hexadecimales', obj: 'Comprobar que un color inválido se rechaza en lugar de producir valores NaN.',
    entrada: "hex = 'zz1234'", esp: 'Lanza un error de color inválido', esperado: { lanzaError: true },
    ejecutar: (h) => h.intentar(() => ({ valor: h.u.rgb('zz1234') })),
    obs: 'Un NaN llegaría sin aviso a la propiedad fills de Figma.' },
]);

unidad('PU-02', 'paint', [
  { tipo: 'Positivo', nombre: 'Relleno sólido blanco', obj: 'Comprobar la estructura de relleno que espera la API de Figma.',
    entrada: "hex = '#FFFFFF'", esp: "[{type: 'SOLID', color: {r: 1, g: 1, b: 1}}]",
    esperado: [{ type: 'SOLID', color: { r: 1, g: 1, b: 1 } }], ejecutar: (h) => h.u.paint('#FFFFFF') },
  { tipo: 'Positivo', nombre: 'Rellenos independientes', obj: 'Comprobar que cada llamada devuelve un arreglo nuevo, para que modificar un nodo no afecte a otro.',
    entrada: "Dos llamadas con hex = '#13858A'", esp: 'Mismo contenido y distinta referencia', esperado: { mismoContenido: true, mismaReferencia: false },
    ejecutar: (h) => { const a = h.u.paint('#13858A'), b = h.u.paint('#13858A'); return { mismoContenido: JSON.stringify(a) === JSON.stringify(b), mismaReferencia: a === b }; } },
  { tipo: 'Excepcional', nombre: 'Color ausente', obj: 'Comprobar que la ausencia de color no produce un relleno silencioso.',
    entrada: 'hex = undefined', esp: 'Lanza un error', esperado: { lanzaError: true },
    ejecutar: (h) => h.intentar(() => ({ valor: h.u.paint(undefined) })) },
]);

unidad('PU-03', 'rect', [
  { tipo: 'Positivo', nombre: 'Rectángulo con fondo, radio y borde', obj: 'Comprobar que se aplican todos los parámetros y se añade al padre.',
    entrada: "p, 'Caja', 10, 20, 100, 50, C.white, 8, C.line", esp: 'Nodo «Caja» en (10, 20), 100×50, fondo white, borde line de 1 px, radio 8, dentro de p',
    esperado: { nombre: 'Caja', x: 10, y: 20, ancho: 100, alto: 50, fondo: 'white', borde: 'line', grosor: 1, radio: 8, enPadre: true },
    ejecutar: (h) => { const p = h.padre(); const r = h.u.rect(p, 'Caja', 10, 20, 100, 50, h.u.C.white, 8, h.u.C.line); return { ...forma(r), enPadre: r.parent === p }; } },
  { tipo: 'Límite', nombre: 'Sin fondo y valores por defecto', obj: 'Comprobar los valores por defecto de radio (0) y borde (ninguno) con fondo nulo.',
    entrada: "p, 'Caja', 0, 0, 40, 40, null", esp: 'Relleno transparente, sin borde, radio 0',
    esperado: { fondo: 'transparente', borde: null, grosor: null, radio: 0 },
    ejecutar: (h) => forma(h.u.rect(h.padre(), 'Caja', 0, 0, 40, 40, null)) },
  { tipo: 'Combinación', nombre: 'Borde sin fondo', obj: 'Comprobar que el borde se dibuja aunque el fondo sea una cadena vacía.',
    entrada: "p, 'Caja', 5, 5, 30, 30, '', 4, C.red", esp: 'Relleno transparente, borde red de 1 px, radio 4',
    esperado: { fondo: 'transparente', borde: 'red', grosor: 1, radio: 4 },
    ejecutar: (h) => forma(h.u.rect(h.padre(), 'Caja', 5, 5, 30, 30, '', 4, h.u.C.red)) },
]);

unidad('PU-04', 'frame', [
  { tipo: 'Positivo', nombre: 'Marco completo', obj: 'Comprobar parámetros, borde y que el marco no recorta su contenido.',
    entrada: "p, 'Marco', 10, 20, 200, 100, C.pale, 12, C.line", esp: 'Marco 200×100 en (10, 20), fondo pale, borde line, radio 12, clipsContent = false',
    esperado: { nombre: 'Marco', x: 10, y: 20, ancho: 200, alto: 100, fondo: 'pale', borde: 'line', grosor: 1, radio: 12, recorta: false },
    ejecutar: (h) => forma(h.u.frame(h.padre(), 'Marco', 10, 20, 200, 100, h.u.C.pale, 12, h.u.C.line)) },
  { tipo: 'Límite', nombre: 'Valores por defecto', obj: 'Comprobar radio 0 y ausencia de borde cuando no se indican.',
    entrada: "p, 'Marco', 0, 0, 50, 50, C.white", esp: 'Fondo white, sin borde, radio 0, sin recorte',
    esperado: { fondo: 'white', borde: null, radio: 0, recorta: false },
    ejecutar: (h) => forma(h.u.frame(h.padre(), 'Marco', 0, 0, 50, 50, h.u.C.white)) },
  { tipo: 'Combinación', nombre: 'Marco como contenedor', obj: 'Comprobar que el marco devuelto puede recibir hijos (uso en botones y menús).',
    entrada: "f = frame(p, 'Marco', 0, 0, 100, 100, null); text(f, 'T', 'x', 0, 0)", esp: 'El marco tiene 1 hijo y el texto lo reconoce como padre',
    esperado: { hijos: 1, padreDelTexto: true, fondo: 'transparente' },
    ejecutar: (h) => { const f = h.u.frame(h.padre(), 'Marco', 0, 0, 100, 100, null); const t = h.u.text(f, 'T', 'x', 0, 0); return { hijos: f.children.length, padreDelTexto: t.parent === f, fondo: h.color(f.fills) }; } },
]);

unidad('PU-05', 'text', [
  { tipo: 'Positivo', nombre: 'Texto con valores por defecto', obj: 'Comprobar fuente, tamaño, color, ancho, alto y alineación por defecto.',
    entrada: "p, 'Saludo', 'Hola', 5, 6", esp: "Contenido 'Hola', Inter Regular 15, color text, 300×22.5, alineado a la izquierda, auto-ajuste HEIGHT",
    esperado: { contenido: 'Hola', fuente: 'Regular', tam: 15, color: 'text', x: 5, y: 6, ancho: 300, alto: 22.5, alineacion: 'LEFT', autoajuste: 'HEIGHT' },
    ejecutar: (h) => letra(h.u.text(h.padre(), 'Saludo', 'Hola', 5, 6)) },
  { tipo: 'Límite', nombre: 'Alto mínimo con letra pequeña', obj: 'Comprobar que el alto nunca baja de 20 px (11 × 1.5 = 16.5).',
    entrada: "p, 'Nota', 'Hola', 0, 0, 120, 11, C.red, true, 'CENTER'", esp: 'Alto 20, Inter Bold, color red, centrado',
    esperado: { alto: 20, ancho: 120, fuente: 'Bold', tam: 11, color: 'red', alineacion: 'CENTER' },
    ejecutar: (h) => letra(h.u.text(h.padre(), 'Nota', 'Hola', 0, 0, 120, 11, h.u.C.red, true, 'CENTER')) },
  { tipo: 'Combinación', nombre: 'Contenido numérico', obj: 'Comprobar que un número se convierte a texto (precios y cantidades).',
    entrada: "p, 'Precio', 35, 0, 0", esp: "Contenido '35' (cadena)", esperado: { contenido: '35' },
    ejecutar: (h) => letra(h.u.text(h.padre(), 'Precio', 35, 0, 0)) },
]);

unidad('PU-06', 'bind', [
  { tipo: 'Positivo', nombre: 'Registra un enlace', obj: 'Comprobar que un destino válido se agrega a LINKS y se devuelve el mismo nodo.',
    entrada: "node = marco nuevo, key = 'P02'", esp: 'Un enlace nuevo con clave P02; devuelve el mismo nodo',
    esperado: { mismoNodo: true, enlacesNuevos: 1, clave: 'P02' },
    ejecutar: (h) => { const n = h.padre(), i = h.u.LINKS.length, r = h.u.bind(n, 'P02'); return { mismoNodo: r === n, enlacesNuevos: h.u.LINKS.length - i, clave: h.destino(n) }; } },
  { tipo: 'Negativo', nombre: 'Destino nulo', obj: 'Comprobar que sin destino no se registra ningún enlace.',
    entrada: 'node = marco nuevo, key = null', esp: 'Ningún enlace nuevo; devuelve el mismo nodo', esperado: { mismoNodo: true, enlacesNuevos: 0 },
    ejecutar: (h) => { const n = h.padre(), i = h.u.LINKS.length, r = h.u.bind(n, null); return { mismoNodo: r === n, enlacesNuevos: h.u.LINKS.length - i }; } },
  { tipo: 'Límite', nombre: 'Destino vacío', obj: 'Comprobar que una cadena vacía se trata como ausencia de destino.',
    entrada: "node = marco nuevo, key = ''", esp: 'Ningún enlace nuevo', esperado: { mismoNodo: true, enlacesNuevos: 0 },
    ejecutar: (h) => { const n = h.padre(), i = h.u.LINKS.length, r = h.u.bind(n, ''); return { mismoNodo: r === n, enlacesNuevos: h.u.LINKS.length - i }; } },
  { tipo: 'Combinación', nombre: 'Todos los enlaces del prototipo tienen destino', obj: 'Comprobar, tras ejecutar el plugin completo, que cada enlace registrado con bind() navega a una pantalla existente.',
    entrada: 'Enlaces registrados durante la carga del plugin', esp: '0 enlaces sin destino', esperado: { sinDestino: 0 },
    ejecutar: (h) => {
      const iniciales = h.u.LINKS.slice(0, h.inicial.enlaces);
      const sinDestino = iniciales.filter((l) => l.node.reactions?.[0]?.actions?.[0]?.destinationId !== h.inicial.paginas[l.key]).length;
      return { enlaces: iniciales.length, sinDestino };
    } },
]);

unidad('PU-07', 'button', [
  { tipo: 'Positivo', nombre: 'Botón primario por defecto', obj: 'Comprobar estilo, tamaño y texto del botón por defecto.',
    entrada: "p, 'Guardar', 0, 0", esp: "Marco 'Botón · Guardar' 160×44, fondo teal, radio 10, sin borde; texto 'Guardar' white, Bold, centrado; sin enlace",
    esperado: { nombre: 'Botón · Guardar', ancho: 160, alto: 44, fondo: 'teal', borde: null, radio: 10, texto: 'Guardar', colorTexto: 'white', fuente: 'Bold', alineacion: 'CENTER', destino: null },
    ejecutar: (h) => boton(h, h.u.button(h.padre(), 'Guardar', 0, 0)) },
  { tipo: 'Positivo', nombre: 'Botón secundario con destino', obj: 'Comprobar el estilo secundario (único con borde) y el enlace.',
    entrada: "p, 'Volver', 0, 0, 160, 44, 'secondary', 'P09'", esp: 'Fondo white, borde line, texto teal, destino P09',
    esperado: { fondo: 'white', borde: 'line', colorTexto: 'teal', destino: 'P09' },
    ejecutar: (h) => boton(h, h.u.button(h.padre(), 'Volver', 0, 0, 160, 44, 'secondary', 'P09')) },
  { tipo: 'Positivo', nombre: 'Botón de peligro', obj: 'Comprobar la paleta del estilo danger.',
    entrada: "p, 'Eliminar', 0, 0, 160, 44, 'danger'", esp: 'Fondo redbg, texto red, sin borde',
    esperado: { fondo: 'redbg', colorTexto: 'red', borde: null },
    ejecutar: (h) => boton(h, h.u.button(h.padre(), 'Eliminar', 0, 0, 160, 44, 'danger')) },
  { tipo: 'Negativo', nombre: 'Estilo inexistente', obj: 'Comprobar que un estilo no definido usa la paleta primaria.',
    entrada: "p, 'X', 0, 0, 160, 44, 'xyz'", esp: 'Fondo teal y texto white (paleta primary), sin error',
    esperado: { lanzaError: false, fondo: 'teal', colorTexto: 'white' },
    ejecutar: (h) => h.intentar(() => boton(h, h.u.button(h.padre(), 'X', 0, 0, 160, 44, 'xyz'))) },
  { tipo: 'Límite', nombre: 'Margen vertical mínimo del texto', obj: 'Comprobar que el texto queda centrado y nunca a menos de 7 px del borde superior.',
    entrada: "Alto 20 y alto 44, tamaño de letra 14", esp: 'Y del texto: 7 (mínimo) con alto 20 y 11.5 con alto 44',
    esperado: { yAlto20: 7, yAlto44: 11.5 },
    ejecutar: (h) => ({ yAlto20: h.u.button(h.padre(), 'A', 0, 0, 160, 20).children[0].y, yAlto44: h.u.button(h.padre(), 'B', 0, 0, 160, 44).children[0].y }) },
]);
function boton(h, f) {
  const t = f.children[0];
  return { ...forma(f), texto: t.characters, colorTexto: h.color(t.fills), fuente: t.fontName.style, alineacion: t.textAlignHorizontal, destino: h.destino(f) };
}

const etiqueta = (h, p) => {
  const [r, t] = p.children;
  return { nombre: r.name, fondo: h.color(r.fills), ancho: r.width, alto: r.height, radio: r.cornerRadius, texto: t.characters, colorTexto: h.color(t.fills), anchoTexto: t.width, alineacion: t.textAlignHorizontal };
};
unidad('PU-08', 'pill', [
  { tipo: 'Positivo', nombre: 'Etiqueta verde por defecto', obj: 'Comprobar la etiqueta de estado con los valores por defecto.',
    entrada: "p, 'Activo', 0, 0", esp: "Rectángulo 'Estado Activo' 118×28, greenbg, radio 15; texto 'Activo' green, centrado, ancho 106",
    esperado: { nombre: 'Estado Activo', fondo: 'greenbg', ancho: 118, alto: 28, radio: 15, texto: 'Activo', colorTexto: 'green', anchoTexto: 106, alineacion: 'CENTER' },
    ejecutar: (h) => { const p = h.padre(); h.u.pill(p, 'Activo', 0, 0); return etiqueta(h, p); } },
  { tipo: 'Positivo', nombre: 'Etiqueta naranja de pendiente', obj: 'Comprobar el estilo orange y el ancho del texto (ancho − 12).',
    entrada: "p, 'Pendiente', 0, 0, 95, 'orange'", esp: 'Fondo orangebg, texto orange, ancho del texto 83',
    esperado: { fondo: 'orangebg', colorTexto: 'orange', anchoTexto: 83 },
    ejecutar: (h) => { const p = h.padre(); h.u.pill(p, 'Pendiente', 0, 0, 95, 'orange'); return etiqueta(h, p); } },
  { tipo: 'Positivo', nombre: 'Etiqueta gris de cerrado', obj: 'Comprobar el estilo gray usado para el almuerzo.',
    entrada: "p, 'Cerrado', 0, 0, 102, 'gray'", esp: 'Fondo sky, texto muted', esperado: { fondo: 'sky', colorTexto: 'muted' },
    ejecutar: (h) => { const p = h.padre(); h.u.pill(p, 'Cerrado', 0, 0, 102, 'gray'); return etiqueta(h, p); } },
  { tipo: 'Negativo', nombre: 'Estilo inexistente', obj: 'Comprobar que un estilo no definido usa el estilo por defecto (green), como hace button().',
    entrada: "p, 'Activo', 0, 0, 118, 'azul'", esp: 'Sin error; fondo greenbg y texto green', esperado: { lanzaError: false, fondo: 'greenbg', colorTexto: 'green' },
    ejecutar: (h) => h.intentar(() => { const p = h.padre(); h.u.pill(p, 'Activo', 0, 0, 118, 'azul'); return etiqueta(h, p); }),
    obs: 'Causa del defecto D-03: colors[style] no tiene valor por defecto. El plugin solo usa estilos válidos, por lo que hoy está latente.' },
]);

unidad('PU-09', 'panel', [
  { tipo: 'Positivo', nombre: 'Tarjeta con título', obj: 'Comprobar la tarjeta y la posición del título (x + 24, y + 22, ancho − 48).',
    entrada: "p, 'Datos', 10, 20, 300, 200", esp: "2 elementos: tarjeta white con borde line y radio 16; título 'Datos' navy Bold 18 en (34, 42), ancho 252",
    esperado: { elementos: 2, fondo: 'white', borde: 'line', radio: 16, titulo: 'Datos', tituloX: 34, tituloY: 42, tituloAncho: 252, tituloTam: 18, tituloColor: 'navy', tituloFuente: 'Bold' },
    ejecutar: (h) => { const p = h.padre(); h.u.panel(p, 'Datos', 10, 20, 300, 200); const [r, t] = p.children;
      return { elementos: p.children.length, fondo: h.color(r.fills), borde: h.color(r.strokes), radio: r.cornerRadius, titulo: t.characters, tituloX: t.x, tituloY: t.y, tituloAncho: t.width, tituloTam: t.fontSize, tituloColor: h.color(t.fills), tituloFuente: t.fontName.style }; } },
  { tipo: 'Límite', nombre: 'Título vacío', obj: 'Comprobar que con título vacío solo se dibuja la tarjeta.',
    entrada: "p, '', 0, 0, 300, 200", esp: '1 elemento (rectángulo)', esperado: { elementos: 1, tipos: ['RECTANGLE'] },
    ejecutar: (h) => { const p = h.padre(); h.u.panel(p, '', 0, 0, 300, 200); return { elementos: p.children.length, tipos: p.children.map((n) => n.type) }; } },
  { tipo: 'Negativo', nombre: 'Título nulo', obj: 'Comprobar que un título nulo no genera un texto «null».',
    entrada: 'p, null, 0, 0, 300, 200', esp: '1 elemento (rectángulo)', esperado: { elementos: 1, tipos: ['RECTANGLE'] },
    ejecutar: (h) => { const p = h.padre(); h.u.panel(p, null, 0, 0, 300, 200); return { elementos: p.children.length, tipos: p.children.map((n) => n.type) }; } },
]);

const campoCompleto = (h, p, caja, etiquetaCampo) => {
  const ayuda = h.buscar(p, 'Mensaje campo', 'TEXT');
  return { etiqueta: h.texto(p, 'Etiqueta campo · ' + etiquetaCampo), devuelveCaja: caja === h.buscar(p, 'Campo editable · ' + etiquetaCampo),
    cajaY: caja.y, cajaAlto: caja.height, cajaAncho: caja.width, fondo: h.color(caja.fills), borde: h.color(caja.strokes),
    ...h.campo(p, etiquetaCampo), desplegable: !!h.buscar(caja, 'Desplegable'),
    ayuda: ayuda?.characters ?? null, colorAyuda: ayuda ? h.color(ayuda.fills) : null, ayudaY: ayuda?.y ?? null };
};
unidad('PU-10', 'field', [
  { tipo: 'Positivo', nombre: 'Campo con valor', obj: 'Comprobar etiqueta, caja (25 px bajo la etiqueta, 47 de alto) y contenido.',
    entrada: "p, 'Nombre', 'Ana', 10, 20", esp: "Etiqueta 'Nombre'; caja 310×47 en y = 45, fondo white, borde line; contenido 'Ana' color text; devuelve la caja",
    esperado: { etiqueta: 'Nombre', devuelveCaja: true, cajaY: 45, cajaAlto: 47, cajaAncho: 310, fondo: 'white', borde: 'line', contenido: 'Ana', colorContenido: 'text', ayuda: null, desplegable: false, destino: null },
    ejecutar: (h) => { const p = h.padre(); return campoCompleto(h, p, h.u.field(p, 'Nombre', 'Ana', 10, 20), 'Nombre'); } },
  { tipo: 'Límite', nombre: 'Campo vacío', obj: 'Comprobar el texto guía cuando no hay valor.',
    entrada: "p, 'Paciente *', '', 0, 0", esp: "Contenido 'Seleccionar...' en color muted", esperado: { contenido: 'Seleccionar...', colorContenido: 'muted' },
    ejecutar: (h) => { const p = h.padre(); return campoCompleto(h, p, h.u.field(p, 'Paciente *', '', 0, 0), 'Paciente *'); } },
  { tipo: 'Negativo', nombre: 'Campo inválido con ayuda', obj: 'Comprobar el resaltado de error y el mensaje de ayuda 79 px bajo la etiqueta.',
    entrada: "p, 'Monto', '0.00', 0, 0, 345, {invalid: true, help: 'El monto debe ser mayor que cero.'}", esp: 'Caja redbg con borde red; ayuda en red en y = 79',
    esperado: { fondo: 'redbg', borde: 'red', invalido: true, ayuda: 'El monto debe ser mayor que cero.', colorAyuda: 'red', ayudaY: 79 },
    ejecutar: (h) => { const p = h.padre(); return campoCompleto(h, p, h.u.field(p, 'Monto', '0.00', 0, 0, 345, { invalid: true, help: 'El monto debe ser mayor que cero.' }), 'Monto'); } },
  { tipo: 'Combinación', nombre: 'Desplegable con destino y marcador', obj: 'Comprobar la combinación de opciones dropdown, to y placeholder.',
    entrada: "p, 'Hora *', '10:00', 0, 0, 322, {dropdown: true, to: 'P04_X', placeholder: true}", esp: 'Muestra el icono ⌄, enlaza la caja a P04_X y el contenido va en muted',
    esperado: { desplegable: true, destino: 'P04_X', contenido: '10:00', colorContenido: 'muted' },
    ejecutar: (h) => { const p = h.padre(); return campoCompleto(h, p, h.u.field(p, 'Hora *', '10:00', 0, 0, 322, { dropdown: true, to: 'P04_X', placeholder: true }), 'Hora *'); } },
]);

const celda = (h, p) => {
  const [a, b] = p.children;
  return a.type === 'TEXT' ? { tipo: 'texto', contenido: a.characters, x: a.x, y: a.y, ancho: a.width, tam: a.fontSize, color: h.color(a.fills) }
    : { tipo: 'etiqueta', fondo: h.color(a.fills), y: a.y, ancho: a.width, texto: b.characters };
};
unidad('PU-11', 'cell', [
  { tipo: 'Positivo', nombre: 'Celda de texto plano', obj: 'Comprobar la celda simple de tabla (desplazada 2 px y 8 px, ancho − 6).',
    entrada: "p, '10:00', 100, 200, 57", esp: "Texto '10:00' en (102, 208), ancho 51, tamaño 13, color text",
    esperado: { tipo: 'texto', contenido: '10:00', x: 102, y: 208, ancho: 51, tam: 13, color: 'text' },
    ejecutar: (h) => { const p = h.padre(); h.u.cell(p, '10:00', 100, 200, 57); return celda(h, p); } },
  { tipo: 'Positivo', nombre: 'Celda con etiqueta de estado', obj: 'Comprobar que un estilo distinto de plain dibuja una etiqueta (y + 2, ancho − 8).',
    entrada: "p, 'Atendida', 0, 0, 99, 'green'", esp: "Etiqueta greenbg en y = 2, ancho 91, texto 'Atendida'",
    esperado: { tipo: 'etiqueta', fondo: 'greenbg', y: 2, ancho: 91, texto: 'Atendida' },
    ejecutar: (h) => { const p = h.padre(); h.u.cell(p, 'Atendida', 0, 0, 99, 'green'); return celda(h, p); } },
  { tipo: 'Negativo', nombre: 'Estilo de celda inexistente', obj: 'Comprobar que un estilo no definido no interrumpe el dibujo de la tabla.',
    entrada: "p, 'X', 0, 0, 99, 'azul'", esp: 'Sin error; se dibuja una etiqueta', esperado: { lanzaError: false, tipo: 'etiqueta' },
    ejecutar: (h) => h.intentar(() => { const p = h.padre(); h.u.cell(p, 'X', 0, 0, 99, 'azul'); return celda(h, p); }),
    obs: 'Mismo defecto D-03: cell() delega en pill() cualquier estilo distinto de plain y hereda su fallo.' },
]);

const aviso = (h, p) => { const [r, t] = p.children; return { fondo: h.color(r.fills), alto: r.height, radio: r.cornerRadius, texto: t.characters, colorTexto: h.color(t.fills), fuente: t.fontName.style, textoX: t.x, textoY: t.y, textoAncho: t.width }; };
unidad('PU-12', 'message', [
  { tipo: 'Positivo', nombre: 'Mensaje de error por defecto', obj: 'Comprobar el mensaje de error y la posición del texto (x + 15, y + 17, ancho − 30).',
    entrada: "p, 'Horario ocupado', 10, 20, 700", esp: 'Fondo redbg, alto 54, radio 9; texto red Bold en (25, 37), ancho 670',
    esperado: { fondo: 'redbg', alto: 54, radio: 9, texto: 'Horario ocupado', colorTexto: 'red', fuente: 'Bold', textoX: 25, textoY: 37, textoAncho: 670 },
    ejecutar: (h) => { const p = h.padre(); h.u.message(p, 'Horario ocupado', 10, 20, 700); return aviso(h, p); } },
  { tipo: 'Positivo', nombre: 'Mensaje informativo', obj: 'Comprobar la paleta del tipo info.',
    entrada: "p, 'Revise los datos', 0, 0, 700, 'info'", esp: 'Fondo pale, texto deep', esperado: { fondo: 'pale', colorTexto: 'deep' },
    ejecutar: (h) => { const p = h.padre(); h.u.message(p, 'Revise los datos', 0, 0, 700, 'info'); return aviso(h, p); } },
  { tipo: 'Negativo', nombre: 'Tipo no previsto', obj: 'Comprobar que un tipo distinto de error se muestra como informativo y no falla.',
    entrada: "p, 'Aviso', 0, 0, 700, 'aviso'", esp: 'Fondo pale, texto deep, sin error', esperado: { lanzaError: false, fondo: 'pale', colorTexto: 'deep' },
    ejecutar: (h) => h.intentar(() => { const p = h.padre(); h.u.message(p, 'Aviso', 0, 0, 700, 'aviso'); return aviso(h, p); }) },
]);

unidad('PU-13', 'bk', [
  { tipo: 'Límite', nombre: 'Formulario vacío', obj: 'Comprobar la clave del estado inicial de Nueva cita.', entrada: '0, 0, 0', esp: "'P04'", esperado: 'P04', ejecutar: (h) => h.u.bk(0, 0, 0) },
  { tipo: 'Positivo', nombre: 'Cita lista para agendar', obj: 'Comprobar la clave cuando paciente, servicio y hora libre (11:30) están elegidos.', entrada: '1, 1, 2', esp: "'P04_READY'", esperado: 'P04_READY', ejecutar: (h) => h.u.bk(1, 1, 2) },
  { tipo: 'Negativo', nombre: 'Horario ocupado', obj: 'Comprobar la clave del conflicto con la cita de las 10:00 (no se superponen citas).', entrada: '1, 1, 1', esp: "'P04_CONFLICT'", esperado: 'P04_CONFLICT', ejecutar: (h) => h.u.bk(1, 1, 1) },
  { tipo: 'Negativo', nombre: 'Hora de almuerzo', obj: 'Comprobar la clave de la hora 13:00 (almuerzo de 13:00 a 14:00).', entrada: '1, 1, 3', esp: "'P04_LUNCH'", esperado: 'P04_LUNCH', ejecutar: (h) => h.u.bk(1, 1, 3) },
  { tipo: 'Positivo', nombre: 'Otra paciente', obj: 'Comprobar la clave genérica de una combinación sin nombre propio.', entrada: '2, 1, 2', esp: "'P04_B_212_MAIN'", esperado: 'P04_B_212_MAIN', ejecutar: (h) => h.u.bk(2, 1, 2) },
  { tipo: 'Combinación', nombre: 'Menú en minúsculas', obj: 'Comprobar que el nombre del menú se normaliza a mayúsculas.', entrada: "1, 1, 2, 'hour'", esp: "'P04_B_112_HOUR'", esperado: 'P04_B_112_HOUR', ejecutar: (h) => h.u.bk(1, 1, 2, 'hour') },
  { tipo: 'Combinación', nombre: 'Todas las claves tienen pantalla', obj: 'Comprobar que las 96 combinaciones (3 pacientes × 2 servicios × 4 horas × 4 menús) producen claves con pantalla creada.',
    entrada: 'pa 0–2, sv 0–1, hr 0–3, menú vacío/PATIENT/SERVICE/HOUR', esp: '96 combinaciones, 0 sin pantalla', esperado: { combinaciones: 96, sinPantalla: 0 },
    ejecutar: (h) => { let n = 0, sin = 0; for (let pa = 0; pa <= 2; pa++) for (let sv = 0; sv <= 1; sv++) for (let hr = 0; hr <= 3; hr++) for (const m of ['', 'PATIENT', 'SERVICE', 'HOUR']) { n++; if (!h.u.PAGES[h.u.bk(pa, sv, hr, m)]) sin++; } return { combinaciones: n, sinPantalla: sin }; } },
]);

const pantalla = (h, p) => ({
  nombre: p.name, ancho: p.width, alto: p.height, recorta: p.clipsContent, titulo: h.texto(p, 'Título pantalla'), subtitulo: h.texto(p, 'Descripción de sección'),
  activa: p.children.filter((n) => n.name.startsWith('Navegación · ') && h.color(n.fills) === 'pale').map((n) => n.name),
  enlacesMenu: p.children.filter((n) => n.name.startsWith('Navegación · ')).map((n) => h.destino(n)),
});
unidad('PU-14', 'screen', [
  { tipo: 'Positivo', nombre: 'Pantalla completa', obj: 'Comprobar el marco de 1440×900, su registro en PAGES, el título, el subtítulo y la sección activa del menú.',
    entrada: "'PRUEBA_A', 'Prueba', 'P07', 'Subtítulo'", esp: "Marco 'PRUEBA_A · Prueba' 1440×900 registrado en PAGES; título y subtítulo; solo «Cobros» activa; menú enlazado a P02, P03, P05, P07, P08, P09",
    esperado: { nombre: 'PRUEBA_A · Prueba', ancho: 1440, alto: 900, recorta: true, registrada: true, titulo: 'Prueba', subtitulo: 'Subtítulo', activa: ['Navegación · Cobros'], enlacesMenu: ['P02', 'P03', 'P05', 'P07', 'P08', 'P09'] },
    ejecutar: (h) => { const p = h.u.screen('PRUEBA_A', 'Prueba', 'P07', 'Subtítulo'); return { ...pantalla(h, p), registrada: h.u.PAGES.PRUEBA_A === p }; } },
  { tipo: 'Límite', nombre: 'Valores por defecto', obj: 'Comprobar que sin subtítulo no se dibuja la descripción y que la sección por defecto es Inicio.',
    entrada: "'PRUEBA_B', 'Prueba'", esp: "Sin subtítulo; activa «Inicio»", esperado: { subtitulo: null, activa: ['Navegación · Inicio'] },
    ejecutar: (h) => pantalla(h, h.u.screen('PRUEBA_B', 'Prueba')) },
  { tipo: 'Negativo', nombre: 'Sección inexistente', obj: 'Comprobar que una sección desconocida no resalta ningún elemento del menú.',
    entrada: "'PRUEBA_C', 'Prueba', 'P99'", esp: 'Ninguna sección activa', esperado: { activa: [] },
    ejecutar: (h) => pantalla(h, h.u.screen('PRUEBA_C', 'Prueba', 'P99')) },
  { tipo: 'Combinación', nombre: 'Claves únicas en el prototipo', obj: 'Comprobar, tras ejecutar el plugin completo, que ninguna pantalla sobrescribió a otra en PAGES.',
    entrada: 'Pantallas creadas durante la carga del plugin', esp: 'Número de pantallas creadas igual al número de claves', esperado: { iguales: true },
    ejecutar: (h) => ({ pantallas: h.inicial.pantallas, claves: h.inicial.claves, iguales: h.inicial.pantallas === h.inicial.claves }) },
]);

const cita = (h, p) => ({
  titulo: h.texto(p, 'Título pantalla'), paciente: h.campo(p, 'Paciente *').contenido, servicio: h.campo(p, 'Servicio *').contenido,
  hora: h.campo(p, 'Hora *').contenido, horaInvalida: h.campo(p, 'Hora *').invalido, ayudaHora: h.texto(p, 'Mensaje campo'),
  mensaje: h.texto(p, 'Mensaje'), agendar: h.botones(p)['Agendar cita'],
});
unidad('PU-15', 'booking', [
  { tipo: 'Positivo', nombre: 'Cita en horario libre', obj: 'Comprobar el formulario completo con hora libre y que «Agendar cita» lleva a la confirmación.',
    entrada: "1, 1, 2, '', 'PRUEBA_BK1'", esp: "Título 'Nueva cita'; Beatriz Vega, Limpieza dental · $35.00, 11:30 sin error; mensaje informativo; Agendar → P04_SUCCESS",
    esperado: { titulo: 'Nueva cita', paciente: 'Beatriz Vega', servicio: 'Limpieza dental · $35.00', hora: '11:30', horaInvalida: false, mensaje: 'Revise los datos antes de confirmar.', agendar: 'P04_SUCCESS' },
    ejecutar: (h) => cita(h, h.u.booking(1, 1, 2, '', 'PRUEBA_BK1')) },
  { tipo: 'Negativo', nombre: 'Cita superpuesta', obj: 'Comprobar que la hora ocupada se marca y no permite avanzar (regla: sin citas superpuestas).',
    entrada: "1, 1, 1, '', 'PRUEBA_BK2'", esp: "Hora 10:00 en rojo con 'Horario ocupado. Seleccione otra hora.'; mensaje 'Este horario ya está ocupado.'; Agendar se queda en la misma pantalla",
    esperado: { hora: '10:00', horaInvalida: true, ayudaHora: 'Horario ocupado. Seleccione otra hora.', mensaje: 'Este horario ya está ocupado.', agendar: 'PRUEBA_BK2' },
    ejecutar: (h) => cita(h, h.u.booking(1, 1, 1, '', 'PRUEBA_BK2')) },
  { tipo: 'Negativo', nombre: 'Cita en el almuerzo', obj: 'Comprobar el bloqueo de 13:00 a 14:00 (regla: almuerzo).',
    entrada: "1, 1, 3, '', 'PRUEBA_BK3'", esp: "Hora 13:00 en rojo con 'El consultorio cierra de 13:00 a 14:00.'; mensaje de almuerzo; Agendar se queda en la misma pantalla",
    esperado: { hora: '13:00', horaInvalida: true, ayudaHora: 'El consultorio cierra de 13:00 a 14:00.', mensaje: 'No se permiten citas durante el almuerzo.', agendar: 'PRUEBA_BK3' },
    ejecutar: (h) => cita(h, h.u.booking(1, 1, 3, '', 'PRUEBA_BK3')) },
  { tipo: 'Límite', nombre: 'Campos obligatorios vacíos', obj: 'Comprobar el aviso de obligatorios cuando no se eligió nada.',
    entrada: "0, 0, 0, '', 'PRUEBA_BK4', false, true", esp: "Los tres campos en 'Seleccionar...'; mensaje 'Complete paciente, servicio y hora antes de continuar.'; Agendar → P04_REQUIRED",
    esperado: { paciente: 'Seleccionar...', servicio: 'Seleccionar...', hora: 'Seleccionar...', mensaje: 'Complete paciente, servicio y hora antes de continuar.', agendar: 'P04_REQUIRED' },
    ejecutar: (h) => cita(h, h.u.booking(0, 0, 0, '', 'PRUEBA_BK4', false, true)) },
  { tipo: 'Positivo', nombre: 'Atención sin cita', obj: 'Comprobar el modo de paciente que llega sin cita (se atiende si está libre).',
    entrada: "1, 1, 2, '', 'PRUEBA_BK5', true", esp: "Título 'Atención sin cita'; Agendar → P04_SUCCESS", esperado: { titulo: 'Atención sin cita', agendar: 'P04_SUCCESS' },
    ejecutar: (h) => cita(h, h.u.booking(1, 1, 2, '', 'PRUEBA_BK5', true)) },
  { tipo: 'Combinación', nombre: 'Menú de horas', obj: 'Comprobar que cada hora del menú lleva al estado correspondiente.',
    entrada: "1, 1, 0, 'HOUR', 'PRUEBA_BK6'", esp: '10:00 → P04_CONFLICT, 11:30 → P04_READY, 13:00 → P04_LUNCH',
    esperado: { menu: true, opciones: { '10:00': 'P04_CONFLICT', '11:30': 'P04_READY', '13:00': 'P04_LUNCH' } },
    ejecutar: (h) => { const m = h.buscar(h.u.booking(1, 1, 0, 'HOUR', 'PRUEBA_BK6'), 'Seleccionar hora'); return { menu: !!m, opciones: m && h.botones(m) }; } },
  { tipo: 'Combinación', nombre: 'Confirmación de otra paciente', obj: 'Comprobar que la confirmación muestra a la paciente elegida (Lucía Ramírez) y no otra.',
    entrada: "2, 1, 2, '', 'PRUEBA_BK7' y la pantalla de destino de «Agendar cita»", esp: "La confirmación contiene 'Lucía Ramírez'", esperado: { contienePaciente: true },
    ejecutar: (h) => { const destino = h.botones(h.u.booking(2, 1, 2, '', 'PRUEBA_BK7'))['Agendar cita']; const detalle = h.texto(h.u.PAGES[destino], 'Detalle'); return { destino, detalle, contienePaciente: detalle.includes('Lucía Ramírez') }; },
    obs: 'El prototipo tiene una sola pantalla de confirmación con datos fijos.' },
]);

const recordatorio = (h, p) => ({ estado: h.texto(p, 'Etiqueta estado'), para: h.texto(p, 'Para'), mensaje: h.texto(p, 'Texto'), botones: h.botones(p) });
unidad('PU-16', 'reminder', [
  { tipo: 'Positivo', nombre: 'Recordatorio pendiente de María', obj: 'Comprobar el destinatario, el estado y los destinos del recordatorio del día anterior.',
    entrada: "'PRUEBA_R1', 'MARIA'", esp: "Estado 'Pendiente'; para 'María Pérez · martes 24 de noviembre de 2026 · 10:00'; Marcar como enviado → P02_MARIA_SENT; Ver historial → P05_MARIA",
    esperado: { estado: 'Pendiente', para: 'María Pérez · martes 24 de noviembre de 2026 · 10:00', botones: { 'Marcar como enviado': 'P02_MARIA_SENT', 'Ver historial': 'P05_MARIA' } },
    ejecutar: (h) => recordatorio(h, h.u.reminder('PRUEBA_R1', 'MARIA')) },
  { tipo: 'Positivo', nombre: 'Recordatorio ya enviado de Pablo', obj: 'Comprobar que un recordatorio enviado cambia el estado y el botón principal.',
    entrada: "'PRUEBA_R2', 'PABLO', true", esp: "Estado 'Enviado'; Volver al inicio → P02_PABLO_SENT; Ver historial → P05_PABLO",
    esperado: { estado: 'Enviado', botones: { 'Volver al inicio': 'P02_PABLO_SENT', 'Ver historial': 'P05_PABLO' } },
    ejecutar: (h) => recordatorio(h, h.u.reminder('PRUEBA_R2', 'PABLO', true)) },
  { tipo: 'Combinación', nombre: 'El otro recordatorio ya se envió', obj: 'Comprobar que, si el otro paciente ya recibió el suyo, se vuelve al inicio con ambos enviados.',
    entrada: "'PRUEBA_R3', 'MARIA', false, true", esp: 'Marcar como enviado → P02_BOTH_SENT', esperado: { botones: { 'Marcar como enviado': 'P02_BOTH_SENT', 'Ver historial': 'P05_MARIA' } },
    ejecutar: (h) => recordatorio(h, h.u.reminder('PRUEBA_R3', 'MARIA', false, true)) },
  { tipo: 'Positivo', nombre: 'Texto del mensaje de WhatsApp', obj: 'Comprobar el mensaje preparado con el nombre y la hora del paciente.',
    entrada: "'PRUEBA_R4', 'PABLO'", esp: "'Hola, Pablo Solís. Le recordamos su cita odontológica del martes 24/11 a las 12:30. ¡Le esperamos!'",
    esperado: { mensaje: 'Hola, Pablo Solís. Le recordamos su cita odontológica del martes 24/11 a las 12:30. ¡Le esperamos!' },
    ejecutar: (h) => recordatorio(h, h.u.reminder('PRUEBA_R4', 'PABLO')) },
]);

const cobro = (h, p) => {
  const monto = h.campo(p, 'Monto recibido *'), sesiones = h.campo(p, 'Tratamiento de varias sesiones');
  return { monto: monto.contenido, montoInvalido: monto.invalido, enlaceMonto: monto.destino, ayuda: h.texto(p, 'Mensaje campo'), mensaje: h.texto(p, 'Mensaje'),
    precioSugerido: h.campo(p, 'Precio sugerido').contenido, total: h.texto(p, 'Monto'), sesiones: sesiones.contenido, enlaceSesiones: sesiones.destino, botones: h.botones(p) };
};
unidad('PU-17', 'payment', [
  { tipo: 'Positivo', nombre: 'Cobro inicial sin monto', obj: 'Comprobar el formulario de cobro en efectivo antes de ingresar el monto.',
    entrada: "'PRUEBA_P1'", esp: "Monto 'Seleccionar...'; precio sugerido 'USD 35.00'; total '$35.00'; Registrar pago → P07_INVALID; Ver ficha → P05",
    esperado: { monto: 'Seleccionar...', montoInvalido: false, enlaceMonto: 'P07_AMOUNT', precioSugerido: 'USD 35.00', total: '$35.00', botones: { Cancelar: 'P02', 'Registrar pago': 'P07_INVALID', 'Ver ficha del paciente': 'P05' } },
    ejecutar: (h) => cobro(h, h.u.payment('PRUEBA_P1')) },
  { tipo: 'Positivo', nombre: 'Monto válido', obj: 'Comprobar que con monto válido se puede registrar el pago.',
    entrada: "'PRUEBA_P2', 'valid'", esp: "Monto '35.00'; Registrar pago → P07_SUCCESS", esperado: { monto: '35.00', montoInvalido: false, mensaje: null, registrar: 'P07_SUCCESS' },
    ejecutar: (h) => { const r = cobro(h, h.u.payment('PRUEBA_P2', 'valid')); return { ...r, registrar: r.botones['Registrar pago'] }; } },
  { tipo: 'Negativo', nombre: 'Monto cero rechazado', obj: 'Comprobar el error al intentar registrar un monto de cero.',
    entrada: "'PRUEBA_P3', 'error'", esp: "Monto '0.00' en rojo; ayuda 'El monto debe ser mayor que cero.'; mensaje 'Introduzca un monto mayor que cero.'; Registrar → P07_INVALID",
    esperado: { monto: '0.00', montoInvalido: true, ayuda: 'El monto debe ser mayor que cero.', mensaje: 'Introduzca un monto mayor que cero.', registrar: 'P07_INVALID' },
    ejecutar: (h) => { const r = cobro(h, h.u.payment('PRUEBA_P3', 'error')); return { ...r, registrar: r.botones['Registrar pago'] }; } },
  { tipo: 'Límite', nombre: 'Monto cero aún no enviado', obj: 'Comprobar que 0.00 seleccionado no se marca como error hasta intentar registrar.',
    entrada: "'PRUEBA_P4', 'zero'", esp: "Monto '0.00' sin resaltar; sin mensaje; Registrar → P07_INVALID", esperado: { monto: '0.00', montoInvalido: false, mensaje: null, registrar: 'P07_INVALID' },
    ejecutar: (h) => { const r = cobro(h, h.u.payment('PRUEBA_P4', 'zero')); return { ...r, registrar: r.botones['Registrar pago'] }; } },
  { tipo: 'Combinación', nombre: 'Cobro de Carla Torres', obj: 'Comprobar que las claves que empiezan por P07_CARLA usan los destinos de Carla y que sin ficha no aparece el botón.',
    entrada: "'P07_CARLA_PRUEBA', 'valid', 'Carla Torres', 'Control general', 20", esp: "Total '$20.00'; monto → P07_CARLA_AMOUNT; Registrar → P07_CARLA_SUCCESS; sin «Ver ficha del paciente»",
    esperado: { total: '$20.00', enlaceMonto: 'P07_CARLA_AMOUNT', botones: { Cancelar: 'P02', 'Registrar pago': 'P07_CARLA_SUCCESS' } },
    ejecutar: (h) => cobro(h, h.u.payment('P07_CARLA_PRUEBA', 'valid', 'Carla Torres', 'Control general', 20)) },
  { tipo: 'Combinación', nombre: 'Tratamiento de varias sesiones', obj: 'Comprobar la opción de tratamiento largo (se paga al inicio).',
    entrada: "'PRUEBA_P6', 'blank', 'Ana Morales', 'Limpieza dental', 35, true", esp: "Varias sesiones 'Sí' → P07_VALID; monto → P07_AMOUNT_YES",
    esperado: { sesiones: 'Sí', enlaceSesiones: 'P07_VALID', enlaceMonto: 'P07_AMOUNT_YES' },
    ejecutar: (h) => cobro(h, h.u.payment('PRUEBA_P6', 'blank', 'Ana Morales', 'Limpieza dental', 35, true)) },
]);

unidad('PU-18', 'amtModal', [
  { tipo: 'Positivo', nombre: 'Selector de monto de Ana', obj: 'Comprobar las opciones del selector y sus destinos.',
    entrada: "'PRUEBA_M1'", esp: "Título 'Monto recibido (USD)'; 0.00 → P07_ZERO; 35.00 → P07_VALID; Cancelar → P07",
    esperado: { titulo: 'Monto recibido (USD)', opciones: { '0.00': 'P07_ZERO', '35.00': 'P07_VALID', Cancelar: 'P07' } },
    ejecutar: (h) => { const m = h.buscar(h.u.amtModal('PRUEBA_M1'), 'Selector de monto'); return { titulo: h.texto(m, 'Título selector'), opciones: h.botones(m) }; } },
  { tipo: 'Positivo', nombre: 'Selector de monto de Carla', obj: 'Comprobar precio y destinos del selector de Carla Torres.',
    entrada: "'PRUEBA_M2', 20, true", esp: "Paciente 'Carla Torres'; 0.00 → P07_CARLA_ZERO; 20.00 → P07_CARLA_VALID; Cancelar → P07_CARLA",
    esperado: { paciente: 'Carla Torres', opciones: { '0.00': 'P07_CARLA_ZERO', '20.00': 'P07_CARLA_VALID', Cancelar: 'P07_CARLA' } },
    ejecutar: (h) => { const p = h.u.amtModal('PRUEBA_M2', 20, true); return { paciente: h.campo(p, 'Paciente').contenido, opciones: h.botones(h.buscar(p, 'Selector de monto')) }; } },
  { tipo: 'Combinación', nombre: 'Servicio coherente con la pantalla de cobro', obj: 'Comprobar que el selector de Carla muestra el mismo servicio que su pantalla de cobro (P07_CARLA).',
    entrada: "'P07_CARLA_AMOUNT_PRUEBA', 20, true y la pantalla P07_CARLA", esp: 'El servicio coincide en ambas pantallas', esperado: { coinciden: true },
    ejecutar: (h) => { const enSelector = h.campo(h.u.amtModal('P07_CARLA_AMOUNT_PRUEBA', 20, true), 'Servicio').contenido; const enCobro = h.campo(h.u.PAGES.P07_CARLA, 'Servicio').contenido; return { enSelector, enCobro, coinciden: enSelector === enCobro }; } },
]);

const exito = (h, key) => { const p = h.u.PAGES[key]; return { titulo: h.texto(p, 'Título'), detalle: h.texto(p, 'Detalle'), botones: h.botones(p) }; };
unidad('PU-19', 'paymentSuccess', [
  { tipo: 'Positivo', nombre: 'Confirmación con valores por defecto', obj: 'Comprobar el detalle del pago y los destinos de la confirmación.',
    entrada: "'PRUEBA_S1'", esp: "'¡Pago registrado!'; 'Ana Morales · Limpieza dental · $35.00 en efectivo'; historial → PATIENT_PAID; inicio → P02_ANA_PAID",
    esperado: { titulo: '¡Pago registrado!', detalle: 'Ana Morales · Limpieza dental · $35.00 en efectivo', botones: { 'Ver pago en historial': 'PATIENT_PAID', 'Volver al inicio': 'P02_ANA_PAID' } },
    ejecutar: (h) => { h.u.paymentSuccess('PRUEBA_S1'); return exito(h, 'PRUEBA_S1'); },
    obs: 'La función no devuelve el marco (return ausente); la prueba lo obtiene desde PAGES.' },
  { tipo: 'Combinación', nombre: 'Confirmación de Carla', obj: 'Comprobar que la clave P07_CARLA_SUCCESS hace volver al inicio general.',
    entrada: "'P07_CARLA_SUCCESS', 'Carla Torres', 'Control general', 20, 'P02'", esp: "'Carla Torres · Control general · $20.00 en efectivo'; ambos botones → P02",
    esperado: { detalle: 'Carla Torres · Control general · $20.00 en efectivo', botones: { 'Ver pago en historial': 'P02', 'Volver al inicio': 'P02' } },
    ejecutar: (h) => { h.u.paymentSuccess('P07_CARLA_SUCCESS', 'Carla Torres', 'Control general', 20, 'P02'); return exito(h, 'P07_CARLA_SUCCESS'); } },
  { tipo: 'Límite', nombre: 'Formato de importe con decimales', obj: 'Comprobar que el importe siempre se muestra con dos decimales.',
    entrada: "'PRUEBA_S3', 'Ana Morales', 'Consulta', 12.5", esp: "Detalle termina en '$12.50 en efectivo'", esperado: { detalle: 'Ana Morales · Consulta · $12.50 en efectivo' },
    ejecutar: (h) => { h.u.paymentSuccess('PRUEBA_S3', 'Ana Morales', 'Consulta', 12.5); return exito(h, 'PRUEBA_S3'); } },
]);

const servicio = (h, p) => {
  const precio = h.campo(p, 'Precio USD *');
  return { titulo: h.texto(p, 'Título pantalla'), nombre: h.campo(p, 'Nombre *').contenido, precio: precio.contenido, precioInvalido: precio.invalido, enlacePrecio: precio.destino,
    ayuda: h.texto(p, 'Mensaje campo'), mensaje: h.texto(p, 'Mensaje'), guardar: h.botones(p)['Guardar servicio'] };
};
unidad('PU-20', 'serviceForm', [
  { tipo: 'Positivo', nombre: 'Nuevo servicio', obj: 'Comprobar el formulario de alta de servicio.',
    entrada: "'PRUEBA_SV1'", esp: "Título 'Nuevo servicio'; Fluorización; precio '0.00' → SERVICE_PRICE_PICK; Guardar → SERVICE_INVALID",
    esperado: { titulo: 'Nuevo servicio', nombre: 'Fluorización', precio: '0.00', precioInvalido: false, enlacePrecio: 'SERVICE_PRICE_PICK', mensaje: null, guardar: 'SERVICE_INVALID' },
    ejecutar: (h) => servicio(h, h.u.serviceForm('PRUEBA_SV1')) },
  { tipo: 'Negativo', nombre: 'Precio cero rechazado', obj: 'Comprobar el error de precio igual a cero.',
    entrada: "'PRUEBA_SV2', 'invalid'", esp: "Precio en rojo; ayuda 'El precio debe ser mayor que cero.'; mensaje 'No se puede guardar un precio igual a cero.'",
    esperado: { precioInvalido: true, ayuda: 'El precio debe ser mayor que cero.', mensaje: 'No se puede guardar un precio igual a cero.', guardar: 'SERVICE_INVALID' },
    ejecutar: (h) => servicio(h, h.u.serviceForm('PRUEBA_SV2', 'invalid')) },
  { tipo: 'Positivo', nombre: 'Precio válido', obj: 'Comprobar que con precio válido se guarda en el catálogo.',
    entrada: "'PRUEBA_SV3', 'valid'", esp: "Precio '25.00'; Guardar → SERVICE_CATALOG_SAVED", esperado: { precio: '25.00', precioInvalido: false, guardar: 'SERVICE_CATALOG_SAVED' },
    ejecutar: (h) => servicio(h, h.u.serviceForm('PRUEBA_SV3', 'valid')) },
  { tipo: 'Positivo', nombre: 'Editar servicio', obj: 'Comprobar el modo de edición de un servicio existente.',
    entrada: "'PRUEBA_SV4', 'edit'", esp: "Título 'Editar servicio'; Limpieza dental; precio '35.00'; Guardar → P09",
    esperado: { titulo: 'Editar servicio', nombre: 'Limpieza dental', precio: '35.00', guardar: 'P09' },
    ejecutar: (h) => servicio(h, h.u.serviceForm('PRUEBA_SV4', 'edit')) },
  { tipo: 'Combinación', nombre: 'Navegación desde el precio en edición', obj: 'Comprobar que al tocar el precio de un servicio en edición se sigue editando el mismo servicio.',
    entrada: "'PRUEBA_SV5', 'edit' y la pantalla de destino del campo precio", esp: "El destino tiene título 'Editar servicio' y nombre 'Limpieza dental'",
    esperado: { tituloDestino: 'Editar servicio', nombreDestino: 'Limpieza dental' },
    ejecutar: (h) => { const destino = servicio(h, h.u.serviceForm('PRUEBA_SV5', 'edit')).enlacePrecio; const d = servicio(h, h.u.PAGES[destino]); return { destino, tituloDestino: d.titulo, nombreDestino: d.nombre }; } },
]);
