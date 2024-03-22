from fastapi import  Response, Depends, APIRouter
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import List, Optional
from sqlalchemy import text, select
import pandas as pd
import io
# from sqlalchemy.sql.functions import func
from .. import models, schemas, oauth2
from ..database import get_db


router = APIRouter(
    prefix="/translation",
    tags=['Translation']
)

@router.get("/", response_model=List[schemas.TranslationBase])
def get_translations(db: Session = Depends(get_db), current_user: int = Depends(oauth2.get_current_user), limit: int = 10, skip: int = 0, search: Optional[str] = ""):
    translation = db.query(models.Translation).limit(limit).offset(skip).all()
    return translation

@router.post("/csv/")
def get_csv(query:schemas.Query ,response:Response, db: Session = Depends(get_db),current_user: int = Depends(oauth2.get_current_user)):
    response.headers["content-type"] = "application/csv"

    data = db.execute(text(query.query))

    df_data = pd.DataFrame(data)

    stream = io.StringIO()

    df_data.to_csv(stream, index = False, quotechar="}")
    response = StreamingResponse(iter([stream.getvalue()]),
                                 media_type="text/csv"
                                )
    response.headers["Content-Disposition"] = "attachment; filename=export.csv"
    return response
    
