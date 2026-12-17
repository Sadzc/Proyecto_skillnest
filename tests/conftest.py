import pytest


@pytest.fixture(autouse=True)
def consultas_fuera_del_repo(tmp_path, monkeypatch):
    """Las pruebas no escriben en logs/consultas.jsonl del proyecto."""
    monkeypatch.setenv("RUTA_CONSULTAS", str(tmp_path / "consultas.jsonl"))
