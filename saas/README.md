# FlowAI - B2B AI Workflow Automation Platform

A complete, production-ready B2B SaaS platform for AI-powered workflow automation. Build, deploy, and scale intelligent business automations without code.

## 🚀 Features

### Core Platform
- **Multi-tenant Architecture**: Organizations, teams, and role-based access control
- **User Authentication**: JWT-based auth with refresh tokens, password reset, email verification
- **Subscription & Billing**: Stripe integration with multiple pricing tiers
- **Usage Tracking**: Track API calls, workflow runs, AI tokens, and storage

### Workflow Engine
- **Visual Workflow Builder**: Drag-and-drop interface (frontend)
- **AI-Powered Steps**: Text generation, summarization, classification, extraction, translation, sentiment analysis
- **Data Operations**: HTTP requests, data transformation, filtering, merging
- **Integrations**: Slack, email, Salesforce, HubSpot, and more
- **Control Flow**: Conditions, loops, delays, parallel execution
- **Scheduled Triggers**: Cron-based scheduling, webhooks, manual triggers

### AI Capabilities
- **Text Generation**: GPT-4 powered content creation
- **Summarization**: Automatic document summarization
- **Classification**: Multi-category text classification
- **Entity Extraction**: Extract structured data from text
- **Translation**: Multi-language translation
- **Sentiment Analysis**: Understand customer sentiment
- **Embeddings**: Vector generation for semantic search

### Analytics & Monitoring
- **Real-time Dashboard**: Monitor workflow performance
- **Usage Analytics**: Track API calls, tokens, and costs
- **Run History**: Detailed execution logs and debugging
- **Cost Estimation**: Per-run cost tracking

## 💰 Pricing Tiers

| Plan | Price | Workflows | API Calls | Team Members |
|------|-------|-----------|-----------|--------------|
| Free | $0 | 5 | 1,000/mo | 1 |
| Starter | $49/mo | 25 | 10,000/mo | 5 |
| Professional | $199/mo | 100 | 100,000/mo | 25 |
| Enterprise | $999/mo | Unlimited | Unlimited | Unlimited |

## 🛠️ Tech Stack

### Backend
- **Framework**: FastAPI (Python 3.11)
- **Database**: PostgreSQL with async SQLAlchemy
- **Cache**: Redis
- **Task Queue**: Celery
- **Authentication**: JWT with python-jose
- **Payments**: Stripe
- **AI**: OpenAI GPT-4
- **File Storage**: AWS S3
- **Email**: SendGrid
- **Monitoring**: Sentry

### Frontend
- **Framework**: Next.js 14 (React 18)
- **State Management**: Zustand
- **Data Fetching**: TanStack Query
- **Styling**: Tailwind CSS
- **Forms**: React Hook Form + Zod
- **Charts**: Recharts
- **Animations**: Framer Motion

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Node.js 20+
- Python 3.11+

### Development Setup

1. **Clone the repository**
```bash
cd saas
```

2. **Set up environment variables**
```bash
cp backend/.env.example backend/.env
# Edit backend/.env with your API keys
```

3. **Start with Docker Compose**
```bash
docker-compose up -d
```

4. **Access the application**
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/api/docs

### Manual Setup (Development)

**Backend:**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows
pip install -r requirements.txt
uvicorn app.main:app --reload
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

## 📁 Project Structure

```
saas/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── routes/
│   │   │   │   ├── auth.py          # Authentication endpoints
│   │   │   │   ├── organizations.py # Organization management
│   │   │   │   ├── workflows.py     # Workflow CRUD & execution
│   │   │   │   ├── billing.py       # Stripe billing
│   │   │   │   ├── integrations.py  # External integrations
│   │   │   │   ├── ai.py            # AI endpoints
│   │   │   │   └── analytics.py     # Dashboard & analytics
│   │   │   └── deps.py              # Dependencies & auth
│   │   ├── models/
│   │   │   ├── user.py              # User & Organization
│   │   │   ├── subscription.py      # Plans & Usage
│   │   │   ├── workflow.py          # Workflows & Runs
│   │   │   ├── integration.py       # Integrations & API Keys
│   │   │   └── document.py          # Documents & Embeddings
│   │   ├── schemas/                 # Pydantic schemas
│   │   ├── services/
│   │   │   ├── auth.py              # Authentication logic
│   │   │   ├── billing.py           # Stripe integration
│   │   │   ├── ai.py                # OpenAI integration
│   │   │   └── workflow_engine.py   # Workflow execution
│   │   ├── config.py                # Settings
│   │   ├── database.py              # Database setup
│   │   └── main.py                  # FastAPI app
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── (auth)/              # Auth pages
│   │   │   ├── (dashboard)/         # Dashboard pages
│   │   │   ├── layout.tsx
│   │   │   └── page.tsx             # Landing page
│   │   └── lib/
│   │       ├── api.ts               # API client
│   │       └── store.ts             # Zustand store
│   ├── package.json
│   └── Dockerfile
└── docker-compose.yml
```

## 🔑 API Endpoints

### Authentication
- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - Login
- `POST /api/v1/auth/refresh` - Refresh token
- `GET /api/v1/auth/me` - Get current user

### Organizations
- `GET /api/v1/organizations/` - List user's organizations
- `GET /api/v1/organizations/{id}` - Get organization
- `PATCH /api/v1/organizations/{id}` - Update organization
- `POST /api/v1/organizations/{id}/members/invite` - Invite member

### Workflows
- `GET /api/v1/organizations/{id}/workflows/` - List workflows
- `POST /api/v1/organizations/{id}/workflows/` - Create workflow
- `GET /api/v1/organizations/{id}/workflows/{wf_id}` - Get workflow
- `POST /api/v1/organizations/{id}/workflows/{wf_id}/run` - Execute workflow
- `GET /api/v1/organizations/{id}/workflows/{wf_id}/runs` - List runs

### AI
- `POST /api/v1/organizations/{id}/ai/generate` - Text generation
- `POST /api/v1/organizations/{id}/ai/summarize` - Summarization
- `POST /api/v1/organizations/{id}/ai/classify` - Classification
- `POST /api/v1/organizations/{id}/ai/extract` - Entity extraction
- `POST /api/v1/organizations/{id}/ai/translate` - Translation
- `POST /api/v1/organizations/{id}/ai/sentiment` - Sentiment analysis

### Billing
- `GET /api/v1/organizations/{id}/billing/subscription` - Get subscription
- `POST /api/v1/organizations/{id}/billing/checkout` - Create checkout
- `GET /api/v1/organizations/{id}/billing/usage` - Get usage

## 🔧 Configuration

### Required Environment Variables

```env
# Database
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/flowai

# Redis
REDIS_URL=redis://localhost:6379/0

# JWT
JWT_SECRET_KEY=your-secret-key
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Stripe
STRIPE_SECRET_KEY=sk_xxx
STRIPE_WEBHOOK_SECRET=whsec_xxx
STRIPE_PRICE_STARTER=price_xxx
STRIPE_PRICE_PROFESSIONAL=price_xxx
STRIPE_PRICE_ENTERPRISE=price_xxx

# OpenAI
OPENAI_API_KEY=sk-xxx

# AWS (optional)
AWS_ACCESS_KEY_ID=xxx
AWS_SECRET_ACCESS_KEY=xxx
S3_BUCKET=flowai-uploads

# SendGrid (optional)
SENDGRID_API_KEY=SG.xxx
```

## 📈 Revenue Potential

Based on the pricing tiers and typical B2B SaaS metrics:

| Metric | Value |
|--------|-------|
| Target Customers | 1,000+ |
| Average Revenue Per User | $200-500/mo |
| Enterprise Contracts | $12,000-50,000/year |
| Monthly Revenue Target | $1M/day = $30M/mo |
| Required Enterprise Clients | ~2,500 at $12k/year |

## 🔒 Security

- JWT-based authentication with refresh tokens
- Role-based access control (Owner, Admin, Member, Viewer)
- API key authentication for programmatic access
- Stripe webhook signature verification
- CORS protection
- Rate limiting
- Input validation with Pydantic
- SQL injection protection via SQLAlchemy ORM

## 📄 License

MIT License - feel free to use this for your own projects!

## 🤝 Contributing

Contributions are welcome! Please open an issue or submit a pull request.
