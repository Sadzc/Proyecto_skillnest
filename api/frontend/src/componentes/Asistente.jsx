import { useRef, useState } from "react";
import { consultar } from "../api/cliente";
import MensajeChat from "./MensajeChat";

const PLACEHOLDER = "Ej: ¿Qué significa la columna route_id?";

export default function Asistente() {
  const [mensajes, setMensajes] = useState([]);
  const [pregunta, setPregunta] = useState("");
  const [cargando, setCargando] = useState(false);
  const listaRef = useRef(null);

  function scrollAbajo() {
    requestAnimationFrame(() => {
      listaRef.current?.scrollTo({ top: listaRef.current.scrollHeight, behavior: "smooth" });
    });
  }

  async function enviar(e) {
    e.preventDefault();
    const texto = pregunta.trim();
    if (!texto || cargando) return;

    const nuevos = [...mensajes, { rol: "usuario", texto }];
    setMensajes(nuevos);
    setPregunta("");
    setCargando(true);
    scrollAbajo();

    try {
      const resp = await consultar(texto);
      setMensajes([
        ...nuevos,
        { rol: "asistente", texto: resp.respuesta, fuentes: resp.fuentes },
      ]);
    } catch (err) {
      setMensajes([
        ...nuevos,
        { rol: "error", texto: err.mensaje ?? err.message ?? "Error desconocido" },
      ]);
    } finally {
      setCargando(false);
      scrollAbajo();
    }
  }

  return (
    <section className="asistente">
      <div className="asistente__mensajes" ref={listaRef}>
        {mensajes.length === 0 && (
          <p className="asistente__vacio">
            Pregunta sobre la documentacion del Data Warehouse.
            <br />
            <small>Consulta tablas, columnas, relaciones o cobertura.</small>
          </p>
        )}
        {mensajes.map((m, i) => (
          <MensajeChat key={i} rol={m.rol} texto={m.texto} fuentes={m.fuentes} />
        ))}
        {cargando && (
          <div className="mensaje mensaje--asistente">
            <div className="mensaje__burbuja mensaje__burbuja--cargando">
              <span className="dot-pulse" />
            </div>
          </div>
        )}
      </div>

      <form className="asistente__form" onSubmit={enviar}>
        <input
          className="asistente__input"
          type="text"
          value={pregunta}
          onChange={(e) => setPregunta(e.target.value)}
          placeholder={PLACEHOLDER}
          disabled={cargando}
          maxLength={500}
          autoFocus
        />
        <button className="asistente__boton" type="submit" disabled={cargando || !pregunta.trim()}>
          Enviar
        </button>
      </form>
    </section>
  );
}
