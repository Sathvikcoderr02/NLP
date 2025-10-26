from fastapi import APIRouter, HTTPException, UploadFile, File, Depends, BackgroundTasks
from fastapi.responses import JSONResponse
from typing import List, Optional
import os
from pathlib import Path
import uuid
import json
from datetime import datetime
from ....core.config import settings
from ....services.schema_discovery import SchemaDiscovery
from ....services.document_processor import DocumentProcessor
from ....models.ingestion import DatabaseConnection, DocumentUploadResponse, IngestionStatus

router = APIRouter(prefix="/api/ingest", tags=["ingestion"])

# In-memory storage for ingestion status (in production, use a database)
ingestion_status = {}
document_processor = DocumentProcessor(upload_dir=settings.UPLOAD_DIR)

@router.post("/database", response_model=dict)
async def connect_database(connection: DatabaseConnection):
    """
    Connect to a database and analyze its schema.
    
    Args:
        connection: Database connection details
        
    Returns:
        Schema information and connection status
    """
    try:
        # Initialize schema discovery
        schema_discovery = SchemaDiscovery(connection.connection_string)
        
        # Analyze the database schema
        schema = schema_discovery.analyze_database()
        
        # Save schema to file (in production, store in a database)
        schema_file = Path(settings.DATA_DIR) / "schema.json"
        schema_discovery.save_schema_to_file(schema_file)
        
        # Generate ERD
        erd_mermaid = schema_discovery.generate_entity_relationship_diagram('mermaid')
        
        # Update status
        status_id = str(uuid.uuid4())
        ingestion_status[status_id] = {
            "status": "completed",
            "type": "database",
            "start_time": datetime.utcnow().isoformat(),
            "end_time": datetime.utcnow().isoformat(),
            "details": {
                "tables_discovered": len(schema.get('tables', {})),
                "relationships_found": len(schema.get('relationships', [])),
                "schema_file": str(schema_file)
            },
            "error": None
        }
        
        return {
            "status": "success",
            "message": "Database schema analyzed successfully",
            "schema_summary": {
                "tables": list(schema.get('tables', {}).keys()),
                "relationships": [
                    f"{rel['source_table']} → {rel['target_table']}" 
                    for rel in schema.get('relationships', [])
                ]
            },
            "erd": erd_mermaid,
            "status_id": status_id
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Failed to connect to database: {str(e)}"
        )

@router.post("/documents", response_model=DocumentUploadResponse)
async def upload_documents(
    files: List[UploadFile] = File(...),
    background_tasks: BackgroundTasks = None
):
    """
    Upload and process multiple documents.
    
    Args:
        files: List of document files to upload
        
    Returns:
        Upload status and document IDs
    """
    try:
        # Create upload directory if it doesn't exist
        upload_dir = Path(settings.UPLOAD_DIR)
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        # Save files and start processing
        file_paths = []
        job_id = str(uuid.uuid4())
        
        # Initialize status
        ingestion_status[job_id] = {
            "status": "processing",
            "type": "documents",
            "start_time": datetime.utcnow().isoformat(),
            "total_files": len(files),
            "processed_files": 0,
            "successful_files": 0,
            "failed_files": 0,
            "documents": [],
            "error": None
        }
        
        # Process files in background
        if background_tasks:
            background_tasks.add_task(
                process_documents_background,
                files=files,
                upload_dir=upload_dir,
                job_id=job_id
            )
            
            return {
                "status": "processing",
                "message": f"Started processing {len(files)} documents",
                "job_id": job_id,
                "status_url": f"/api/ingest/status/{job_id}"
            }
        else:
            # Process synchronously (for testing)
            return await process_documents_sync(files, upload_dir, job_id)
            
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process documents: {str(e)}"
        )

@router.get("/status/{job_id}", response_model=IngestionStatus)
async def get_ingestion_status(job_id: str):
    """
    Get the status of a document ingestion job.
    
    Args:
        job_id: The ID of the ingestion job
        
    Returns:
        Current status of the ingestion job
    """
    if job_id not in ingestion_status:
        raise HTTPException(status_code=404, detail="Job not found")
        
    status = ingestion_status[job_id]
    
    # Calculate progress if job is still processing
    if status["status"] == "processing" and status["type"] == "documents":
        progress = (status["processed_files"] / status["total_files"]) * 100
        status["progress"] = f"{progress:.1f}%"
    
    return status

# Background task for processing documents
async def process_documents_background(files: List[UploadFile], upload_dir: Path, job_id: str):
    """Process uploaded documents in the background."""
    try:
        file_paths = []
        
        # Save uploaded files
        for file in files:
            try:
                # Create a unique filename
                file_ext = Path(file.filename).suffix
                file_name = f"{uuid.uuid4()}{file_ext}"
                file_path = upload_dir / file_name
                
                # Save the file
                with open(file_path, "wb") as buffer:
                    content = await file.read()
                    buffer.write(content)
                
                file_paths.append(file_path)
                
                # Update status
                ingestion_status[job_id]["processed_files"] += 1
                ingestion_status[job_id]["successful_files"] += 1
                ingestion_status[job_id]["documents"].append({
                    "original_name": file.filename,
                    "saved_as": file_name,
                    "status": "processed",
                    "size": len(content)
                })
                
            except Exception as e:
                ingestion_status[job_id]["processed_files"] += 1
                ingestion_status[job_id]["failed_files"] += 1
                ingestion_status[job_id]["documents"].append({
                    "original_name": file.filename,
                    "status": "failed",
                    "error": str(e)
                })
        
        # Process documents with embeddings
        results = document_processor.process_documents(file_paths)
        
        # Update final status
        ingestion_status[job_id].update({
            "status": "completed",
            "end_time": datetime.utcnow().isoformat(),
            "results": {
                "total_processed": results["total_files"],
                "successful": results["successful"],
                "failed": results["failed"],
                "document_ids": results["document_ids"]
            }
        })
        
    except Exception as e:
        ingestion_status[job_id].update({
            "status": "failed",
            "end_time": datetime.utcnow().isoformat(),
            "error": str(e)
        })

# Synchronous processing for testing
async def process_documents_sync(files: List[UploadFile], upload_dir: Path, job_id: str):
    """Process documents synchronously (for testing)."""
    await process_documents_background(files, upload_dir, job_id)
    return ingestion_status[job_id]
