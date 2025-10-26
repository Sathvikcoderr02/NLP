from fastapi import APIRouter, HTTPException, Depends
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from pydantic import BaseModel
import logging
from ....services.query_engine import QueryEngine
from ....core.config import settings
from ....models.query import QueryRequest, QueryResponse, QueryHistoryItem

router = APIRouter(prefix="/api/query", tags=["query"]
)

# Initialize query engine with database connection
query_engine = QueryEngine(db_connection_string=settings.DATABASE_URL)

# In-memory query history (in production, use a database)
query_history: Dict[str, Dict] = {}

class QueryRequest(BaseModel):
    """Request model for query endpoint."""
    query: str
    user_id: Optional[str] = None
    use_cache: bool = True

class QueryResponse(BaseModel):
    """Response model for query endpoint."""
    query: str
    query_type: str
    results: List[Dict[str, Any]]
    metadata: Dict[str, Any]
    execution_time_ms: float
    timestamp: str
    cached: bool = False
    error: Optional[str] = None

class QueryHistoryItem(BaseModel):
    """Model for query history items."""
    query: str
    query_type: str
    timestamp: str
    execution_time_ms: float
    result_count: int
    user_id: Optional[str] = None

@router.post("", response_model=QueryResponse)
async def process_query(request: QueryRequest):
    """
    Process a natural language query and return results.
    
    Args:
        request: Query request containing the natural language query
        
    Returns:
        Query results with metadata
    """
    start_time = datetime.utcnow()
    
    try:
        # Process the query
        result = query_engine.process_query(
            query=request.query,
            user_id=request.user_id
        )
        
        # Calculate execution time
        execution_time_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
        
        # Format the response
        response = {
            "query": request.query,
            "query_type": result.get("query_type", "unknown"),
            "results": result.get("results", []),
            "metadata": {
                "execution_time_ms": execution_time_ms,
                "result_count": len(result.get("results", [])),
                "cache_hit": result.get("cached", False),
                "query_type": result.get("query_type", "unknown"),
                "timestamp": datetime.utcnow().isoformat()
            },
            "execution_time_ms": execution_time_ms,
            "timestamp": datetime.utcnow().isoformat(),
            "cached": result.get("cached", False)
        }
        
        # Add to query history
        history_id = str(len(query_history) + 1)
        query_history[history_id] = {
            "query": request.query,
            "query_type": result.get("query_type", "unknown"),
            "timestamp": datetime.utcnow().isoformat(),
            "execution_time_ms": execution_time_ms,
            "result_count": len(result.get("results", [])),
            "user_id": request.user_id,
            "response": response
        }
        
        return response
        
    except Exception as e:
        error_msg = f"Error processing query: {str(e)}"
        logger.error(error_msg, exc_info=True)
        
        return {
            "query": request.query,
            "query_type": "error",
            "results": [],
            "metadata": {
                "error": error_msg,
                "execution_time_ms": (datetime.utcnow() - start_time).total_seconds() * 1000,
                "timestamp": datetime.utcnow().isoformat()
            },
            "execution_time_ms": (datetime.utcnow() - start_time).total_seconds() * 1000,
            "timestamp": datetime.utcnow().isoformat(),
            "error": error_msg
        }

@router.get("/history", response_model=List[QueryHistoryItem])
async def get_query_history(
    user_id: Optional[str] = None,
    limit: int = 50,
    days: int = 7
):
    """
    Get query history, optionally filtered by user and time range.
    
    Args:
        user_id: Optional user ID to filter by
        limit: Maximum number of history items to return
        days: Number of days of history to return
        
    Returns:
        List of query history items
    """
    try:
        # Calculate cutoff date
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        # Filter history
        filtered_history = [
            {
                "query": item["query"],
                "query_type": item["query_type"],
                "timestamp": item["timestamp"],
                "execution_time_ms": item["execution_time_ms"],
                "result_count": item["result_count"],
                "user_id": item.get("user_id")
            }
            for item in query_history.values()
            if (user_id is None or item.get("user_id") == user_id) and 
               datetime.fromisoformat(item["timestamp"].replace('Z', '+00:00')) >= cutoff_date
        ]
        
        # Sort by timestamp (newest first) and limit results
        filtered_history.sort(key=lambda x: x["timestamp"], reverse=True)
        
        return filtered_history[:limit]
        
    except Exception as e:
        error_msg = f"Error retrieving query history: {str(e)}"
        logger.error(error_msg, exc_info=True)
        raise HTTPException(status_code=500, detail=error_msg)

@router.get("/suggestions", response_model=List[str])
async def get_query_suggestions(query: str, limit: int = 5):
    """
    Get query suggestions based on the current input.
    
    Args:
        query: Partial query input
        limit: Maximum number of suggestions to return
        
    Returns:
        List of suggested queries
    """
    try:
        # Simple implementation - in a real app, this would use more sophisticated NLP
        common_queries = [
            "How many employees do we have?",
            "Show me all employees in the Engineering department",
            "What's the average salary by department?",
            "List employees hired in the last 6 months",
            "Who are the top 5 highest paid employees?",
            "Show me employees with Python skills",
            "Which department has the most employees?",
            "List employees who joined this year",
            "Show me the organizational chart",
            "What's the employee turnover rate?"
        ]
        
        # Filter and rank suggestions
        query_lower = query.lower()
        suggestions = [
            q for q in common_queries 
            if query_lower in q.lower()
        ][:limit]
        
        # If no matches, return most common queries
        if not suggestions and query:
            return common_queries[:limit]
            
        return suggestions
        
    except Exception as e:
        error_msg = f"Error generating query suggestions: {str(e)}"
        logger.error(error_msg, exc_info=True)
        return []

@router.get("/explain/{query_id}", response_model=Dict[str, Any])
async def explain_query(query_id: str):
    """
    Explain how a query was processed.
    
    Args:
        query_id: ID of the query to explain
        
    Returns:
        Explanation of how the query was processed
    """
    if query_id not in query_history:
        raise HTTPException(status_code=404, detail="Query not found in history")
    
    try:
        query_data = query_history[query_id]
        
        # In a real implementation, this would provide more detailed explanation
        return {
            "query": query_data["query"],
            "query_type": query_data["query_type"],
            "execution_time_ms": query_data["execution_time_ms"],
            "result_count": query_data["result_count"],
            "explanation": {
                "steps": [
                    "Parsed natural language query",
                    f"Identified query type: {query_data['query_type']}",
                    "Generated and optimized query execution plan",
                    "Retrieved and formatted results"
                ],
                "optimizations_applied": [
                    "Used cached results" if query_data.get("cached") else "No cache hit",
                    "Applied query optimization rules",
                    "Used appropriate indexes"
                ]
            },
            "timestamp": query_data["timestamp"]
        }
        
    except Exception as e:
        error_msg = f"Error explaining query: {str(e)}"
        logger.error(error_msg, exc_info=True)
        raise HTTPException(status_code=500, detail=error_msg)
