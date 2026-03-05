# Contributing to PromptShrink

Thank you for your interest in contributing to PromptShrink! This document provides guidelines and instructions for contributing.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Workflow](#development-workflow)
- [Branch Strategy](#branch-strategy)
- [Commit Guidelines](#commit-guidelines)
- [Pull Request Process](#pull-request-process)
- [Testing Requirements](#testing-requirements)
- [Security Guidelines](#security-guidelines)

## Code of Conduct

- Be respectful and inclusive
- Provide constructive feedback
- Focus on what is best for the community
- Show empathy towards other community members

## Getting Started

### Prerequisites

- Git
- Docker and Docker Compose
- Python 3.11+ (for local development)
- Node.js 18+ (for local development)
- A GitHub account

### Fork and Clone

1. Fork the repository on GitHub
2. Clone your fork:
   ```bash
   git clone https://github.com/YOUR_USERNAME/promptshrink.git
   cd promptshrink
   ```

3. Add upstream remote:
   ```bash
   git remote add upstream https://github.com/Ashfaqzaheer/promptshrink.git
   ```

4. Verify remotes:
   ```bash
   git remote -v
   # origin    https://github.com/YOUR_USERNAME/promptshrink.git (fetch)
   # origin    https://github.com/YOUR_USERNAME/promptshrink.git (push)
   # upstream  https://github.com/Ashfaqzaheer/promptshrink.git (fetch)
   # upstream  https://github.com/Ashfaqzaheer/promptshrink.git (push)
   ```

## Development Workflow

### 1. Sync with Upstream

Always start by syncing with the latest upstream changes:

```bash
git checkout main
git fetch upstream
git merge upstream/main
git push origin main
```

### 2. Create a Feature Branch

**NEVER commit directly to `main`**. Always create a feature branch:

```bash
git checkout -b feature/your-feature-name
```

### 3. Make Changes

- Write clean, readable code
- Follow existing code style
- Add tests for new features
- Update documentation as needed

### 4. Test Your Changes

```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test

# Production readiness check
./verify_production_ready.sh
```

### 5. Commit Your Changes

```bash
git add .
git commit -m "feat: add your feature description"
```

### 6. Push to Your Fork

```bash
git push origin feature/your-feature-name
```

### 7. Create Pull Request

1. Go to your fork on GitHub
2. Click "Compare & pull request"
3. Fill out the PR template
4. Submit the PR

## Branch Strategy

### Branch Naming Convention

Use descriptive, lowercase, kebab-case names:

**Feature branches**:
- `feature/add-new-provider`
- `feature/improve-compression-algorithm`
- `feature/add-cost-calculator`

**Bug fix branches**:
- `fix/resolve-cors-issue`
- `fix/correct-token-counting`
- `fix/handle-timeout-error`

**Documentation branches**:
- `docs/update-readme`
- `docs/add-api-examples`

**Security branches**:
- `security/fix-xss-vulnerability`
- `security/add-rate-limiting`

### Branch Lifecycle

1. **Create**: Branch from latest `main`
2. **Develop**: Make changes and commit
3. **Push**: Push to your fork
4. **PR**: Create pull request
5. **Review**: Address review comments
6. **Merge**: Squash and merge after approval
7. **Delete**: Delete branch after merge

## Commit Guidelines

### Conventional Commits

Follow the [Conventional Commits](https://www.conventionalcommits.org/) specification:

```
<type>(<scope>): <subject>

<body>

<footer>
```

### Commit Types

- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `test`: Adding or updating tests
- `refactor`: Code refactoring
- `perf`: Performance improvements
- `security`: Security improvements
- `style`: Code style changes (formatting, etc.)
- `chore`: Maintenance tasks

### Examples

```bash
# Feature
git commit -m "feat: add Gemini provider support"

# Bug fix
git commit -m "fix: resolve CORS headers issue"

# Documentation
git commit -m "docs: update installation instructions"

# Security
git commit -m "security: add input sanitization middleware"

# With scope
git commit -m "feat(backend): add rate limiting middleware"

# With body
git commit -m "feat: add compression retry logic

Implements automatic retry when validation score is below threshold.
Retries up to 2 times with compression level downgrade."
```

### Commit Best Practices

- **Atomic commits**: One logical change per commit
- **Clear messages**: Describe what and why, not how
- **Present tense**: "add feature" not "added feature"
- **Imperative mood**: "fix bug" not "fixes bug"
- **Reference issues**: Include issue numbers when applicable

## Pull Request Process

### Before Creating a PR

1. **Sync with upstream**:
   ```bash
   git checkout main
   git pull upstream main
   git checkout your-feature-branch
   git rebase main
   ```

2. **Run all tests**:
   ```bash
   pytest  # Backend
   npm test  # Frontend
   ```

3. **Check for secrets**:
   ```bash
   git diff main | grep -i "api_key\|secret\|password"
   ```

4. **Verify .gitignore**:
   - Ensure `.env` is not committed
   - Ensure no API keys are committed
   - Ensure no build artifacts are committed

### PR Template

When creating a PR, include:

```markdown
## Summary
Brief description of changes

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Changes Made
- List of specific changes
- Another change
- Yet another change

## Testing
- [ ] All tests pass
- [ ] Added new tests
- [ ] Manual testing completed

## Security Checklist
- [ ] No secrets committed
- [ ] No API keys in code
- [ ] Input validation added
- [ ] Error handling implemented

## Screenshots (if applicable)
Add screenshots for UI changes

## Related Issues
Closes #123
```

### PR Review Process

1. **Automated Checks**: Wait for CI/CD to pass
2. **Code Review**: Address reviewer comments
3. **Approval**: Get at least one approval
4. **Merge**: Maintainer will merge after approval

### Addressing Review Comments

```bash
# Make changes based on feedback
git add .
git commit -m "fix: address review comments"
git push origin your-feature-branch
```

## Testing Requirements

### Backend Testing

```bash
cd backend

# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_compression_engine.py

# Run property-based tests
pytest tests/test_property_*.py
```

### Frontend Testing

```bash
cd frontend

# Run all tests
npm test

# Run with coverage
npm test -- --coverage

# Run specific test
npm test -- CompressionForm.test.tsx
```

### Integration Testing

```bash
# Docker Compose integration test
python tests/test_docker_compose_integration.py

# E2E tests
./tests/run_e2e_tests.sh
```

### Manual Testing Checklist

- [ ] Application starts successfully
- [ ] All providers work correctly
- [ ] Compression produces valid output
- [ ] Validation scores are accurate
- [ ] Metrics are calculated correctly
- [ ] Error handling works properly
- [ ] UI is responsive
- [ ] No console errors

## Security Guidelines

### Critical Rules

1. **Never commit secrets**:
   - No API keys
   - No passwords
   - No tokens
   - No private keys

2. **Use .gitignore**:
   - Ensure `.env` is ignored
   - Ensure sensitive files are ignored

3. **Sanitize inputs**:
   - Validate all user inputs
   - Escape special characters
   - Limit input sizes

4. **Handle errors safely**:
   - Don't expose internal details
   - Log errors securely
   - Return generic error messages

### Security Checklist

Before submitting a PR:

- [ ] No hardcoded secrets
- [ ] No API keys in code
- [ ] No passwords in code
- [ ] `.env` is in `.gitignore`
- [ ] Input validation implemented
- [ ] Error messages sanitized
- [ ] Logging doesn't expose secrets
- [ ] Dependencies are up to date

### Reporting Security Issues

If you discover a security vulnerability:

1. **Do NOT** open a public issue
2. Email the maintainers directly
3. Provide detailed information
4. Wait for acknowledgment before disclosure

## Code Style

### Python (Backend)

- Follow PEP 8
- Use type hints
- Write docstrings for functions
- Maximum line length: 100 characters

```python
def compress_text(
    text: str,
    provider: str,
    model: str
) -> CompressionResponse:
    """
    Compress text using specified provider.
    
    Args:
        text: Input text to compress
        provider: LLM provider name
        model: Model identifier
        
    Returns:
        Compression response with metrics
    """
    pass
```

### TypeScript (Frontend)

- Use TypeScript strict mode
- Define interfaces for props
- Use functional components
- Follow React best practices

```typescript
interface CompressionFormProps {
  onCompressionComplete: (result: CompressionResponse) => void;
}

export const CompressionForm: React.FC<CompressionFormProps> = ({
  onCompressionComplete
}) => {
  // Component implementation
};
```

## Questions?

If you have questions:

- Check existing issues
- Read the documentation
- Ask in discussions
- Create a new issue

Thank you for contributing to PromptShrink! 🚀
