"""Isolated HTTP preview; no lifespan DDL/seeding or project DB writes."""
import os
import src.models
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.core.database import engine,get_db
from src.routes.api_router import api_router
import uvicorn

database=os.environ['SUPPLIER_TEST_DATABASE']
assert database.startswith('milano_supplier_test_')
target=create_engine(engine.url.set(database=database))
app=FastAPI()
app.add_middleware(CORSMiddleware,allow_origins=['http://localhost:5174','http://127.0.0.1:5174'],allow_credentials=True,allow_methods=['*'],allow_headers=['*'])
def test_db():
    with Session(target) as db:yield db
app.dependency_overrides[get_db]=test_db
app.include_router(api_router)
uvicorn.run(app,host='0.0.0.0',port=18080,lifespan='off')
