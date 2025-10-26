from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, List, Any, Optional
import json
from pathlib import Path
from ....services.schema_discovery import SchemaDiscovery
from ....core.config import settings
from ....models.schema import TableInfo, RelationshipInfo, SchemaInfo

router = APIRouter(prefix="/api/schema", tags=["schema"])

# Initialize schema discovery
schema_discovery = SchemaDiscovery(settings.DATABASE_URL)

@router.get("", response_model=SchemaInfo)
async def get_schema():
    """
    Get the current database schema.
    
    Returns:
        The complete database schema information
    """
    try:
        # Load schema from file if it exists
        schema_file = Path(settings.DATA_DIR) / "schema.json"
        if schema_file.exists():
            with open(schema_file, 'r') as f:
                schema = json.load(f)
        else:
            # Analyze the database if no schema file exists
            schema = schema_discovery.analyze_database()
            
            # Save schema to file
            schema_file.parent.mkdir(parents=True, exist_ok=True)
            with open(schema_file, 'w') as f:
                json.dump(schema, f, indent=2)
        
        # Format the response
        return {
            "tables": [
                {
                    "name": table_name,
                    "columns": [
                        {
                            "name": col["name"],
                            "type": col["type"],
                            "nullable": col["nullable"],
                            "primary_key": col.get("primary_key", False)
                        }
                        for col in table_info["columns"]
                    ],
                    "primary_key": table_info.get("primary_key", []),
                    "row_count": table_info.get("row_count", 0),
                    "description": self._infer_table_description(table_name, table_info)
                }
                for table_name, table_info in schema["tables"].items()
            ],
            "relationships": [
                {
                    "source_table": rel["source_table"],
                    "source_columns": rel["source_columns"],
                    "target_table": rel["target_table"],
                    "target_columns": rel["target_columns"],
                    "constraint_name": rel.get("constraint_name", ""),
                    "is_inferred": rel.get("is_inferred", False)
                }
                for rel in schema.get("relationships", [])
            ],
            "database_type": schema.get("database_type", "unknown"),
            "database_version": schema.get("database_version", "unknown"),
            "last_updated": schema.get("analyzed_at", "unknown")
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve schema: {str(e)}"
        )

@router.get("/tables", response_model=List[str])
async def list_tables():
    """
    List all tables in the database.
    
    Returns:
        List of table names
    """
    try:
        schema = schema_discovery.analyze_database()
        return list(schema["tables"].keys())
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to list tables: {str(e)}"
        )

@router.get("/tables/{table_name}", response_model=TableInfo)
async def get_table_info(table_name: str):
    """
    Get detailed information about a specific table.
    
    Args:
        table_name: Name of the table
        
    Returns:
        Table information including columns and relationships
    """
    try:
        schema = schema_discovery.analyze_database()
        
        if table_name not in schema["tables"]:
            raise HTTPException(status_code=404, detail=f"Table '{table_name}' not found")
        
        table_info = schema["tables"][table_name]
        
        # Find relationships involving this table
        relationships = []
        for rel in schema.get("relationships", []):
            if rel["source_table"] == table_name or rel["target_table"] == table_name:
                relationships.append(rel)
        
        return {
            "name": table_name,
            "columns": table_info["columns"],
            "primary_key": table_info.get("primary_key", []),
            "row_count": table_info.get("row_count", 0),
            "relationships": relationships,
            "description": self._infer_table_description(table_name, table_info)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get table info: {str(e)}"
        )

@router.get("/erd", response_model=Dict[str, str])
async def get_erd(format: str = "mermaid"):
    """
    Generate an Entity-Relationship Diagram (ERD) for the database.
    
    Args:
        format: Output format ('mermaid' or 'plantuml')
        
    Returns:
        ERD in the specified format
    """
    try:
        if format not in ["mermaid", "plantuml"]:
            raise HTTPException(
                status_code=400,
                detail="Unsupported format. Use 'mermaid' or 'plantuml'."
            )
            
        erd = schema_discovery.generate_entity_relationship_diagram(format)
        return {"erd": erd, "format": format}
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate ERD: {str(e)}"
        )

@router.get("/relationships", response_model=List[RelationshipInfo])
async def get_relationships():
    """
    Get all relationships in the database.
    
    Returns:
        List of relationships between tables
    """
    try:
        schema = schema_discovery.analyze_database()
        return schema.get("relationships", [])
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get relationships: {str(e)}"
        )

def _infer_table_description(self, table_name: str, table_info: Dict) -> str:
    """
    Infer a human-readable description of a table based on its name and structure.
    
    Args:
        table_name: Name of the table
        table_info: Table information dictionary
        
    Returns:
        Inferred description of the table
    """
    # Simple inference based on table name and columns
    table_name_lower = table_name.lower()
    columns = [col["name"].lower() for col in table_info["columns"]]
    
    # Common patterns
    if any(term in table_name_lower for term in ["employee", "staff", "personnel"]):
        return "Stores employee or staff information"
    elif "department" in table_name_lower:
        return "Represents organizational departments or teams"
    elif any(term in table_name_lower for term in ["salary", "compensation"]):
        return "Contains salary or compensation information"
    elif any(term in table_name_lower for term in ["document", "file", "resume"]):
        return "Stores document or file information"
    elif any(term in table_name_lower for term in ["log", "history", "audit"]):
        return "Tracks historical or audit information"
    
    # Infer from columns
    if "created_at" in columns and "updated_at" in columns:
        return f"Tracks {table_name.replace('_', ' ')} information with timestamps"
    
    return f"Table containing {table_name.replace('_', ' ')} data"
