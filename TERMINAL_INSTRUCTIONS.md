# 🚀 RULE-BASED CHATBOT - TERMINAL INSTRUCTIONS

## 📁 Project Structure

chatbot-project/
├── app.py                 # FastAPI application entry point
├── chatbot_core.py        # Core engine (ToneEnforcer, RAGMemory, etc.)
├── requirements.txt       # Python dependencies
├── .env                   # Environment variables (create this)
└── README.md             # Documentation

## ⚡ QUICK START (5 minutes)

### Step 1: Create Project Directory
```bash
mkdir chatbot-project
cd chatbot-project
```

### Step 2: Create Virtual Environment
```bash
# Linux/Mac
python3 -m venv venv
source venv/bin/activate

# Windows
python -m venv venv
venv\Scripts\activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Set Environment Variables
```bash
# Create .env file
cat > .env << EOF
# OpenAI API (if using GPT-4)
OPENAI_API_KEY=your_openai_key_here

# Anthropic API (if using Claude)
ANTHROPIC_API_KEY=your_anthropic_key_here

# Redis (optional, for production memory)
REDIS_URL=redis://localhost:6379/0

# App Settings
DEBUG=true
LOG_LEVEL=info
EOF
```

### Step 5: Start the Server
```bash
# Development mode with auto-reload
uvicorn app:app --reload --host 0.0.0.0 --port 8000

# Production mode
uvicorn app:app --host 0.0.0.0 --port 8000 --workers 4
```

### Step 6: Test the API
```bash
# Health check
curl http://localhost:8000/health

# List tone profiles
curl http://localhost:8000/tone/profiles

# Send a chat message
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "lead_id": "lead_123",
    "message": "What's your pricing for enterprise?",
    "tone_profile": "consultative",
    "lead_context": {
      "name": "John Doe",
      "company": "Acme Corp",
      "decision_stage": "consideration"
    }
  }'

# Switch tone mid-conversation
curl -X POST http://localhost:8000/tone/switch \
  -H "Content-Type: application/json" \
  -d '{
    "lead_id": "lead_123",
    "new_tone": "urgent",
    "reason": "lead mentioned deadline"
  }'

# Get analytics
curl http://localhost:8000/analytics/lead_123
```

## 🔧 INTEGRATION WITH REAL LLM

### Option A: OpenAI GPT-4
Edit `chatbot_core.py` and replace `_generate_response` method:

```python
import openai
import os

class LeadChatbotAgent:
    def __init__(self, tone_profile: ToneProfile = ToneProfile.CONSULTATIVE):
        # ... existing init ...
        self.openai_client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    def _generate_response(self, system_prompt: str, user_prompt: str, intent: str) -> str:
        response = self.openai_client.chat.completions.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.7,
            max_tokens=300
        )
        return response.choices[0].message.content
```

### Option B: Anthropic Claude
```python
import anthropic

class LeadChatbotAgent:
    def __init__(self, tone_profile: ToneProfile = ToneProfile.CONSULTATIVE):
        # ... existing init ...
        self.anthropic_client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

    def _generate_response(self, system_prompt: str, user_prompt: str, intent: str) -> str:
        response = self.anthropic_client.messages.create(
            model="claude-3-sonnet-20240229",
            max_tokens=300,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}]
        )
        return response.content[0].text
```

## 🐳 DOCKER DEPLOYMENT

### Dockerfile
```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Build and Run
```bash
# Build image
docker build -t chatbot-agent .

# Run container
docker run -d \
  --name chatbot \
  -p 8000:8000 \
  -e OPENAI_API_KEY=your_key \
  chatbot-agent

# View logs
docker logs -f chatbot
```

## 📊 MONITORING

### View Compliance Logs
```bash
# Real-time compliance monitoring
curl http://localhost:8000/analytics/lead_123 | python -m json.tool
```

### Performance Testing
```bash
# Install hey for load testing
# Mac: brew install hey
# Linux: sudo apt-get install hey

hey -z 30s -c 10 \
  -m POST \
  -H "Content-Type: application/json" \
  -d '{"lead_id":"test","message":"hello","tone_profile":"professional"}' \
  http://localhost:8000/chat
```

## 🔄 CI/CD PIPELINE (GitHub Actions)

Create `.github/workflows/deploy.yml`:

```yaml
name: Deploy Chatbot

on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install pytest

      - name: Run tests
        run: pytest tests/

      - name: Build Docker image
        run: docker build -t chatbot:${{ github.sha }} .

      - name: Deploy to production
        run: |
          echo "${{ secrets.SSH_KEY }}" | docker login -u ${{ secrets.DOCKER_USER }} --password-stdin
          docker push chatbot:${{ github.sha }}
          ssh user@server "docker pull chatbot:${{ github.sha }} && docker-compose up -d"
```

## 🛠️ TROUBLESHOOTING

### Port already in use
```bash
# Find process using port 8000
lsof -i :8000
# Kill it
kill -9 <PID>
# Or use different port
uvicorn app:app --port 8001
```

### Module not found
```bash
# Ensure you're in virtual environment
which python
# Should show: /path/to/chatbot-project/venv/bin/python

# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

### API Key errors
```bash
# Verify .env file exists
cat .env
# Export manually if needed
export OPENAI_API_KEY=your_key_here
```

## 📚 API ENDPOINTS

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/chat` | Main chat endpoint |
| POST | `/tone/switch` | Switch tone profile |
| GET | `/analytics/{lead_id}` | Get conversation analytics |
| GET | `/tone/profiles` | List available tones |
| GET | `/health` | Health check |

## 🎯 NEXT STEPS

1. **Add vector database**: Uncomment Pinecone/Weaviate in requirements.txt
2. **Implement Redis**: Replace in-memory storage with Redis
3. **Add authentication**: Implement API key auth in app.py
4. **Set up monitoring**: Add Prometheus metrics endpoint
5. **A/B testing**: Create multiple tone variants and measure conversion

For full documentation, see CHATBOT_DOCUMENTATION.md
