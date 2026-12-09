import { useEffect, useState } from "react";
import { salud } from "../api/cliente";

const INTERVALO_MS = 15_000;

/**
 * Pastilla que muestra si la API responde.
 * Consulta /salud cada 15 s.
 */
export default function EstadoServicio() {
  const [estado, setEstado] = useState("cargando");

  useEffect(() => {
    let activo = true;

    async function consultar() {
      try {
        const datos = await salud();
        if (activo) setEstado(datos.modelo === "configurado" ? "ok" : "sin_clave");
      } catch {
        if (activo) setEstado("error");
      }
    }

    consultar();
    const id = setInterval(consultar, INTERVALO_MS);
    return () => {
      activo = false;
      clearInterval(id);
    };
  }, []);

  const colores = {
    ok: "var(--color-exito)",
    sin_clave: "var(--color-alerta)",
    error: "var(--color-error)",
    cargando: "var(--color-texto-suave)",
  };

  const textos = {
    ok: "API conectada",
    sin_clave: "Sin clave API",
    error: "API no disponible",
    cargando: "Verificando...",
  };

  return (
    <span
      className="estado-servicio"
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: "0.4rem",
        fontSize: "0.8rem",
        color: colores[estado],
      }}
    >
      <span
        style={{
          width: 8,
          height: 8,
          borderRadius: "50%",
          background: colores[estado],
        }}
      />
      {textos[estado]}
    </span>
  );
}
