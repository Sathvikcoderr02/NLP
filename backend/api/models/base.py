from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Table, MetaData
from sqlalchemy.orm import relationship
from typing import Dict, Any, List, Optional
import json
from datetime import datetime

Base = declarative_base()
metadata = MetaData()

class BaseMixin:
    """Base mixin for all models with common functionality"""
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert model to dictionary"""
        result = {}
        for column in self.__table__.columns:
            value = getattr(self, column.name)
            if isinstance(value, datetime):
                value = value.isoformat()
            result[column.name] = value
        return result
    
    def to_json(self) -> str:
        """Convert model to JSON string"""
        return json.dumps(self.to_dict(), default=str)

# Association table for many-to-many relationship between documents and employees
document_employee_association = Table(
    'document_employee_association',
    Base.metadata,
    Column('document_id', Integer, ForeignKey('documents.id')),
    Column('employee_id', Integer, ForeignKey('employees.id'))
)

class Document(Base, BaseMixin):
    __tablename__ = 'documents'
    
    id = Column(Integer, primary_key=True, index=True)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(512), nullable=False)
    file_type = Column(String(50), nullable=False)
    file_size = Column(Integer, nullable=False)
    content_type = Column(String(100), nullable=False)
    processed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    employees = relationship("Employee", secondary=document_employee_association, back_populates="documents")

class Employee(Base, BaseMixin):
    __tablename__ = 'employees'
    
    id = Column(Integer, primary_key=True, index=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    department = Column(String(100))
    position = Column(String(100))
    hire_date = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    documents = relationship("Document", secondary=document_employee_association, back_populates="employees")

class QueryHistory(Base, BaseMixin):
    __tablename__ = 'query_history'
    
    id = Column(Integer, primary_key=True, index=True)
    query_text = Column(String(1000), nullable=False)
    query_type = Column(String(50), nullable=False)  # 'sql', 'document', 'hybrid'
    response_time = Column(Float)  # in seconds
    result_count = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)
    user_id = Column(Integer, nullable=True)  # For future user authentication
    
    # Store query results or reference to results
    result_summary = Column(String(500))
    error_message = Column(String(1000))
