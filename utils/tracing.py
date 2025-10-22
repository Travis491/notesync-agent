"""Arize tracing instrumentation for NoteSync Agent."""
import os
from utils.logger import get_logger

logger = get_logger('tracing')

def setup_arize_tracing(space_id=None, api_key=None, project_name=None):
    """
    Set up Arize tracing for OpenAI calls.
    
    Args:
        space_id: Arize space ID (required)
        api_key: Arize API key (required)
        project_name: Project name in Arize (defaults to 'notesync-agent')
    
    Returns:
        tracer_provider if successful, None otherwise
    """
    # Check if required credentials are provided
    if not space_id or not api_key:
        logger.warning("Arize tracing not configured - ARIZE_SPACE_ID and ARIZE_API_KEY required")
        logger.warning("Skipping Arize instrumentation. Set credentials to enable tracing.")
        return None
    
    try:
        # Import Arize dependencies
        from arize.otel import register
        from openinference.instrumentation.openai import OpenAIInstrumentor
        
        # Setup OpenTelemetry via Arize
        logger.info("Initializing Arize tracing...")
        tracer_provider = register(
            space_id=space_id,
            api_key=api_key,
            project_name=project_name or 'notesync-agent',
        )
        
        # Instrument OpenAI
        OpenAIInstrumentor().instrument(tracer_provider=tracer_provider)
        
        logger.info(f"✓ Arize tracing enabled for project: {project_name or 'notesync-agent'}")
        logger.info("  OpenAI calls will be traced and sent to Arize")
        
        return tracer_provider
        
    except ImportError as e:
        logger.warning(f"Arize tracing packages not installed: {str(e)}")
        logger.warning("Run: pip install arize-otel openinference-instrumentation-openai opentelemetry-exporter-otlp")
        return None
    except Exception as e:
        logger.error(f"Failed to setup Arize tracing: {str(e)}")
        return None

