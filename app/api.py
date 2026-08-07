"""FastAPI JSON layer over app/core/ - thin wrapper, no new business logic.

See docs/PLAN_DASHBOARD_UI.md sections 4 and 6. Auth is a single bcrypt
password check (app/core/auth.py) issuing a stateless JWT bearer token -
deliberately minimal: no refresh tokens, no server-side session store, no
password reset (CLAUDE.md golden rule 8 / PLAN_DASHBOARD_UI.md section 4).
"""

import datetime
from contextlib import asynccontextmanager

import psycopg2
from fastapi import Depends, FastAPI, File, HTTPException, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, EmailStr, Field
import jwt

from app import config
from app.core import db, ocr, preprocess
from app.core.extract import extract, merchant_category_entry

MAX_FILES = 5
LOW_CONFIDENCE_THRESHOLD = 0.4
JWT_ALGORITHM = "HS256"
JWT_EXPIRY = datetime.timedelta(days=7)


@asynccontextmanager
async def _lifespan(app: FastAPI):
    db.init_schema()
    ocr.get_reader()  # warm the singleton Reader before the first request
    yield


app = FastAPI(title="Receipt Digitizer API", lifespan=_lifespan)

# web/ (Vite dev server or the dockerized nginx build, both on :5173) is a
# different origin than the API (:8000), so the browser blocks requests
# without this. Explicit origins rather than "*", since the app sends an
# Authorization header on every authenticated request.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_bearer_scheme = HTTPBearer()


# ---- auth ----------------------------------------------------------------


class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    name: str | None = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    email: str
    name: str | None = None


class TokenResponse(BaseModel):
    token: str
    user: UserResponse


def _issue_token(user_id: int, email: str, name: str | None) -> str:
    payload = {
        "user_id": user_id,
        "email": email,
        "name": name,
        "exp": datetime.datetime.now(datetime.timezone.utc) + JWT_EXPIRY,
    }
    return jwt.encode(payload, config.JWT_SECRET, algorithm=JWT_ALGORITHM)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme),
) -> dict:
    """Decode and verify the bearer token. The token payload IS the user -
    no DB round trip per request, the point of a stateless JWT."""
    try:
        payload = jwt.decode(credentials.credentials, config.JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return {"id": payload["user_id"], "email": payload["email"], "name": payload.get("name")}


@app.post("/auth/signup", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def signup(body: SignupRequest) -> TokenResponse:
    try:
        user_id = db.create_user(body.email, body.password, body.name)
    except psycopg2.errors.UniqueViolation:
        raise HTTPException(status_code=409, detail="Email already registered")
    token = _issue_token(user_id, body.email, body.name)
    return TokenResponse(token=token, user=UserResponse(id=user_id, email=body.email, name=body.name))


@app.post("/auth/login", response_model=TokenResponse)
def login(body: LoginRequest) -> TokenResponse:
    user = db.authenticate_user(body.email, body.password)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token = _issue_token(user["id"], user["email"], user["name"])
    return TokenResponse(token=token, user=UserResponse(**user))


@app.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(current_user: dict = Depends(get_current_user)) -> None:
    # Stateless JWT: there is no server-side session to invalidate. This
    # endpoint exists for API symmetry with the plan's three auth actions
    # (docs/PLAN_DASHBOARD_UI.md section 4) and gives the frontend a single
    # place to call before it discards its stored token - deliberately not
    # a token blocklist, which would be the "session-management
    # sophistication" that section explicitly scopes out.
    return None


# ---- dashboard -------------------------------------------------------------


class KPIResponse(BaseModel):
    transaction_count: int
    total_spent: float
    average: float
    largest_expense: float
    top_category: str | None


@app.get("/kpis", response_model=KPIResponse)
def kpis(current_user: dict = Depends(get_current_user)) -> dict:
    return db.get_kpis(current_user["id"])


class CategoryTotal(BaseModel):
    category: str
    total: float


@app.get("/spending-by-category", response_model=list[CategoryTotal])
def spending_by_category(current_user: dict = Depends(get_current_user)) -> list[CategoryTotal]:
    rows = db.spending_by_category(current_user["id"])
    return [CategoryTotal(category=category, total=float(total)) for category, total in rows]


class PeriodTotal(BaseModel):
    period: datetime.date
    total: float


@app.get("/spending-by-period", response_model=list[PeriodTotal])
def spending_by_period(
    granularity: str = "month", current_user: dict = Depends(get_current_user)
) -> list[PeriodTotal]:
    if granularity not in db.SPENDING_PERIOD_GRANULARITIES:
        raise HTTPException(
            status_code=400,
            detail=f"granularity must be one of {sorted(db.SPENDING_PERIOD_GRANULARITIES)}",
        )
    rows = db.spending_by_period(current_user["id"], granularity)
    return [PeriodTotal(period=period, total=float(total)) for period, total in rows]


class TransactionResponse(BaseModel):
    id: int
    source_file: str | None
    merchant: str | None
    category: str
    amount: float
    transaction_date: datetime.date | None
    created_at: datetime.datetime


@app.get("/transactions", response_model=list[TransactionResponse])
def list_transactions(current_user: dict = Depends(get_current_user)) -> list[dict]:
    return db.get_transactions(current_user["id"])


@app.delete("/transactions/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transaction(
    transaction_id: int, current_user: dict = Depends(get_current_user)
) -> None:
    deleted = db.delete_transaction(transaction_id, current_user["id"])
    if not deleted:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return None


# ---- upload, review, save --------------------------------------------------


class ExtractedReceipt(BaseModel):
    source_file: str
    merchant: str
    category: str
    amount: float | None
    transaction_date: datetime.date
    confidence: float
    needs_review: bool
    raw_text: str


@app.post("/receipts/process", response_model=list[ExtractedReceipt])
def process_receipts(
    files: list[UploadFile] = File(...), current_user: dict = Depends(get_current_user)
) -> list[ExtractedReceipt]:
    """Run preprocess -> OCR -> extract on each upload. Mirrors app/main.py's
    process_files(), returned for review - nothing is saved to the DB yet.

    Plain def, not async def: OCR is CPU-bound and blocking, so FastAPI
    runs this in its threadpool instead of tying up the event loop.
    """
    if len(files) > MAX_FILES:
        raise HTTPException(status_code=400, detail=f"At most {MAX_FILES} files per upload")

    merchant_lookup = db.get_merchant_category_lookup()
    today = datetime.date.today()
    results = []
    for uploaded in files:
        image_bytes = uploaded.file.read()
        variants = [preprocess.grayscale(image_bytes), preprocess.clean(image_bytes)]
        full_text, lines_with_conf = ocr.read_best(variants)

        confidences = [confidence for _text, confidence in lines_with_conf]
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0

        result = extract(full_text, confidence=avg_confidence, merchant_lookup=merchant_lookup)
        needs_review = result["amount"] is None or avg_confidence < LOW_CONFIDENCE_THRESHOLD
        results.append(
            ExtractedReceipt(
                source_file=uploaded.filename,
                merchant=result["merchant"],
                category=result["category"],
                amount=result["amount"],
                transaction_date=today,
                confidence=result["confidence"],
                needs_review=needs_review,
                raw_text=full_text,
            )
        )
    return results


class SaveTransactionItem(BaseModel):
    source_file: str | None = None
    merchant: str | None = None
    category: str
    amount: float
    transaction_date: datetime.date
    raw_text: str | None = None


class SaveTransactionsRequest(BaseModel):
    transactions: list[SaveTransactionItem]


class SaveTransactionsResponse(BaseModel):
    saved: int


@app.post(
    "/transactions",
    response_model=SaveTransactionsResponse,
    status_code=status.HTTP_201_CREATED,
)
def save_transactions(
    body: SaveTransactionsRequest, current_user: dict = Depends(get_current_user)
) -> SaveTransactionsResponse:
    rows = [{**item.model_dump(), "user_id": current_user["id"]} for item in body.transactions]
    db.insert_transactions(rows)

    entries = [
        entry
        for item in body.transactions
        if (entry := merchant_category_entry(item.merchant, item.category)) is not None
    ]
    db.upsert_merchant_categories(entries)

    return SaveTransactionsResponse(saved=len(rows))
