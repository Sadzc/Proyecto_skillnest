from pydantic import BaseModel, ConfigDict, Field


class Consulta(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    pregunta: str = Field(
        min_length=3,
        max_length=500,
        description="Pregunta del usuario sobre la documentación del data warehouse, "
                    "en lenguaje natural, entre 3 y 500 caracteres.",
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
    columnas_documentadas: int = Field(description="Columnas del modelo que tienen descripción.")
    columnas_totales: int = Field(description="Total de columnas del modelo.")
    porcentaje: float = Field(description="Porcentaje de columnas documentadas (0 a 100).")
    mensaje: str = Field(description="Resumen legible del resultado.")


class CampoInvalido(BaseModel):
    campo: str = Field(description="Campo que no cumple la regla.")
    problema: str = Field(description="Qué regla incumple.")


class ErrorRespuesta(BaseModel):
    codigo: str = Field(description="Código estable del error.")
    mensaje: str = Field(description="Explicación legible del error.")
    campos: list[CampoInvalido] | None = Field(
        default=None, description="Detalle por campo, si aplica."
    )