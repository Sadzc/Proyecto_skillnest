/** Cliente HTTP para la API del asistente DWH. */

const BASE = "/api";

export class ErrorApi extends Error {
  constructor(codigo, mensaje, status) {
    super(mensaje);
    this.name = "ErrorApi";
    this.codigo = codigo;
    this.status = status;
  }
}

async function pedir(ruta, opciones = {}) {
  const url = `${BASE}${ruta}`;
  const resp = await fetch(url, {
    signal: AbortSignal.timeout(180_000),
    ...opciones,
  });

  if (!resp.ok) {
    let cuerpo;
    try {
      cuerpo = await resp.json();
    } catch {
      throw new ErrorApi("error_red", `HTTP ${resp.status}`, resp.status);
    }
    throw new ErrorApi(
      cuerpo.codigo ?? "error_desconocido",
      cuerpo.mensaje ?? resp.statusText,
      resp.status,
    );
  }
  return resp.json();
}

/** GET /salud */
export function salud() {
  return pedir("/salud");
}

/** POST /consultas */
export function consultar(pregunta) {
  return pedir("/consultas", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ pregunta }),
  });
}

/** GET /modelos/:nombre/cobertura */
export function cobertura(nombre) {
  return pedir(`/modelos/${encodeURIComponent(nombre)}/cobertura`);
}
