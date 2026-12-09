import EstadoServicio from "./EstadoServicio";
import ToggleTema from "./ToggleTema";

export default function Encabezado({ tema, onAlternarTema }) {
  return (
    <header className="encabezado">
      <div className="encabezado__contenido">
        <h1 className="encabezado__titulo">
          <span className="encabezado__icono">&#x1F4CA;</span>
          Asistente DWH
        </h1>
        <div className="encabezado__acciones">
          <EstadoServicio />
          <ToggleTema tema={tema} onAlternar={onAlternarTema} />
        </div>
      </div>
    </header>
  );
}
