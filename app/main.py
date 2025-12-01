from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List
import re

from . import crud, schemas, models, distribution
from .database import engine, get_db


# Создаем таблицы
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Мини-CRM распределения лидов",
    description="Система распределения лидов между операторами по источникам",
    version="1.0.0"
)

# Добавляем middleware для CORS и кодировки
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Простая валидация email
def validate_email(email: str) -> bool:
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))

@app.get("/")
def read_root():
    return {"message": "Мини-CRM распределения лидов"}


# Операторы
@app.post("/operators/", response_model=schemas.Operator, status_code=status.HTTP_201_CREATED)
def create_operator(operator: schemas.OperatorCreate, db: Session = Depends(get_db)):
    # Валидация email
    if not validate_email(operator.email):
        raise HTTPException(
            status_code=400,
            detail="Некорректный формат email"
        )

    # Проверяем уникальность email
    existing_operator = db.query(models.Operator).filter(
        models.Operator.email == operator.email
    ).first()

    if existing_operator:
        raise HTTPException(
            status_code=400,
            detail="Оператор с таким email уже существует"
        )
    return crud.create_operator(db=db, operator=operator)


@app.get("/operators/", response_model=List[schemas.Operator])
def read_operators(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    operators = crud.get_operators(db, skip=skip, limit=limit)
    return operators


@app.get("/operators/{operator_id}", response_model=schemas.Operator)
def read_operator(operator_id: int, db: Session = Depends(get_db)):
    db_operator = crud.get_operator(db, operator_id=operator_id)
    if db_operator is None:
        raise HTTPException(status_code=404, detail="Оператор не найден")
    return db_operator


@app.put("/operators/{operator_id}", response_model=schemas.Operator)
def update_operator(operator_id: int, operator_update: schemas.OperatorUpdate, db: Session = Depends(get_db)):
    # Валидация email если он обновляется
    if operator_update.email and not validate_email(operator_update.email):
        raise HTTPException(
            status_code=400,
            detail="Некорректный формат email"
        )

    db_operator = crud.update_operator(db, operator_id=operator_id, operator_update=operator_update)
    if db_operator is None:
        raise HTTPException(status_code=404, detail="Оператор не найден")
    return db_operator


@app.delete("/operators/{operator_id}")
def delete_operator(operator_id: int, db: Session = Depends(get_db)):
    db_operator = crud.delete_operator(db, operator_id=operator_id)
    if db_operator is None:
        raise HTTPException(status_code=404, detail="Оператор не найден")
    return {"message": "Оператор удален"}


# Источники
@app.post("/sources/", response_model=schemas.Source, status_code=status.HTTP_201_CREATED)
def create_source(source: schemas.SourceCreate, db: Session = Depends(get_db)):
    db_source = crud.get_source_by_bot_id(db, bot_id=source.bot_id)
    if db_source:
        raise HTTPException(
            status_code=400,
            detail="Источник с таким bot_id уже существует"
        )
    return crud.create_source(db=db, source=source)


@app.get("/sources/", response_model=List[schemas.Source])
def read_sources(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    sources = crud.get_sources(db, skip=skip, limit=limit)
    return sources


@app.post("/sources/{source_id}/weights/")
def set_source_weights(
        source_id: int,
        weights: List[schemas.OperatorSourceWeightCreate],
        db: Session = Depends(get_db)
):
    # Проверяем существование источника
    source = crud.get_source(db, source_id=source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Источник не найден")

    # Проверяем существование операторов
    for weight in weights:
        operator = crud.get_operator(db, operator_id=weight.operator_id)
        if not operator:
            raise HTTPException(
                status_code=404,
                detail=f"Оператор с ID {weight.operator_id} не найден"
            )

    crud.set_operator_weights(db, source_id=source_id, weights=weights)
    return {"message": "Веса успешно установлены"}


@app.get("/sources/{source_id}/weights/", response_model=List[schemas.OperatorSourceWeight])
def get_source_weights(source_id: int, db: Session = Depends(get_db)):
    weights = crud.get_operator_weights(db, source_id=source_id)
    return weights


# Лиды
@app.get("/leads/", response_model=List[schemas.Lead])
def read_leads(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    leads = crud.get_leads(db, skip=skip, limit=limit)
    return leads


@app.get("/leads/{lead_id}/contacts/", response_model=List[schemas.Contact])
def read_lead_contacts(lead_id: int, db: Session = Depends(get_db)):
    contacts = crud.get_lead_contacts(db, lead_id=lead_id)
    return contacts


# Обращения
@app.post("/contacts/", response_model=schemas.Contact)
def create_contact(contact: schemas.ContactCreate, db: Session = Depends(get_db)):
    distributor = distribution.LeadDistributor(db)

    try:
        contact_data = contact.dict()
        contact_obj, operator = distributor.distribute_contact(contact_data)

        if not operator:
            raise HTTPException(
                status_code=409,
                detail="Нет доступных операторов для обработки обращения"
            )

        return contact_obj
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при создании обращения: {str(e)}")


@app.get("/contacts/", response_model=List[schemas.Contact])
def read_contacts(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    contacts = crud.get_contacts(db, skip=skip, limit=limit)
    return contacts


@app.get("/contacts/{contact_id}", response_model=schemas.Contact)
def read_contact(contact_id: int, db: Session = Depends(get_db)):
    contact = crud.get_contact_with_details(db, contact_id=contact_id)
    if contact is None:
        raise HTTPException(status_code=404, detail="Обращение не найдено")
    return contact


# Статистика
@app.get("/stats/distribution/", response_model=List[schemas.DistributionStats])
def get_distribution_stats(db: Session = Depends(get_db)):
    stats = crud.get_distribution_stats(db)
    return stats


# Health check
@app.get("/health/")
def health_check():
    return {"status": "healthy"}