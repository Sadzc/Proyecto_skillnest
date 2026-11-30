from pydantic import BaseModel, Field


class Consulta(BaseModel):
    pregunta: str = Field(
        description="Pregunta del usuario sobre la documentación del data warehouse, en lenguaje natural.",
        examples=["¿Qué significa la columna route_id?"],
    )


class Respuesta(BaseModel):
    respuesta: str = Field(description="Texto de la respuesta, con citas [N] a sus fuentes.")
    fuentes: list[str] = Field(
        description="Documentos citados en la respuesta (por ejemplo 'schema.yml > dim_routes.route_id'); vacía si no cita ninguno."
    )
    trace_id: str = Field(description="Identificador de la consulta, para buscarla en rag_logs.jsonl.")


class Cobertura(BaseModel):
    modelo: str = Field(description="Nombre del modelo dbt consultado.")
    encontrado: bool = Field(description="True si el modelo existe en la documentación del data warehouse.")
    columnas_documentadas: int | None = Field(
        description="Columnas del modelo que tienen descripción; null si el modelo no existe."
    )
    columnas_totales: int | None = Field(description="Total de columnas del modelo; null si el modelo no existe.")
    porcentaje: float | None = Field(
        description="Porcentaje de columnas documentadas (0 a 100); null si el modelo no existe."
    )
    mensaje: str = Field(description="Resumen legible del resultado.")