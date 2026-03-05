# PromptShrink

**Semantic Compression Engine for LLM Prompts**

PromptShrink is a production-ready application that compresses LLM prompts while preserving semantic meaning, reducing token usage and costs by up to 80%.

## Features

- **Multi-Provider Support**: OpenAI, Anthropic, Google Gemini, Groq, and Local (Ollama)
- **Semantic Preservation**: Validates compressed output maintains original meaning (>85% similarity)
- **Content-Aware Compression**: Detects content type (code, logs, prose, etc.) and applies specialized compression strategies
- **Real-time Metrics**: Live token counting, cost estimation, and savings calculation
- **Security-First**: No API key storage, rate limiting, CORS protection, input sanitization
- **Docker-Ready**: Full containerization with docker-compose
- **Comprehensive Testing**: 414+ passing tests including property-based tests

## Quick Start

### Prerequisites

- Docker and Docker Compose
- (Optional) Node.js 18+ and Python 3.11+ for local development

### Using Docker (Recommended)

```bash
# Clone the repository
git clone https://github.com/Ashfaqzaheer/promptshrink.git
cd promptshrink

# Start the application
docker-compose up --build

# Access the application
# Frontend: http://localhost:3000
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

### Local Development

#### Backend Setup

```bash
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the backend
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

#### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Run the development server
npm run dev
```

## Usage

1. **Select Provider**: Choose from OpenAI, Anthropic, Gemini, Groq, or Local (Ollama)
2. **Choose Model**: Select the specific model for your provider
3. **Enter API Key**: Provide your API key (not stored, used only for the request)
4. **Input Text**: Paste the text you want to compress
5. **Set Compression Level**: Choose light, balanced, or aggressive compression
6. **Compress**: Click the compress button and view results

## Architecture

### Backend (Python/FastAPI)

- **API Layer**: RESTful endpoints with OpenAPI documentation
- **Compression Engine**: Orchestrates the compression workflow
- **Provider Adapters**: Unified interface for multiple LLM providers
- **Validation Engine**: Semantic similarity validation
- **Token Engine**: Token counting and cost calculation
- **Skill Registry**: Content-type-specific compression strategies
- **Security Middleware**: Rate limiting, CORS, input sanitization

### Frontend (TypeScript/Next.js)

- **React Components**: Modular UI components with TypeScript
- **Monaco Editor**: Syntax-highlighted diff viewer
- **Real-time Updates**: Live token counting and cost estimation
- **Responsive Design**: Mobile-friendly interface

## Security Features

- **No Data Persistence**: Input text and API keys are never stored
- **Rate Limiting**: 60 requests/minute, 1000 requests/hour per IP
- **CORS Protection**: Restricted origins and methods
- **Input Sanitization**: Prevents injection attacks
- **Security Headers**: HSTS, X-Frame-Options, X-Content-Type-Options
- **Request Size Limits**: 10MB maximum request size
- **Structured Logging**: No sensitive data in logs

## Testing

### Run All Tests

```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test
```

### Production Readiness Verification

```bash
# Comprehensive production readiness check
./verify_production_ready.sh
```

## API Documentation

Once the backend is running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Main Endpoints

- `POST /compress` - Compress text with semantic preservation
- `GET /health` - Health check endpoint
- `POST /validate-connection` - Validate provider connection

## Configuration

### Environment Variables

Create a `.env` file in the root directory (see `.env.example`):

```env
# Backend
BACKEND_PORT=8000
LOG_LEVEL=INFO
OLLAMA_BASE_URL=http://host.docker.internal:11434

# Frontend
FRONTEND_PORT=3000
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### Pricing Configuration

Model pricing is configured in `backend/config/pricing.json`. The configuration supports hot-reload, so changes take effect immediately without restarting the service.

### Compression Skills

Content-type-specific compression strategies are defined in `backend/skills/`. You can add custom skills by:

1. Creating a new `.md` file in `backend/skills/`
2. Adding the skill to `backend/skills-registry.yaml`
3. The skill will be automatically loaded (hot-reload enabled)

## Git Workflow

This project follows a professional feature branch workflow.

### Branch Naming Convention

- Feature branches: `feature/descriptive-name`
- Bug fixes: `fix/descriptive-name`
- Use lowercase and kebab-case

### Creating a Pull Request

1. **Pull latest main**:
   ```bash
   git checkout main
   git pull origin main
   ```

2. **Create feature branch**:
   ```bash
   git checkout -b feature/your-feature-name
   ```

3. **Make changes and commit**:
   ```bash
   git add .
   git commit -m "feat: descriptive commit message"
   ```

4. **Push branch**:
   ```bash
   git push -u origin feature/your-feature-name
   ```

5. **Create Pull Request** on GitHub:
   - Base: `main`
   - Compare: `feature/your-feature-name`
   - Fill out the PR template
   - Request reviews
   - **Do NOT merge directly to main**

### Commit Message Convention

Follow conventional commits:

- `feat:` - New feature
- `fix:` - Bug fix
- `docs:` - Documentation changes
- `test:` - Test additions or changes
- `refactor:` - Code refactoring
- `security:` - Security improvements
- `perf:` - Performance improvements

### Code Review Process

1. Create PR with detailed description
2. Wait for CI checks to pass
3. Request review from team members
4. Address review comments
5. Get approval from at least one reviewer
6. Squash and merge (or rebase and merge based on team preference)

### Important Rules

- **Never commit directly to `main`**
- **Never force push to `main`**
- **Never commit secrets or API keys**
- **Always create a PR for review**
- **Ensure all tests pass before requesting review**

## Supported Providers

### OpenAI
- Models: gpt-4, gpt-4-turbo, gpt-3.5-turbo
- API Key: Required

### Anthropic
- Models: claude-3-opus, claude-3-sonnet, claude-3-haiku
- API Key: Required

### Google Gemini
- Models: gemini-1.5-pro, gemini-1.5-flash, gemini-pro
- API Key: Required

### Groq
- Models: llama-3.3-70b-versatile, llama-3.1-8b-instant, and more
- API Key: Required

### Local (Ollama)
- Any Ollama-compatible model
- Requires Ollama running locally
- No API key needed
- See `OLLAMA_SETUP.md` for installation instructions

## Troubleshooting

### Backend Issues

- **Port already in use**: Change `BACKEND_PORT` in `.env`
- **Module not found**: Ensure virtual environment is activated and dependencies are installed
- **Ollama connection failed**: Verify Ollama is running and `OLLAMA_BASE_URL` is correct

### Frontend Issues

- **Port already in use**: Change `FRONTEND_PORT` in `.env`
- **API connection failed**: Verify backend is running and `NEXT_PUBLIC_API_URL` is correct
- **Build errors**: Delete `node_modules` and `.next`, then run `npm install`

### Docker Issues

- **Build fails**: Ensure Docker has enough memory (4GB+ recommended)
- **Services won't start**: Check logs with `docker-compose logs`
- **Port conflicts**: Modify ports in `docker-compose.yml`

## Performance

- **Health Check**: <100ms response time
- **Compression**: Varies by provider and model (typically 5-30 seconds)
- **Validation**: Up to 90 seconds for local models
- **Token Counting**: <10ms

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'feat: add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- Built with FastAPI, Next.js, and Monaco Editor
- Powered by OpenAI, Anthropic, Google Gemini, Groq, and Ollama
- Inspired by the need for cost-effective LLM usage

## Support

For issues, questions, or contributions:
- GitHub Issues: https://github.com/Ashfaqzaheer/promptshrink/issues
- Pull Requests: https://github.com/Ashfaqzaheer/promptshrink/pulls

---

**Made with ❤️ for the AI community**
