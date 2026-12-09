/**
 * Switch sol/luna para alternar entre modo oscuro y claro.
 * Se ubica en el header, esquina derecha.
 */
export default function ToggleTema({ tema, onAlternar }) {
  const esOscuro = tema === "oscuro";

  return (
    <div className="toggle-tema" onClick={onAlternar} title={esOscuro ? "Cambiar a modo claro" : "Cambiar a modo oscuro"}>
      <span className="toggle-tema__icono">{esOscuro ? "🌙" : "☀️"}</span>
      <button
        className="toggle-tema__pista"
        type="button"
        role="switch"
        aria-checked={!esOscuro}
        aria-label="Alternar tema"
      >
        <span className="toggle-tema__bola" />
      </button>
    </div>
  );
}
