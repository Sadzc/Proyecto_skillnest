import { useEffect, useState } from "react";
import Encabezado from "./componentes/Encabezado";
import Asistente from "./componentes/Asistente";

export default function App() {
  const [tema, setTema] = useState(() => {
    return localStorage.getItem("tema") || "oscuro";
  });

  useEffect(() => {
    document.documentElement.setAttribute("data-tema", tema);
    localStorage.setItem("tema", tema);
  }, [tema]);

  function alternarTema() {
    setTema((prev) => (prev === "oscuro" ? "claro" : "oscuro"));
  }

  return (
    <>
      <Encabezado tema={tema} onAlternarTema={alternarTema} />
      <main className="contenido">
        <Asistente />
      </main>
    </>
  );
}
