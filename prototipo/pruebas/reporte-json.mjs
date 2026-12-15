// Reporter de node:test: estado y duración de cada caso PU-xx-CP-yy en JSON.
export default async function* reporteJson(eventos) {
  const resultados = [];
  for await (const { type, data } of eventos) {
    if ((type === 'test:pass' || type === 'test:fail') && /^PU-\d\d-CP-\d\d /.test(data.name)) {
      resultados.push({
        id: data.name.split(' ')[0],
        estado: type === 'test:pass' ? 'Aprobado' : 'Fallido',
        ms: data.details.duration_ms,
        error: data.details.error ? String(data.details.error.cause?.message ?? data.details.error.message) : null,
      });
    }
  }
  yield JSON.stringify({ fecha: new Date().toISOString(), node: process.version, resultados }, null, 2);
}
