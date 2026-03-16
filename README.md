# LLM Service

FastAPI wrapper service for Ollama-based text generation with model management and health monitoring.

## Overview

The LLM Service provides a REST API wrapper around Ollama for text generation. It handles model management, configurable generation parameters, and provides health monitoring capabilities for the underlying Ollama instance.

## Technology Stack

- **Python**: 3.11
- **Framework**: FastAPI 0.115.12
- **Server**: Uvicorn 0.34.0
- **Validation**: Pydantic 2.11.1
- **LLM Client**: Ollama 0.4.7

## API Endpoints

### Health Checks
```
GET /health                    - Basic health check
GET /api/v1/llm/health        - Detailed health check with Ollama URL
```

### Model Management
```
GET /api/v1/llm/models        - List available Ollama models
```

### Text Generation
```
POST /api/v1/llm/generate     - Generate text with system/user prompts
```

## Request/Response Examples

### List Models
```bash
GET /api/v1/llm/models
```

Response:
```json
{
  "models": [
    {
      "name": "llama3.2:latest",
      "model": "llama3.2:latest",
      "size": 2019393189,
      "digest": "sha256:...",
      "details": {
        "parent_model": "",
        "format": "gguf",
        "family": "llama",
        "families": ["llama"],
        "parameter_size": "3.2B",
        "quantization_level": "Q4_0"
      }
    }
  ]
}
```

### Generate Text
```bash
POST /api/v1/llm/generate
```

Request:
```json
{
  "model": "llama3.2",
  "temperature": 0.2,
  "maxTokens": 1000,
  "systemPrompt": "You are an expert at analyzing club event insights and creating concise summaries.",
  "userPrompt": "Club ID: WhiteHatSociety\nEvent IDs: WH27, WH28\n\nSummarize the following insights...",
  "metadata": {
    "clubId": "WhiteHatSociety",
    "eventIds": ["WH27", "WH28"]
  }
}
```

Response:
```json
{
  "text": "The security workshop had excellent attendance with engaging interactive demonstrations. Future sessions should include more advanced topics to meet participant expectations.",
  "model": "llama3.2",
  "temperature": 0.2,
  "generatedAt": "2026-03-16T10:00:00Z",
  "metadata": {
    "clubId": "WhiteHatSociety",
    "eventIds": ["WH27", "WH28"]
  }
}
```

## Environment Variables

### Ollama Configuration
- `OLLAMA_BASE_URL` - Ollama server URL (default: `http://localhost:11434`)

## Request Parameters

### Generate Request
- `model` (required) - Ollama model name (e.g., "llama3.2")
- `temperature` (required) - Generation temperature (0.0-2.0)
- `maxTokens` (optional) - Maximum tokens to generate
- `systemPrompt` (optional) - System message for context
- `userPrompt` (required) - User message/prompt
- `metadata` (optional) - Additional metadata to include in response

## Ollama Integration

The service integrates with Ollama using the official Python client:
- Converts FastAPI requests to Ollama chat format
- Handles system and user messages
- Manages generation parameters (temperature, max tokens)
- Provides error handling and status code mapping

### Message Format
```python
messages = [
    {"role": "system", "content": "System prompt here"},
    {"role": "user", "content": "User prompt here"}
]
```

## Development

### Prerequisites
1. **Install Ollama**: Follow [Ollama installation guide](https://ollama.ai/download)
2. **Pull Models**: `ollama pull llama3.2` (or your preferred model)
3. **Start Ollama**: `ollama serve` (usually runs on port 11434)

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Run Locally
```bash
# Ensure Ollama is running
ollama serve

# Set environment variables (optional)
export OLLAMA_BASE_URL="http://localhost:11434"

# Start the service
uvicorn app.main:app --host 0.0.0.0 --port 8086 --reload
```

### Docker
```bash
# Build
docker build -t llm-service .

# Run (requires Ollama accessible from container)
docker run -p 8086:8086 \
  -e OLLAMA_BASE_URL="http://host.docker.internal:11434" \
  llm-service
```

## API Documentation

- **Swagger UI**: http://localhost:8086/docs
- **OpenAPI JSON**: http://localhost:8086/openapi.json

## Health Checks

### Basic Health Check
```bash
curl http://localhost:8086/health
```

Response:
```json
{
  "status": "ok",
  "service": "llm",
  "ollamaBaseUrl": "http://localhost:11434"
}
```

### Detailed Health Check
```bash
curl http://localhost:8086/api/v1/llm/health
```

## Error Handling

The service provides detailed error handling:

### Status Codes
- `200` - Success
- `400` - Bad Request (validation errors)
- `502` - Bad Gateway (Ollama communication errors)
- `503` - Service Unavailable (model not found, Ollama unavailable)

### Common Errors
- **Model Not Found**: Returns 503 when requested model isn't available
- **Empty Response**: Returns 502 when Ollama returns empty text
- **Connection Error**: Returns 502 when Ollama is unreachable
- **Validation Error**: Returns 400 for invalid parameters

## Model Management

### Available Models
Check available models before making generation requests:
```bash
curl http://localhost:8086/api/v1/llm/models
```

### Adding Models
Use Ollama CLI to add models:
```bash
# Pull a model
ollama pull llama3.2

# List local models
ollama list
```

## Performance Considerations

- **Model Loading**: First request to a model may be slower due to loading
- **Memory Usage**: Large models require significant RAM
- **Concurrent Requests**: Ollama handles concurrent requests but may queue them
- **Temperature**: Lower values (0.1-0.3) for consistent summaries, higher (0.7-1.0) for creative text

## Integration Notes

This service is designed to work with:
- **Querying LLM Service**: Receives generation requests with structured prompts
- **Manage Insights Service**: Indirectly via querying-llm for summary generation
- **Any service**: Can be used directly for general text generation tasks