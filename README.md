# Sentinel: The Autonomous Testing Engine

A sophisticated test agent that uses multi-modal perception, self-healing execution, and adversarial testing to autonomously test web applications **and analyze code repositories** to generate comprehensive test suites.

## Features

### Web Application Testing
- **Multi-Modal Perception**: Combines DOM analysis, visual recognition, and semantic understanding
- **Self-Healing Execution**: Automatically adapts to UI changes using semantic locators
- **OODA Loop Reasoning**: Observe, Orient, Decide, Act cycle for intelligent decision-making
- **Adversarial Testing**: Automatically generates edge cases and boundary conditions
- **Vector Database**: Stores visual embeddings for page recognition
- **Cross-Browser Support**: Tests across Chromium, Firefox, and WebKit

### Code Repository Analysis
- **Repository Analysis**: Automatically detects project type (Python, JavaScript, Rust, Go, etc.)
- **Code Structure Parsing**: Analyzes functions, classes, API endpoints, and dependencies
- **Test Generation**: Generates comprehensive test suites from code analysis
- **AI Code Validation**: Perfect for validating AI-generated code before production
- **Production Readiness**: Calculates coverage, identifies issues, and provides recommendations

### General Features
- **Security**: Credential vaulting and PII masking
- **Parallel Execution**: Supports testing 15+ apps simultaneously
- **Launch Readiness Scoring**: Comprehensive quality metrics

## Installation

```bash
pip install -r requirements.txt
playwright install
```

## Usage

### CLI Usage

#### Web Application Testing

Test a single app:
```bash
python -m sentinel --app-url https://example.com --goal "Test login flow" --goal "Test navigation"
```

Test multiple apps:
```bash
python -m sentinel --apps-file examples/apps.json
```

With custom browser:
```bash
python -m sentinel --app-url https://example.com --browser firefox --headless
```

#### Code Repository Analysis

Analyze a code repository and generate tests:
```bash
python -m sentinel --repo-path /path/to/repository
```

This will:
1. Analyze the repository structure and detect project type
2. Parse code to identify functions, classes, and API endpoints
3. Generate comprehensive test suites
4. Run tests and calculate coverage
5. Identify issues and provide production readiness recommendations

### Python API Usage

#### Web Application Testing

```python
import asyncio
from sentinel.core import SentinelEngine
from sentinel.config import SentinelConfig

async def test_app():
    config = SentinelConfig.from_env()
    engine = SentinelEngine(config)
    
    try:
        await engine.initialize()
        results = await engine.test_app(
            app_url="https://example.com",
            goals=["Test login", "Test checkout"]
        )
        print(f"Score: {results['score']['score']}")
    finally:
        await engine.cleanup()

asyncio.run(test_app())
```

#### Code Repository Analysis

```python
import asyncio
from sentinel.core import SentinelEngine
from sentinel.config import SentinelConfig

async def analyze_repo():
    config = SentinelConfig.from_env()
    engine = SentinelEngine(config)
    
    results = await engine.analyze_repository("/path/to/repository")
    
    print(f"Repository Type: {results['repo_type']}")
    print(f"Functions Found: {len(results['code_analysis']['functions'])}")
    print(f"Test Files Generated: {len(results['test_suite']['test_files'])}")
    print(f"Sentinel Score: {results['score']['score']}")
    
    # Access generated test files
    for test_file in results['test_suite']['test_files']:
        print(f"Generated: {test_file['file']}")

asyncio.run(analyze_repo())
```

## Configuration

1. Copy `.env.example` to `.env`
2. Add your LLM API key (OpenAI or Anthropic)
3. Configure other settings as needed

```bash
cp .env.example .env
# Edit .env with your API keys
```

## Architecture

- `sentinel/perception/` - Multi-modal perception engine
  - `structural.py` - DOM and accessibility tree analysis
  - `visual.py` - Computer vision and OCR
  - `semantic.py` - Page type and purpose identification
  
- `sentinel/execution/` - Self-healing execution layer
  - `semantic_locator.py` - Find elements by meaning, not CSS
  - `self_healing.py` - Auto-corrects when locators fail
  
- `sentinel/reasoning/` - OODA loop reasoning system
  - `ooda_loop.py` - Observe, Orient, Decide, Act cycle
  - `llm_orchestrator.py` - Translates goals to actions
  
- `sentinel/chaos/` - Adversarial testing module
  - `boundary_analyzer.py` - Boundary value testing
  - `race_condition.py` - Race condition detection
  - `state_interruption.py` - State persistence testing
  
- `sentinel/scoring/` - Launch readiness scoring
  - `scoring_engine.py` - Calculates Sentinel Score
  
- `sentinel/security/` - Credential vaulting and PII masking
  - `vault.py` - Secure credential management
  - `pii_masking.py` - PII detection and masking
  
- `sentinel/storage/` - Vector database and telemetry
  - `vector_db.py` - Visual embeddings storage
  - `telemetry.py` - Test run telemetry

- `sentinel/analysis/` - Code repository analysis
  - `repo_analyzer.py` - Repository structure analysis
  - `code_analyzer.py` - Deep code structure parsing
  - `test_generator.py` - Test suite generation from code

## Scoring Algorithm

The Sentinel Score is calculated as:

```
S = (W₁ × C) + (W₂ × R) - (W₃ × B)
```

Where:
- **C** = Coverage (% of interactive elements exercised)
- **R** = Reliability (success rate of happy path flows)
- **B** = Weighted bug count (Critical = 10, Warning = 1)
- **W** = User-defined weights (default: 0.4, 0.4, 0.2)

## Features in Detail

### Multi-Modal Perception
- **Structural Analysis**: Parses HTML and accessibility tree
- **Visual Analysis**: OCR and spatial relationship detection
- **Semantic Mapping**: Identifies page types and purposes

### Self-Healing Execution
- Uses semantic descriptions instead of brittle CSS selectors
- Automatically re-scans and adapts when elements move
- Caches successful locators for performance

### OODA Loop Reasoning
- **Observe**: Captures DOM, visual, and semantic state
- **Orient**: Compares to app map and understands context
- **Decide**: Uses LLM to choose next action
- **Act**: Executes action with self-healing
- **Validate**: Verifies expected outcomes

### Adversarial Testing
- **Boundary Analysis**: Tests edge cases (-1, 0, max, invalid)
- **Race Conditions**: Rapid double-clicks and concurrent actions
- **State Interruption**: Refresh, back button, network failures

## Use Cases

### AI-Generated Code Validation
Perfect for validating AI-generated code before production:
```bash
# Analyze AI-generated codebase
python -m sentinel --repo-path ./ai-generated-project

# The system will:
# - Analyze code structure
# - Generate comprehensive tests
# - Identify potential issues
# - Provide production readiness score
```

### Continuous Integration
Integrate into CI/CD pipelines to automatically test code changes:
```bash
# In your CI pipeline
python -m sentinel --repo-path $CI_PROJECT_DIR --output test-results.json
```

## Project Phases

- ✅ **Phase 1: The Crawler** - Autonomous navigation and site mapping
- ✅ **Phase 2: The Validator** - LLM-generated test cases
- ✅ **Phase 3: The Brain** - OODA loop with self-healing
- ✅ **Phase 4: Code Analysis** - Repository analysis and test generation

## License

MIT
