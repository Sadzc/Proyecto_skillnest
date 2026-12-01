import sys

import httpx2

from casos import CASOS, ejecutar_caso

# Tope por petición = RNF-01 (respuesta en menos de 90 s): una consulta más lenta cuenta como fallida.
TIMEOUT = 90


def main(base_url):
    # Comprobación de salud previa antes de ejecutar todos los casos
    with httpx2.Client(base_url=base_url, timeout=5) as chk:
        res = chk.get("/salud")
        if res.status_code != 200:
            print(f"El servicio respondió con estado {res.status_code} en /salud.")
            return False
    cumplidos = 0
    with httpx2.Client(base_url=base_url, timeout=TIMEOUT) as cliente:
        for caso in CASOS:
            try:
                ok, estado, _ = ejecutar_caso(cliente, caso)
            except httpx2.TransportError as e:  # timeout, conexión cortada, etc.
                ok, estado = False, f"sin respuesta ({type(e).__name__})"
            veredicto = "PASA " if ok else "FALLA"
            print(
                f"{veredicto} {caso['id']} {caso['metodo']} "
                f"{caso['ruta']} -> esperado {caso['estado']}, "
                f"obtenido {estado}"
            )
            cumplidos += 1 if ok else 0
    print(f"\n{cumplidos} de {len(CASOS)} casos cumplidos")
    return cumplidos == len(CASOS)


if __name__ == "__main__":
    base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
    try:
        resultado = main(base)
    except httpx2.ConnectError:
        sys.exit(f"No se pudo conectar a {base}. Arranca el servicio.")
    except httpx2.TimeoutException:
        sys.exit(f"{base} no respondio a tiempo en /salud. Espera a que el servidor termine de arrancar.")