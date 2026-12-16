# Imagen reproducible de ai-service (parte CPU): FastAPI de Modelo R, RAG con ONNX Runtime, evaluadores y pruebas.
# No incluye XiYanSQL + QLoRA (necesita GPU NVIDIA; ver requirements/inference-lock.txt y docs/REPRODUCIR_EVALUACION.md).
#
# Construir desde la raíz del repositorio (el contexto incluye eval/, prisma/ y el benchmark de 350):
#   docker build -f ai-service/Dockerfile -t polleria-ai-service:v1 .
# Pruebas sin red ni base de datos (comando por defecto):
#   docker run --rm polleria-ai-service:v1
# Recalcular las salidas publicadas a partir de los resultados locales (montados en solo lectura):
#   docker run --rm -v "$PWD/eval/sql/results:/repo/eval/sql/results" polleria-ai-service:v1 \
#     python scripts/eval/exportar_modelo_r_por_caso.py --verificar
FROM python:3.11.9-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONHASHSEED=0 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1 \
    TZ=America/Lima

WORKDIR /repo/ai-service

# Dependencias exactas primero, para aprovechar la caché de capas.
COPY ai-service/requirements/ai-service-lock.txt requirements/ai-service-lock.txt
RUN python -m pip install -r requirements/ai-service-lock.txt

COPY ai-service/ /repo/ai-service/
COPY eval/ /repo/eval/
COPY prisma/schema.prisma /repo/prisma/schema.prisma
COPY test/agents/text-to-sql/benchmark_cases_350.json /repo/test/agents/text-to-sql/benchmark_cases_350.json
RUN python -m pip install --no-deps -e . \
 && useradd --create-home --uid 10001 evaluador \
 && chown -R evaluador /repo
USER evaluador

CMD ["python", "-m", "pytest", "tests", "-q", "-p", "no:cacheprovider"]
