from typing import Dict, List, Any, Optional
from sqlalchemy import create_engine, inspect, MetaData, Table
from sqlalchemy.engine import Engine
from sqlalchemy.engine.reflection import Inspector
from sqlalchemy.exc import SQLAlchemyError
import logging
from pathlib import Path
import json

logger = logging.getLogger(__name__)

class SchemaDiscovery:
    """Service for discovering and analyzing database schemas."""
    
    def __init__(self, connection_string: str = None):
        self.connection_string = connection_string
        self.engine = None
        self.metadata = MetaData()
        self.inspector = None
        
        if connection_string:
            self.connect(connection_string)
    
    def connect(self, connection_string: str) -> bool:
        """Establish a database connection."""
        try:
            self.connection_string = connection_string
            self.engine = create_engine(connection_string, pool_pre_ping=True)
            self.inspector = inspect(self.engine)
            # Test the connection
            with self.engine.connect() as conn:
                conn.execute("SELECT 1")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to database: {str(e)}")
            self.engine = None
            self.inspector = None
            raise ValueError(f"Failed to connect to database: {str(e)}")
    
    def analyze_database(self) -> Dict[str, Any]:
        """
        Analyze the connected database and return schema information.
        
        Returns:
            Dict containing schema information including tables, columns, and relationships.
        """
        if not self.engine:
            raise ValueError("No database connection established. Call connect() first.")
        
        try:
            schema_info = {
                'tables': {},
                'relationships': [],
                'database_type': self.engine.dialect.name,
                'database_version': self.engine.dialect.server_version_info
            }
            
            # Get all table names
            table_names = self.inspector.get_table_names()
            
            for table_name in table_names:
                # Get table information
                columns = []
                for column in self.inspector.get_columns(table_name):
                    columns.append({
                        'name': column['name'],
                        'type': str(column['type']),
                        'nullable': column['nullable'],
                        'default': str(column.get('default', '')),
                        'primary_key': column.get('primary_key', False)
                    })
                
                # Get primary key information
                pk_columns = self.inspector.get_pk_constraint(table_name).get('constrained_columns', [])
                
                # Get foreign key information
                fk_constraints = []
                for fk in self.inspector.get_foreign_keys(table_name):
                    fk_constraints.append({
                        'name': fk.get('name', ''),
                        'constrained_columns': fk.get('constrained_columns', []),
                        'referred_table': fk.get('referred_table', ''),
                        'referred_columns': fk.get('referred_columns', [])
                    })
                    
                    # Add to relationships
                    for col, ref_col in zip(fk['constrained_columns'], fk['referred_columns']):
                        schema_info['relationships'].append({
                            'source_table': table_name,
                            'source_column': col,
                            'target_table': fk['referred_table'],
                            'target_column': ref_col,
                            'constraint_name': fk.get('name', '')
                        })
                
                # Get index information
                indexes = []
                for index in self.inspector.get_indexes(table_name):
                    indexes.append({
                        'name': index.get('name', ''),
                        'columns': index.get('column_names', []),
                        'unique': index.get('unique', False),
                        'type': index.get('type', '')
                    })
                
                # Add table to schema info
                schema_info['tables'][table_name] = {
                    'columns': columns,
                    'primary_key': pk_columns,
                    'foreign_keys': fk_constraints,
                    'indexes': indexes,
                    'row_count': self._get_table_row_count(table_name)
                }
            
            # Infer potential relationships based on column names
            self._infer_relationships(schema_info)
            
            return schema_info
            
        except SQLAlchemyError as e:
            logger.error(f"Error analyzing database schema: {str(e)}")
            raise ValueError(f"Failed to analyze database schema: {str(e)}")
    
    def _get_table_row_count(self, table_name: str) -> int:
        """Get the number of rows in a table."""
        try:
            with self.engine.connect() as conn:
                # Use SQLAlchemy text() to safely handle table names
                from sqlalchemy import text
                result = conn.execute(text(f"SELECT COUNT(*) FROM \"{table_name}\""))
                return result.scalar() or 0
        except Exception as e:
            logger.warning(f"Could not get row count for table {table_name}: {str(e)}")
            return -1  # Return -1 if count cannot be determined
    
    def _infer_relationships(self, schema_info: Dict[str, Any]) -> None:
        """Infer potential relationships based on column naming patterns."""
        tables = list(schema_info['tables'].keys())
        
        for table_name, table_info in schema_info['tables'].items():
            for column in table_info['columns']:
                col_name = column['name'].lower()
                
                # Check for common foreign key naming patterns
                if col_name.endswith('_id'):
                    potential_ref_table = col_name[:-3]  # Remove _id suffix
                    
                    # Check if there's a table that matches or is a plural/singular form
                    for ref_table in tables:
                        if (ref_table.lower() == potential_ref_table or 
                            ref_table.lower() == f"{potential_ref_table}s" or
                            ref_table.lower() == f"{potential_ref_table}es"):
                            
                            # Check if this relationship isn't already defined
                            rel_exists = any(
                                rel['source_table'] == table_name and 
                                rel['source_column'] == column['name']
                                for rel in schema_info['relationships']
                            )
                            
                            if not rel_exists:
                                schema_info['relationships'].append({
                                    'source_table': table_name,
                                    'source_column': column['name'],
                                    'target_table': ref_table,
                                    'target_column': 'id',  # Assuming standard primary key
                                    'constraint_name': f'inferred_fk_{table_name}_{column["name"]}',
                                    'inferred': True
                                })
    
    def map_natural_language_to_schema(self, query: str, schema: Dict[str, Any]) -> Dict[str, Any]:
        """
        Map natural language terms to actual database schema elements.
        
        Args:
            query: Natural language query
            schema: Schema information from analyze_database()
            
        Returns:
            Dictionary mapping natural language terms to schema elements
        """
        # This is a simplified implementation. In a real application, you would use
        # NLP techniques to map natural language to schema elements.
        
        query = query.lower()
        mappings = {
            'tables': {},
            'columns': {},
            'values': {}
        }
        
        # Simple keyword matching (this would be enhanced with NLP in production)
        table_aliases = {
            'employee': 'employees',
            'staff': 'employees',
            'worker': 'employees',
            'department': 'departments',
            'dept': 'departments',
            'division': 'departments',
            'document': 'documents',
            'file': 'documents',
            'salary': 'salaries',
            'pay': 'salaries',
            'compensation': 'salaries'
        }
        
        column_aliases = {
            'name': ['first_name', 'last_name', 'full_name'],
            'first name': 'first_name',
            'last name': 'last_name',
            'full name': ['first_name', 'last_name'],
            'email': 'email',
            'email address': 'email',
            'phone': 'phone_number',
            'mobile': 'mobile_number',
            'position': 'job_title',
            'job': 'job_title',
            'title': 'job_title',
            'dept': 'department_id',
            'department': 'department_id',
            'hire date': 'hire_date',
            'start date': 'start_date',
            'salary': 'amount',
            'pay': 'amount',
            'compensation': 'amount',
            'file name': 'file_name',
            'document type': 'document_type',
            'created at': 'created_at',
            'updated at': 'updated_at'
        }
        
        # Find matching tables
        for term, table in table_aliases.items():
            if term in query:
                if isinstance(table, list):
                    for t in table:
                        if t in schema['tables']:
                            mappings['tables'][term] = t
                elif table in schema['tables']:
                    mappings['tables'][term] = table
        
        # Find matching columns
        for term, column in column_aliases.items():
            if term in query:
                if isinstance(column, list):
                    for c in column:
                        # Check if column exists in any table
                        for table_name, table_info in schema['tables'].items():
                            if c in [col['name'] for col in table_info['columns']]:
                                if term not in mappings['columns']:
                                    mappings['columns'][term] = []
                                mappings['columns'][term].append({
                                    'table': table_name,
                                    'column': c
                                })
                else:
                    # Check if column exists in any table
                    for table_name, table_info in schema['tables'].items():
                        if column in [col['name'] for col in table_info['columns']]:
                            if term not in mappings['columns']:
                                mappings['columns'][term] = []
                            mappings['columns'][term].append({
                                'table': table_name,
                                'column': column
                            })
        
        return mappings
    
    def generate_entity_relationship_diagram(self, output_format: str = 'mermaid') -> str:
        """
        Generate an entity-relationship diagram for the database schema.
        
        Args:
            output_format: Output format ('mermaid' or 'plantuml')
            
        Returns:
            String containing the diagram in the specified format
        """
        if not hasattr(self, 'schema'):
            self.schema = self.analyze_database()
        
        if output_format == 'mermaid':
            return self._generate_mermaid_erd()
        elif output_format == 'plantuml':
            return self._generate_plantuml_erd()
        else:
            raise ValueError(f"Unsupported output format: {output_format}")
    
    def _generate_mermaid_erd(self) -> str:
        """Generate a Mermaid.js ERD diagram."""
        erd = ["erDiagram"]
        
        # Add entities (tables)
        for table_name, table_info in self.schema['tables'].items():
            # Start table definition
            table_def = [f"    {table_name} {{"]
            
            # Add columns
            for col in table_info['columns']:
                col_type = col['type'].split('(')[0]  # Simplify type for display
                pk = "PK" if col['name'] in table_info['primary_key'] else ""
                fk = ""
                
                # Check if this column is a foreign key
                for rel in self.schema['relationships']:
                    if rel['source_table'] == table_name and rel['source_column'] == col['name']:
                        fk = f"FK({rel['target_table']})"
                        break
                
                constraints = ", ".join(filter(None, [pk, fk]))
                if constraints:
                    constraints = f" {constraints}"
                
                nullable = "" if col['nullable'] else " NOT NULL"
                table_def.append(f"        {col['name']} {col_type}{nullable}{constraints}")
            
            # Close table definition
            table_def.append("    }")
            erd.append("\n".join(table_def))
        
        # Add relationships
        for rel in self.schema['relationships']:
            source = rel['source_table']
            target = rel['target_table']
            source_col = rel['source_column']
            target_col = rel['target_column']
            
            # Determine cardinality (simplified)
            # In a real implementation, you'd analyze the actual constraints
            cardinality = " ||--o{ "  # One-to-many by default
            
            erd.append(f"    {source} {cardinality} {target} : "
                      f"{source}.{source_col} = {target}.{target_col}")
        
        return "\n".join(erd)
    
    def _generate_plantuml_erd(self) -> str:
        """Generate a PlantUML ERD diagram."""
        erd = ["@startuml", "' Enable ERD notation", "skinparam linetype ortho", ""]
        
        # Add entities (tables)
        for table_name, table_info in self.schema['tables'].items():
            # Start table definition
            erd.append(f"entity \"{table_name}\" {{ ")
            
            # Add primary key columns first
            for col in table_info['columns']:
                if col['name'] in table_info['primary_key']:
                    col_type = col['type'].split('(')[0]
                    erd.append(f"  * {col['name']} : {col_type}")
            
            # Add other columns
            for col in table_info['columns']:
                if col['name'] not in table_info['primary_key']:
                    col_type = col['type'].split('(')[0]
                    nullable = "" if col['nullable'] else " NOT NULL"
                    erd.append(f"  - {col['name']} : {col_type}{nullable}")
            
            # Close table definition
            erd.append("}")
            erd.append("")
        
        # Add relationships
        for rel in self.schema['relationships']:
            source = rel['source_table']
            target = rel['target_table']
            source_col = rel['source_column']
            target_col = rel['target_column']
            
            # Determine cardinality (simplified)
            # In a real implementation, you'd analyze the actual constraints
            cardinality = " ||--o{ "  # One-to-many by default
            
            erd.append(f"{source} {cardinality} {target} : "
                      f"{source}.{source_col} = {target}.{target_col}")
        
        erd.append("@enduml")
        return "\n".join(erd)
    
    def save_schema_to_file(self, file_path: str) -> None:
        """Save the schema to a JSON file."""
        if not hasattr(self, 'schema'):
            self.schema = self.analyze_database()
        
        with open(file_path, 'w') as f:
            json.dump(self.schema, f, indent=2)
    
    @classmethod
    def load_schema_from_file(cls, file_path: str) -> Dict[str, Any]:
        """Load a schema from a JSON file."""
        with open(file_path, 'r') as f:
            return json.load(f)
