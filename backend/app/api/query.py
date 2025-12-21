import logging
from fastapi import APIRouter, Request
from weaviate.classes.query import Filter, Sort
from app.models.query_models import QueryWithFilter, QueryNoFilter, NaturalQuery
from app.api.llm_utils import query_ollama_llm_async, generate_response_from_context_async

router = APIRouter()
logger = logging.getLogger(__name__)

@router.post("/queryFilter")
def query_filter(request: Request, body: QueryWithFilter):
    docs = request.app.state.docs
    try:
        gen = docs.generate.near_text(
            query=body.Query,
            limit=5,
            grouped_task=body.GroupedTask,
            filters=Filter.by_property("string_project").equal(body.Filtro)
        )
        return {"response": gen.generative.text}
    except Exception as e:
        return {"error": str(e)}

@router.post("/query")
def query_no_filter(request: Request, body: QueryNoFilter):
    docs = request.app.state.docs
    try:
        gen = docs.generate.near_text(
            query=body.Query,
            limit=5,
            grouped_task=body.GroupedTask
        )
        return {"response": gen.generative.text}
    except Exception as e:
        return {"error": str(e)}
    
@router.get("/projectDuration")
def query_no_filter(request: Request):
    docs = request.app.state.docs
    try:
        response = docs.query.fetch_objects(
            sort=Sort.by_property(name="projectDuration", ascending=False),
            limit=5
        )
        lista = []
        for i, o in enumerate(response.objects, start=1):
            duration = o.properties["projectDuration"]
            lista.append(f"{i}. {duration}")
            
        return {"top_project_durations": lista}
    except Exception as e:
        return {"error": str(e)}

PROMPT_TEMPLATE = """
Eres un asistente que transforma preguntas en lenguaje natural en instrucciones estructuradas para un sistema de búsqueda semántica (vectorial).

Dada la siguiente pregunta del usuario, devuelve únicamente un objeto JSON con las siguientes claves:
- "query": una frase breve que se utilizará para la búsqueda semántica por similitud.
- "grouped_task": una tarea que el sistema debe realizar sobre los resultados encontrados (por ejemplo: resumir, listar nombres, etc.).
- "filter": el nombre exacto del proyecto mencionado, propietario o director del proyecto, Si NO se menciona ningún proyecto específico, usa null.

No incluyas explicaciones ni comentarios adicionales. Devuelve solo el JSON, correctamente formateado.

Ejemplo de entrada:
"¿Qué proyectos relacionados con salud pública ya fueron completados al 100%?"

Ejemplo de salida:
{{
  "query": "proyectos de salud pública porcentaje completado",
  "grouped_task": "Muestra una lista de los nombres de los proyectos completados relacionados con salud pública",
  "filter": "Salud Pública"
}}

Ejemplo sin filtro:
"¿Cuáles son los proyectos activos?"
{{
"query": "proyectos con porcentaje completado menor a 100%",
"grouped_task": "Lista todos los proyectos activos",
"filter": null
}}

Ahora procesa esta pregunta: "{user_input}"
"""


@router.post("/queryNatural")
async def query_from_natural(request: Request, body: NaturalQuery):
    """
    Process natural language queries using LLM parsing and Weaviate semantic search.

    Args:
        request: FastAPI request containing app state
        body: NaturalQuery model with user's question

    Returns:
        dict with response and parsed values, or error details
    """
    logger.info(f"Received natural language query: '{body.question}'")

    prompt = PROMPT_TEMPLATE.format(user_input=body.question)
    parsed = None

    try:
        # Step 1: Parse query with LLM
        logger.info("Step 1: Sending query to Ollama for parsing")
        parsed = await query_ollama_llm_async(prompt=prompt, model="llama32", timeout=30)
        logger.info(f"LLM parsed successfully: {parsed}")

        # Step 2: Query Weaviate (retrieve chunks without generation)
        docs = request.app.state.docs
        logger.info(f"Step 2: Querying Weaviate - query='{parsed['query']}', filter={parsed['filter']}")

        if parsed["filter"]:
            logger.info(f"Applying filter: string_project == '{parsed['filter']}'")
            response = docs.query.near_text(
                query=parsed["query"],
                limit=5,
                filters=Filter.by_property("string_project").equal(parsed["filter"])
            )
        else:
            logger.info("No filter applied - searching all projects")
            response = docs.query.near_text(
                query=parsed["query"],
                limit=5
            )

        logger.info(f"Weaviate query successful - retrieved {len(response.objects)} chunks")

        # Step 3: Extract properties from retrieved chunks
        chunks = []
        for obj in response.objects:
            chunks.append(obj.properties)

        logger.info(f"Step 3: Extracted {len(chunks)} document properties")

        # Step 4: Generate response using Ollama directly
        logger.info("Step 4: Generating response with Ollama")
        generated_text = await generate_response_from_context_async(
            context_chunks=chunks,
            grouped_task=parsed["grouped_task"],
            model="llama3.2",
            timeout=60
        )

        logger.info(f"Response generated successfully: {len(generated_text)} characters")

        return {"response": generated_text, "parsed": parsed}

    except TimeoutError as e:
        logger.error(f"Timeout error: {e}")
        return {"error": f"Request timeout: {str(e)}", "parsed": parsed}

    except ValueError as e:
        logger.error(f"Validation error: {e}")
        return {"error": f"Invalid LLM response: {str(e)}", "parsed": parsed}

    except RuntimeError as e:
        logger.error(f"Runtime error: {e}")
        return {"error": f"LLM service error: {str(e)}", "parsed": parsed}

    except Exception as e:
        logger.error(f"Unexpected error in query_from_natural: {type(e).__name__}: {e}", exc_info=True)
        return {"error": f"Unexpected error: {str(e)}", "parsed": parsed}
