/**
 * Burbuja de mensaje en el chat del asistente.
 * rol: "usuario" | "asistente" | "error"
 */
export default function MensajeChat({ rol, texto, fuentes }) {
  return (
    <div className={`mensaje mensaje--${rol}`}>
      <div className="mensaje__burbuja">
        <p className="mensaje__texto">{texto}</p>

        {fuentes && fuentes.length > 0 && (
          <details className="mensaje__fuentes">
            <summary>Fuentes ({fuentes.length})</summary>
            <ul>
              {fuentes.map((f, i) => (
                <li key={i}>{f}</li>
              ))}
            </ul>
          </details>
        )}
      </div>
    </div>
  );
}
