from fastapi import FastAPI, HTTPException, Depends, Header, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any

from chatbot_core import LeadChatbotAgent, ToneProfile
from auth import (
    authenticate_user, create_access_token, verify_token, 
    verify_api_key, create_user, generate_api_key, User,
    USERS_DB, API_KEYS
)

app = FastAPI(
    title="Lead Chatbot API",
    description="Authenticated AI Chatbot with Tone Control",
    version="2.0.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer(auto_error=False)

# Store agents per user
user_agents = {}

# ============ REQUEST/RESPONSE MODELS ============

class ChatRequest(BaseModel):
    lead_id: str
    message: str
    tone: str = Field(default="consultative", pattern="^(professional|friendly|consultative|urgent|empathetic)$")
    lead_context: Optional[Dict[str, Any]] = None

class ChatResponse(BaseModel):
    response: str
    tone: str
    compliance: int
    violations: int

class LoginRequest(BaseModel):
    username: str
    password: str

class LoginResponse(BaseModel):
    access_token: str
    token_type: str
    username: str
    role: str
    name: str

class UserCreateRequest(BaseModel):
    username: str
    password: str
    name: str
    role: str = Field(default="agent", pattern="^(admin|agent)$")

class ApiKeyResponse(BaseModel):
    api_key: str
    username: str

# ============ AUTHENTICATION DEPENDENCIES ============

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security),
                          x_api_key: Optional[str] = Header(None, alias="X-API-Key")):
    """Authenticate user via JWT token or API key"""

    # Try API key first
    if x_api_key:
        user = verify_api_key(x_api_key)
        if user:
            return user
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key"
        )

    # Try JWT token
    if credentials and credentials.scheme == "Bearer":
        payload = verify_token(credentials.credentials)
        if payload:
            user_data = USERS_DB.get(payload["username"])
            if user_data:
                return User(
                    username=payload["username"],
                    role=payload["role"],
                    name=user_data["name"]
                )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token"
        )

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required. Provide Bearer token or X-API-Key header."
    )

async def get_admin_user(current_user: User = Depends(get_current_user)):
    """Verify user is admin"""
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return current_user

# ============ AUTH ENDPOINTS ============

@app.post("/auth/login", response_model=LoginResponse)
async def login(request: LoginRequest):
    """Login with username/password to get JWT token"""
    user = authenticate_user(request.username, request.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password"
        )

    token = create_access_token(user.username, user.role)

    return LoginResponse(
        access_token=token,
        token_type="bearer",
        username=user.username,
        role=user.role,
        name=user.name
    )

@app.post("/auth/users", status_code=status.HTTP_201_CREATED)
async def create_new_user(
    request: UserCreateRequest,
    admin: User = Depends(get_admin_user)
):
    """Create new user (admin only)"""
    success = create_user(request.username, request.password, request.name, request.role)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already exists"
        )

    return {
        "message": "User created successfully",
        "username": request.username,
        "role": request.role
    }

@app.post("/auth/api-key", response_model=ApiKeyResponse)
async def generate_new_api_key(current_user: User = Depends(get_current_user)):
    """Generate API key for current user"""
    api_key = generate_api_key(current_user.username)
    return ApiKeyResponse(api_key=api_key, username=current_user.username)

@app.get("/auth/me")
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """Get current user info"""
    return {
        "username": current_user.username,
        "name": current_user.name,
        "role": current_user.role
    }

# ============ CHAT ENDPOINTS (PROTECTED) ============

@app.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    current_user: User = Depends(get_current_user)
):
    """Send message to chatbot (requires authentication)"""
    try:
        # Create unique key per user + lead + tone
        key = f"{current_user.username}_{request.lead_id}_{request.tone}"

        if key not in user_agents:
            tone = ToneProfile[request.tone.upper()]
            user_agents[key] = LeadChatbotAgent(tone_profile=tone)

        agent = user_agents[key]

        # Add user info to lead context
        lead_context = request.lead_context or {}
        lead_context["assigned_agent"] = current_user.name
        lead_context["agent_role"] = current_user.role

        result = agent.process_message(request.lead_id, request.message, lead_context)

        return ChatResponse(
            response=result['response'],
            tone=result['tone'],
            compliance=result['compliance'],
            violations=result['violations']
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/chat/history/{lead_id}")
async def get_chat_history(
    lead_id: str,
    current_user: User = Depends(get_current_user)
):
    """Get chat history for a lead (user-specific)"""
    # Find agent for this user + lead
    history = []
    for key, agent in user_agents.items():
        if key.startswith(f"{current_user.username}_{lead_id}"):
            for mem in agent.memory.memories:
                history.append({
                    "role": mem.role,
                    "content": mem.content,
                    "timestamp": mem.timestamp,
                    "sentiment": mem.sentiment
                })

    return {"lead_id": lead_id, "history": history}

# ============ ADMIN ENDPOINTS ============

@app.get("/admin/users")
async def list_users(admin: User = Depends(get_admin_user)):
    """List all users (admin only)"""
    return {
        "users": [
            {
                "username": username,
                "name": data["name"],
                "role": data["role"],
                "created_at": data["created_at"]
            }
            for username, data in USERS_DB.items()
        ]
    }

@app.get("/admin/stats")
async def get_stats(admin: User = Depends(get_admin_user)):
    """Get system stats (admin only)"""
    return {
        "total_users": len(USERS_DB),
        "active_agents": len(user_agents),
        "total_api_keys": len(API_KEYS),
        "agents_by_user": {
            user: len([k for k in user_agents.keys() if k.startswith(user)])
            for user in USERS_DB.keys()
        }
    }

# ============ HEALTH CHECK ============

@app.get("/health")
async def health():
    """Public health check"""
    return {
        "status": "ok",
        "version": "2.0.0",
        "auth_enabled": True,
        "active_agents": len(user_agents)
    }