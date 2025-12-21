import json
import logging
import asyncio
from typing import Optional
import ollama

logger = logging.getLogger(__name__)


async def query_ollama_llm_async(prompt: str, model: str = "llama32", timeout: int = 30) -> dict:
    """
    Query Ollama LLM asynchronously with timeout and validation.

    Args:
        prompt: The prompt to send to the LLM
        model: The Ollama model to use (default: llama3.2)
        timeout: Timeout in seconds (default: 30)

    Returns:
        dict with keys: query, grouped_task, filter (optional)

    Raises:
        TimeoutError: If Ollama takes longer than timeout
        ValueError: If LLM returns invalid JSON or missing required fields
        RuntimeError: If Ollama request fails
    """
    logger.info(f"Querying Ollama model '{model}' with prompt length: {len(prompt)}")

    try:
        # Run Ollama in thread pool with timeout
        response = await asyncio.wait_for(
            asyncio.to_thread(ollama.generate, model=model, prompt=prompt),
            timeout=timeout
        )

        logger.debug(f"Ollama raw response: {response['response'][:200]}...")

        # Parse JSON response
        try:
            parsed = json.loads(response["response"])
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error: {e}. Response: {response['response']}")
            raise ValueError(f"LLM returned invalid JSON: {e}")

        # Validate required fields
        required_fields = ["query", "grouped_task"]
        for field in required_fields:
            if field not in parsed:
                logger.error(f"Missing required field '{field}' in parsed response: {parsed}")
                raise ValueError(f"Missing required field: {field}")

        # Ensure filter exists (can be null)
        if "filter" not in parsed:
            parsed["filter"] = None

        logger.info(f"Successfully parsed: query='{parsed['query']}', filter={parsed['filter']}")
        return parsed

    except asyncio.TimeoutError:
        logger.error(f"Ollama request timed out after {timeout} seconds")
        raise TimeoutError(f"Ollama request timed out after {timeout} seconds")
    except ValueError:
        raise  # Re-raise validation errors
    except Exception as e:
        logger.error(f"Ollama request failed: {type(e).__name__}: {e}")
        raise RuntimeError(f"Ollama request failed: {e}")


def query_ollama_llm(prompt: str, model: str = "llama32", timeout: int = 30) -> dict:
    """Synchronous wrapper for backward compatibility."""
    return asyncio.run(query_ollama_llm_async(prompt, model, timeout))


async def generate_response_from_context_async(
    context_chunks: list[dict],
    grouped_task: str,
    model: str = "llama3.2",
    timeout: int = 60
) -> str:
    """
    Generate a response using Ollama based on retrieved context chunks.

    Args:
        context_chunks: List of document chunks (dicts with properties)
        grouped_task: The task to perform on the context
        model: Ollama model to use for generation (default: llama3.2)
        timeout: Timeout in seconds (default: 60)

    Returns:
        Generated text response

    Raises:
        TimeoutError: If generation exceeds timeout
        RuntimeError: If Ollama request fails
    """
    logger.info(f"Generating response from {len(context_chunks)} chunks using model '{model}'")

    # Build context from chunks
    context_parts = []
    for i, chunk in enumerate(context_chunks, 1):
        chunk_text = f"Documento {i}:\n"
        for key, value in chunk.items():
            chunk_text += f"  {key}: {value}\n"
        context_parts.append(chunk_text)

    context = "\n".join(context_parts)

    # Create prompt for generation
    prompt = f"""Basándote en los siguientes documentos encontrados, {grouped_task}

Documentos:
{context}

Respuesta:"""

    logger.debug(f"Generation prompt length: {len(prompt)} characters")

    try:
        # Call Ollama for generation
        response = await asyncio.wait_for(
            asyncio.to_thread(ollama.generate, model=model, prompt=prompt),
            timeout=timeout
        )

        generated_text = response["response"].strip()
        logger.info(f"Successfully generated response: {len(generated_text)} characters")

        return generated_text

    except asyncio.TimeoutError:
        logger.error(f"Generation timed out after {timeout} seconds")
        raise TimeoutError(f"Response generation timed out after {timeout} seconds")
    except Exception as e:
        logger.error(f"Generation failed: {type(e).__name__}: {e}")
        raise RuntimeError(f"Failed to generate response: {e}")

