# Contributing to Data Analyst Agent

Thank you for your interest in contributing!

## Development Setup

```bash
# Fork and clone the repository
git clone https://github.com/yourusername/data-analyst-agent.git
cd data-analyst-agent

# Create a virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create a feature branch
git checkout -b feature/your-feature-name
```

## Code Style

- Follow PEP 8 guidelines
- Use type hints where possible
- Add docstrings to new functions and classes

## Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=. --cov-report=html
```

## Pull Request Process

1. **Fork** the repository
2. **Create** a feature branch (`git checkout -b feature/amazing-feature`)
3. **Commit** your changes (`git commit -m 'feat: add amazing feature'`)
4. **Push** to the branch (`git push origin feature/amazing-feature`)
5. **Open** a Pull Request

### PR Description Template

```markdown
## Summary
Brief description of the changes

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Testing
Describe how you tested the changes

## Checklist
- [ ] Code follows PEP 8
- [ ] Tests pass
- [ ] Types are correct
- [ ] Documentation updated
```

## Reporting Issues

Please report issues with:
- Clear reproduction steps
- Expected vs actual behavior
- Python version and dependencies

## Questions?

Feel free to open an issue for questions!