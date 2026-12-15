// Consultas sobre los nodos que crea el figma simulado.
export function ayudas({ u, figma, avisos }) {
  const inicial = { enlaces: u.LINKS.length, pantallas: u.seq, claves: Object.keys(u.PAGES).length,
    paginas: Object.fromEntries(Object.entries(u.PAGES).map(([k, v]) => [k, v.id])) };
  const padre = () => figma.createFrame();
  const nodos = (r) => [r, ...r.children.flatMap(nodos)];
  const buscar = (r, nombre, tipo) => nodos(r).find((n) => n.name === nombre && (!tipo || n.type === tipo)) ?? null;
  const texto = (r, nombre) => buscar(r, nombre, 'TEXT')?.characters ?? null;
  // Nombre de la constante C cuyo color coincide con el relleno; null si no hay pintura definida.
  const color = (pinturas) => {
    if (pinturas === undefined) return null;
    if (!pinturas.length) return 'transparente';
    const c = pinturas[0].color;
    return Object.keys(u.C).find((k) => { const r = u.rgb(u.C[k]); return r.r === c.r && r.g === c.g && r.b === c.b; }) ?? 'otro';
  };
  const destino = (n) => (n ? u.LINKS.findLast((l) => l.node === n)?.key ?? null : null);
  const botones = (r) => Object.fromEntries(nodos(r)
    .filter((n) => n.type === 'FRAME' && n.name?.startsWith('Botón · '))
    .map((n) => [n.name.slice('Botón · '.length), destino(n)]));
  const campo = (r, etiqueta) => {
    const caja = buscar(r, 'Campo editable · ' + etiqueta);
    if (!caja) return null;
    const contenido = buscar(caja, 'Contenido · ' + etiqueta, 'TEXT');
    return { contenido: contenido.characters, colorContenido: color(contenido.fills), invalido: color(caja.fills) === 'redbg', destino: destino(caja) };
  };
  const intentar = (f) => {
    try { return { lanzaError: false, ...f() }; } catch (e) { return { lanzaError: true, error: e.name + ': ' + e.message }; }
  };
  return { u, figma, avisos, inicial, padre, nodos, buscar, texto, color, destino, botones, campo, intentar };
}
