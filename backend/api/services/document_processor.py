import os
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import magic
from PyPDF2 import PdfReader
import docx
import pandas as pd
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed

logger = logging.getLogger(__name__)

class DocumentProcessor:
    """Service for processing and managing documents with text extraction and embeddings."""
    
    def __init__(self, upload_dir: str = "uploads", embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"):
        """
        Initialize the DocumentProcessor.
        
        Args:
            upload_dir: Directory to store uploaded files
            embedding_model: Name of the SentenceTransformer model to use
        """
        self.upload_dir = Path(upload_dir)
        self.embedding_model_name = embedding_model
        self.embedding_model = None
        self.embedding_dim = 384  # Default for all-MiniLM-L6-v2
        
        # Create upload directory if it doesn't exist
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize document store (in-memory for this example, could be replaced with a database)
        self.documents = {}
        self.document_embeddings = {}
        
        # Initialize the embedding model
        self._load_embedding_model()
    
    def _load_embedding_model(self) -> None:
        """Load the sentence transformer model for generating embeddings."""
        try:
            logger.info(f"Loading embedding model: {self.embedding_model_name}")
            self.embedding_model = SentenceTransformer(self.embedding_model_name)
            # Test the model with a small text to ensure it's loaded
            _ = self.embedding_model.encode("test")
            self.embedding_dim = self.embedding_model.get_sentence_embedding_dimension()
            logger.info(f"Successfully loaded embedding model with dimension: {self.embedding_dim}")
        except Exception as e:
            logger.error(f"Failed to load embedding model: {str(e)}")
            raise RuntimeError(f"Failed to initialize embedding model: {str(e)}")
    
    def process_documents(self, file_paths: List[str], chunk_size: int = 1000, overlap: int = 100) -> Dict[str, Any]:
        """
        Process multiple documents in parallel.
        
        Args:
            file_paths: List of file paths to process
            chunk_size: Maximum size of each text chunk (in characters)
            overlap: Number of characters to overlap between chunks
            
        Returns:
            Dictionary with processing results
        """
        results = {
            'total_files': len(file_paths),
            'successful': 0,
            'failed': 0,
            'errors': [],
            'document_ids': []
        }
        
        with ThreadPoolExecutor() as executor:
            future_to_path = {
                executor.submit(self.process_single_document, path, chunk_size, overlap): path
                for path in file_paths
            }
            
            for future in as_completed(future_to_path):
                path = future_to_path[future]
                try:
                    doc_id, doc_info = future.result()
                    results['document_ids'].append(doc_id)
                    results['successful'] += 1
                except Exception as e:
                    error_msg = f"Failed to process {path}: {str(e)}"
                    logger.error(error_msg)
                    results['errors'].append(error_msg)
                    results['failed'] += 1
        
        return results
    
    def process_single_document(self, file_path: str, chunk_size: int = 1000, overlap: int = 100) -> Tuple[str, Dict[str, Any]]:
        """
        Process a single document file.
        
        Args:
            file_path: Path to the document file
            chunk_size: Maximum size of each text chunk (in characters)
            overlap: Number of characters to overlap between chunks
            
        Returns:
            Tuple of (document_id, document_info)
        """
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        # Generate a unique document ID
        doc_id = self._generate_document_id(file_path)
        
        # Get file metadata
        file_info = {
            'id': doc_id,
            'file_name': file_path.name,
            'file_path': str(file_path.absolute()),
            'file_size': os.path.getsize(file_path),
            'file_type': self._detect_file_type(file_path),
            'created_at': datetime.utcnow().isoformat(),
            'status': 'processing'
        }
        
        try:
            # Extract text from the document
            text = self._extract_text(file_path, file_info['file_type'])
            
            # Split text into chunks
            chunks = self._chunk_text(text, chunk_size, overlap)
            
            # Generate embeddings for each chunk
            chunk_embeddings = self._generate_embeddings(chunks)
            
            # Store document and embeddings
            document = {
                **file_info,
                'chunks': chunks,
                'num_chunks': len(chunks),
                'chunk_embeddings': chunk_embeddings.tolist() if chunk_embeddings is not None else [],
                'status': 'processed',
                'processed_at': datetime.utcnow().isoformat()
            }
            
            self.documents[doc_id] = document
            self.document_embeddings[doc_id] = chunk_embeddings
            
            return doc_id, document
            
        except Exception as e:
            file_info['status'] = 'failed'
            file_info['error'] = str(e)
            self.documents[doc_id] = file_info
            raise
    
    def _detect_file_type(self, file_path: Path) -> str:
        """Detect the MIME type of a file."""
        mime = magic.Magic(mime=True)
        return mime.from_file(str(file_path))
    
    def _extract_text(self, file_path: Path, file_type: str) -> str:
        """Extract text from a document based on its file type."""
        if file_type == 'application/pdf':
            return self._extract_text_from_pdf(file_path)
        elif file_type in ['application/vnd.openxmlformats-officedocument.wordprocessingml.document', 
                          'application/msword']:
            return self._extract_text_from_docx(file_path)
        elif file_type in ['text/plain', 'text/csv', 'text/x-python']:
            return self._extract_text_from_text(file_path)
        elif file_type in ['application/vnd.ms-excel', 
                          'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet']:
            return self._extract_text_from_excel(file_path)
        else:
            raise ValueError(f"Unsupported file type: {file_type}")
    
    def _extract_text_from_pdf(self, file_path: Path) -> str:
        """Extract text from a PDF file."""
        try:
            with open(file_path, 'rb') as f:
                pdf_reader = PdfReader(f)
                text = ""
                for page in pdf_reader.pages:
                    text += page.extract_text() + "\n"
                return text
        except Exception as e:
            raise RuntimeError(f"Failed to extract text from PDF: {str(e)}")
    
    def _extract_text_from_docx(self, file_path: Path) -> str:
        """Extract text from a Word document."""
        try:
            doc = docx.Document(file_path)
            return "\n".join([paragraph.text for paragraph in doc.paragraphs])
        except Exception as e:
            raise RuntimeError(f"Failed to extract text from Word document: {str(e)}")
    
    def _extract_text_from_text(self, file_path: Path) -> str:
        """Extract text from a plain text file."""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                return f.read()
        except Exception as e:
            raise RuntimeError(f"Failed to read text file: {str(e)}")
    
    def _extract_text_from_excel(self, file_path: Path) -> str:
        """Extract text from an Excel file."""
        try:
            # Read all sheets
            excel_file = pd.ExcelFile(file_path)
            text_parts = []
            
            for sheet_name in excel_file.sheet_names:
                df = pd.read_excel(excel_file, sheet_name=sheet_name)
                # Convert all columns to string and join with spaces
                text_parts.append(f"--- Sheet: {sheet_name} ---\n")
                text_parts.append(df.astype(str).agg(' '.join, axis=1).str.cat(sep='\n'))
            
            return "\n".join(text_parts)
        except Exception as e:
            raise RuntimeError(f"Failed to extract text from Excel file: {str(e)}")
    
    def _chunk_text(self, text: str, chunk_size: int, overlap: int) -> List[Dict[str, Any]]:
        """
        Split text into overlapping chunks with metadata.
        
        Args:
            text: The text to split
            chunk_size: Maximum size of each chunk (in characters)
            overlap: Number of characters to overlap between chunks
            
        Returns:
            List of chunk dictionaries with text and metadata
        """
        if not text.strip():
            return []
        
        # Simple splitting by sentences for better context preservation
        sentences = re.split(r'(?<=[.!?])\s+', text)
        
        chunks = []
        current_chunk = []
        current_length = 0
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
                
            sentence_length = len(sentence)
            
            # If adding this sentence would exceed the chunk size (and we have content)
            if current_chunk and current_length + sentence_length > chunk_size:
                # Save the current chunk
                chunk_text = ' '.join(current_chunk)
                chunks.append({
                    'text': chunk_text,
                    'start_char': len(' '.join(chunks[-1]['text'])) if chunks else 0,
                    'end_char': len(chunk_text) + (chunks[-1]['end_char'] if chunks else 0),
                    'num_tokens': len(chunk_text.split())  # Simple token count
                })
                
                # Start a new chunk with overlap
                overlap_start = max(0, len(current_chunk) - overlap // 20)  # Rough estimate
                current_chunk = current_chunk[overlap_start:]
                current_length = len(' '.join(current_chunk))
            
            current_chunk.append(sentence)
            current_length += sentence_length + 1  # +1 for the space
        
        # Add the last chunk if not empty
        if current_chunk:
            chunk_text = ' '.join(current_chunk)
            chunks.append({
                'text': chunk_text,
                'start_char': len(' '.join(chunks[-1]['text'])) if chunks else 0,
                'end_char': len(chunk_text) + (chunks[-1]['end_char'] if chunks else 0),
                'num_tokens': len(chunk_text.split())
            })
        
        return chunks
    
    def _generate_embeddings(self, chunks: List[Dict[str, Any]], batch_size: int = 32) -> np.ndarray:
        """
        Generate embeddings for text chunks.
        
        Args:
            chunks: List of chunk dictionaries with 'text' field
            batch_size: Number of chunks to process in each batch
            
        Returns:
            Numpy array of embeddings (num_chunks x embedding_dim)
        """
        if not chunks:
            return np.array([])
        
        texts = [chunk['text'] for chunk in chunks]
        
        try:
            # Process in batches to avoid memory issues
            embeddings = []
            for i in range(0, len(texts), batch_size):
                batch = texts[i:i+batch_size]
                batch_embeddings = self.embedding_model.encode(
                    batch,
                    convert_to_numpy=True,
                    show_progress_bar=False,
                    normalize_embeddings=True
                )
                embeddings.append(batch_embeddings)
            
            return np.vstack(embeddings)
            
        except Exception as e:
            logger.error(f"Failed to generate embeddings: {str(e)}")
            raise RuntimeError(f"Failed to generate embeddings: {str(e)}")
    
    def _generate_document_id(self, file_path: Path) -> str:
        """Generate a unique ID for a document based on its content and metadata."""
        # Use a combination of file path, size, and modification time to generate a unique ID
        file_stat = file_path.stat()
        unique_str = f"{file_path.absolute()}:{file_stat.st_size}:{file_stat.st_mtime}"
        return hashlib.sha256(unique_str.encode('utf-8')).hexdigest()
    
    def search_documents(self, query: str, top_k: int = 5, threshold: float = 0.6) -> List[Dict[str, Any]]:
        """
        Search for documents similar to the query.
        
        Args:
            query: Search query text
            top_k: Maximum number of results to return
            threshold: Minimum similarity score (0-1) for results
            
        Returns:
            List of matching documents with similarity scores
        """
        if not self.documents:
            return []
        
        # Generate query embedding
        try:
            query_embedding = self.embedding_model.encode(
                query,
                convert_to_numpy=True,
                show_progress_bar=False,
                normalize_embeddings=True
            ).reshape(1, -1)
        except Exception as e:
            logger.error(f"Failed to generate query embedding: {str(e)}")
            return []
        
        # Calculate similarity with each document's chunks
        results = []
        for doc_id, doc_info in self.documents.items():
            if 'chunk_embeddings' not in doc_info or not doc_info['chunk_embeddings']:
                continue
                
            # Convert to numpy array if it's a list
            chunk_embeddings = np.array(doc_info['chunk_embeddings'])
            
            # Calculate cosine similarity
            similarities = cosine_similarity(query_embedding, chunk_embeddings)[0]
            
            # Get the best matching chunk
            best_chunk_idx = np.argmax(similarities)
            best_score = similarities[best_chunk_idx]
            
            if best_score >= threshold:
                results.append({
                    'document_id': doc_id,
                    'document_name': doc_info['file_name'],
                    'score': float(best_score),
                    'best_chunk': doc_info['chunks'][best_chunk_idx],
                    'document_info': {k: v for k, v in doc_info.items() 
                                    if k not in ['chunks', 'chunk_embeddings']}
                })
        
        # Sort by score (highest first) and return top-k results
        results.sort(key=lambda x: x['score'], reverse=True)
        return results[:top_k]
    
    def get_document(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a document by its ID."""
        return self.documents.get(doc_id)
    
    def delete_document(self, doc_id: str) -> bool:
        """Delete a document and its embeddings."""
        if doc_id in self.documents:
            del self.documents[doc_id]
            if doc_id in self.document_embeddings:
                del self.document_embeddings[doc_id]
            return True
        return False
    
    def save_document_store(self, file_path: str) -> None:
        """Save the document store to a file."""
        data = {
            'documents': self.documents,
            'document_embeddings': {
                doc_id: emb.tolist() 
                for doc_id, emb in self.document_embeddings.items()
            },
            'metadata': {
                'embedding_model': self.embedding_model_name,
                'saved_at': datetime.utcnow().isoformat()
            }
        }
        
        with open(file_path, 'w') as f:
            json.dump(data, f, indent=2)
    
    @classmethod
    def load_document_store(cls, file_path: str, embedding_model: str = None) -> 'DocumentProcessor':
        """Load a document store from a file."""
        with open(file_path, 'r') as f:
            data = json.load(f)
        
        # Use the saved model name or the provided one
        model_name = data.get('metadata', {}).get('embedding_model', embedding_model)
        if not model_name:
            raise ValueError("No embedding model specified in the saved data or as argument")
        
        processor = cls(embedding_model=model_name)
        processor.documents = data['documents']
        processor.document_embeddings = {
            doc_id: np.array(emb) 
            for doc_id, emb in data['document_embeddings'].items()
        }
        
        return processor
