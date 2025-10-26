import logging
from typing import Dict, List, Any, Optional, Tuple, Union
import re
import json
from datetime import datetime
from sqlalchemy import text, create_engine, inspect
from sqlalchemy.exc import SQLAlchemyError
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

logger = logging.getLogger(__name__)

class QueryEngine:
    """
    Main query processing engine that handles natural language queries,
    generates SQL, and executes searches against both structured data
    and document stores.
    """
    
    def __init__(self, db_connection_string: str, document_processor=None):
        """
        Initialize the query engine.
        
        Args:
            db_connection_string: Database connection string
            document_processor: Optional DocumentProcessor instance for document search
        """
        self.db_connection_string = db_connection_string
        self.engine = create_engine(db_connection_string, pool_pre_ping=True)
        self.document_processor = document_processor
        self.schema = None
        self.cache = {}
        
        # Load the sentence transformer model for semantic search
        try:
            self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        except Exception as e:
            logger.error(f"Failed to load embedding model: {str(e)}")
            self.embedding_model = None
    
    def analyze_schema(self) -> Dict[str, Any]:
        """Analyze the database schema if not already done."""
        if self.schema is None:
            try:
                inspector = inspect(self.engine)
                self.schema = {
                    'tables': {},
                    'relationships': []
                }
                
                # Get all tables
                for table_name in inspector.get_table_names():
                    columns = []
                    for column in inspector.get_columns(table_name):
                        columns.append({
                            'name': column['name'],
                            'type': str(column['type']),
                            'nullable': column['nullable']
                        })
                    
                    # Get primary key
                    pk = inspector.get_pk_constraint(table_name)
                    
                    # Get foreign keys
                    fks = inspector.get_foreign_keys(table_name)
                    
                    self.schema['tables'][table_name] = {
                        'columns': columns,
                        'primary_key': pk.get('constrained_columns', []),
                        'foreign_keys': fks
                    }
                    
                    # Add to relationships
                    for fk in fks:
                        self.schema['relationships'].append({
                            'source_table': table_name,
                            'source_columns': fk['constrained_columns'],
                            'target_table': fk['referred_table'],
                            'target_columns': fk['referred_columns']
                        })
                
                return self.schema
                
            except Exception as e:
                logger.error(f"Error analyzing schema: {str(e)}")
                raise ValueError(f"Failed to analyze database schema: {str(e)}")
    
    def process_query(self, query: str, user_id: str = None) -> Dict[str, Any]:
        """
        Process a natural language query and return results.
        
        Args:
            query: The natural language query
            user_id: Optional user ID for personalization and history
            
        Returns:
            Dictionary containing query results and metadata
        """
        start_time = datetime.now()
        
        try:
            # Check cache first
            cache_key = self._generate_cache_key(query, user_id)
            if cache_key in self.cache:
                result = self.cache[cache_key]
                result['cached'] = True
                return result
            
            # Analyze query type
            query_type = self._classify_query(query)
            
            # Process based on query type
            if query_type == 'sql':
                result = self._process_sql_query(query)
            elif query_type == 'document':
                result = self._process_document_query(query)
            else:  # hybrid
                sql_result = self._process_sql_query(query)
                doc_result = self._process_document_query(query)
                
                result = {
                    'query_type': 'hybrid',
                    'sql_results': sql_result.get('results', []),
                    'document_results': doc_result.get('results', []),
                    'sql_metadata': sql_result.get('metadata', {}),
                    'document_metadata': doc_result.get('metadata', {})
                }
            
            # Add common metadata
            result.update({
                'query': query,
                'query_type': query_type,
                'execution_time_ms': (datetime.now() - start_time).total_seconds() * 1000,
                'timestamp': datetime.utcnow().isoformat(),
                'user_id': user_id,
                'cached': False
            })
            
            # Cache the result
            self.cache[cache_key] = result
            
            return result
            
        except Exception as e:
            error_msg = f"Error processing query: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return {
                'error': error_msg,
                'query': query,
                'query_type': 'error',
                'execution_time_ms': (datetime.now() - start_time).total_seconds() * 1000,
                'timestamp': datetime.utcnow().isoformat(),
                'user_id': user_id
            }
    
    def _classify_query(self, query: str) -> str:
        """Classify the query type (sql, document, or hybrid)."""
        # Simple keyword-based classification - can be enhanced with ML
        doc_keywords = ['document', 'file', 'resume', 'cv', 'report', 'pdf', 'word', 'docx']
        
        has_doc_terms = any(term in query.lower() for term in doc_keywords)
        
        if not has_doc_terms:
            return 'sql'
        elif ' and ' in query.lower() or ' or ' in query.lower():
            return 'hybrid'
        else:
            return 'document'
    
    def _process_sql_query(self, query: str) -> Dict[str, Any]:
        """Process a query that requires SQL execution."""
        try:
            # Generate SQL from natural language
            sql_query = self._generate_sql_from_nl(query)
            
            # Execute the query
            with self.engine.connect() as conn:
                result = conn.execute(text(sql_query))
                rows = [dict(row) for row in result.mappings()]
            
            return {
                'results': rows,
                'metadata': {
                    'sql_query': sql_query,
                    'result_count': len(rows)
                }
            }
            
        except Exception as e:
            logger.error(f"Error processing SQL query: {str(e)}")
            raise ValueError(f"Failed to process SQL query: {str(e)}")
    
    def _process_document_query(self, query: str) -> Dict[str, Any]:
        """Process a query that requires document search."""
        if not self.document_processor:
            return {
                'results': [],
                'metadata': {
                    'error': 'Document processing not configured',
                    'result_count': 0
                }
            }
        
        try:
            # Search documents using the document processor
            results = self.document_processor.search_documents(query)
            
            return {
                'results': results,
                'metadata': {
                    'result_count': len(results)
                }
            }
            
        except Exception as e:
            logger.error(f"Error processing document query: {str(e)}")
            return {
                'results': [],
                'metadata': {
                    'error': str(e),
                    'result_count': 0
                }
            }
    
    def _extract_entities(self, query: str) -> Dict[str, Any]:
        """
        Extract entities like table names, columns, conditions, and aggregations
        from the natural language query.
        """
        # Ensure schema is loaded
        if self.schema is None:
            self.analyze_schema()
        
        # Convert query to lowercase for case-insensitive matching
        query_lower = query.lower()
        
        # Initialize result
        entities = {
            'tables': set(),
            'columns': set(),
            'conditions': [],
            'aggregations': [],
            'order_by': [],
            'limit': 100  # Default limit
        }
        
        # Extract tables mentioned in the query
        table_names = set(self.schema['tables'].keys())
        for table in table_names:
            if table.lower() in query_lower:
                entities['tables'].add(table)
        
        # If no tables found, try to infer from schema
        if not entities['tables']:
            # Look for column names that might indicate the table
            for table_name, table_info in self.schema['tables'].items():
                for column in table_info['columns']:
                    col_name = column['name'].lower()
                    if col_name in query_lower:
                        entities['tables'].add(table_name)
                        break
        
        # If still no tables, use all tables (fallback)
        if not entities['tables']:
            entities['tables'] = set(table_names)
        
        # Extract columns and conditions
        for table in entities['tables']:
            table_info = self.schema['tables'].get(table, {})
            for column in table_info.get('columns', []):
                col_name = column['name'].lower()
                col_type = str(column['type']).lower()
                
                # Check if column is mentioned in the query
                if col_name in query_lower:
                    entities['columns'].add(f"{table}.{column['name']}")
                    
                    # Look for conditions involving this column
                    # This is a simplified version - in a real implementation,
                    # you would use NLP to extract the actual conditions
                    if 'where' in query_lower or 'with' in query_lower:
                        # Look for patterns like "where column = value"
                        pattern = rf"(?:where|and|or)\s+{col_name}\s*([=<>!]+|like|ilike|in|not in)\s*('?[^\s']+'?|\d+)"
                        matches = re.finditer(pattern, query_lower, re.IGNORECASE)
                        for match in matches:
                            operator = match.group(1).strip()
                            value = match.group(2).strip("'\"")
                            entities['conditions'].append({
                                'column': f"{table}.{column['name']}",
                                'operator': operator,
                                'value': value
                            })
        
        # Extract aggregations (e.g., "average salary", "count employees")
        agg_terms = {
            'average': 'AVG',
            'avg': 'AVG',
            'count': 'COUNT',
            'sum': 'SUM',
            'minimum': 'MIN',
            'maximum': 'MAX',
            'min': 'MIN',
            'max': 'MAX'
        }
        
        for term, agg_func in agg_terms.items():
            if term in query_lower:
                # Find the column being aggregated
                for col in entities['columns']:
                    if col.split('.')[-1] in query_lower:
                        entities['aggregations'].append({
                            'function': agg_func,
                            'column': col
                        })
        
        # Extract ordering
        if 'order by' in query_lower or 'sort by' in query_lower:
            order_terms = []
            if 'asc' in query_lower:
                order_terms.append(('asc', 'ASC'))
            if 'desc' in query_lower or 'highest' in query_lower or 'top' in query_lower:
                order_terms.append(('desc', 'DESC'))
            
            for term, direction in order_terms:
                for col in entities['columns']:
                    if col.split('.')[-1] in query_lower:
                        entities['order_by'].append({
                            'column': col,
                            'direction': direction
                        })
        
        # Extract limit
        limit_match = re.search(r'(?:limit|show|display|top)\s+(\d+)', query_lower)
        if limit_match:
            try:
                entities['limit'] = int(limit_match.group(1))
            except (ValueError, IndexError):
                pass
        
        return entities
    
    def _generate_sql_from_nl(self, query: str) -> str:
        """
        Generate SQL from natural language query.
        
        This implementation uses a combination of:
        1. Schema awareness to understand tables and relationships
        2. Pattern matching for common query types
        3. Simple NLP techniques to extract entities and conditions
        
        Args:
            query: The natural language query
            
        Returns:
            Generated SQL query as a string
            
        Raises:
            ValueError: If the query cannot be processed
        """
        try:
            # Extract entities from the query
            entities = self._extract_entities(query)
            
            # If no tables found, return a simple search query
            if not entities['tables']:
                return (
                    "SELECT * FROM employees "
                    "WHERE first_name ILIKE '%' || :query || '%' "
                    "OR last_name ILIKE '%' || :query || '%' "
                    "OR email ILIKE '%' || :query || '%' "
                    "LIMIT 100"
                )
            
            # Start building the SQL query
            sql_parts = []
            
            # SELECT clause
            if entities['aggregations']:
                select_columns = []
                for agg in entities['aggregations']:
                    select_columns.append(f"{agg['function']}({agg['column']}) AS {agg['function'].lower()}_{agg['column'].split('.')[-1]}")
                
                # Add GROUP BY for non-aggregated columns
                non_agg_columns = [col for col in entities['columns'] 
                                 if not any(agg['column'] == col for agg in entities['aggregations'])]
                
                if non_agg_columns and len(entities['tables']) > 1:
                    # For multiple tables, we need to include join conditions in GROUP BY
                    for table in entities['tables']:
                        if any(col.startswith(f"{table}.") for col in non_agg_columns):
                            select_columns.append(f"{table}.*")
                else:
                    select_columns.extend(non_agg_columns)
                
                sql_parts.append("SELECT " + ", ".join(select_columns))
            else:
                # Simple SELECT all columns from the first table
                if len(entities['tables']) == 1:
                    sql_parts.append(f"SELECT {next(iter(entities['tables']))}.*")
                else:
                    # For multiple tables, select all columns with table prefixes
                    columns = []
                    for table in entities['tables']:
                        columns.append(f"{table}.*")
                    sql_parts.append("SELECT " + ", ".join(columns))
            
            # FROM clause with JOINs
            tables = list(entities['tables'])
            if not tables:
                raise ValueError("No tables found in the query")
                
            from_clause = f"FROM {tables[0]}"
            
            # Add JOINs for related tables
            if len(tables) > 1 and 'relationships' in self.schema:
                for rel in self.schema['relationships']:
                    if rel['source_table'] in tables and rel['target_table'] in tables:
                        join_condition = (f"{rel['source_table']}.{rel['source_columns'][0]} = "
                                        f"{rel['target_table']}.{rel['target_columns'][0]}")
                        from_clause += f"\nJOIN {rel['target_table']} ON {join_condition}"
            
            sql_parts.append(from_clause)
            
            # WHERE clause
            if entities['conditions']:
                conditions = []
                for cond in entities['conditions']:
                    conditions.append(f"{cond['column']} {cond['operator']} :{cond['column'].replace('.', '_')}")
                sql_parts.append("WHERE " + " AND ".join(conditions))
            
            # GROUP BY clause for aggregations
            if entities['aggregations'] and 'non_agg_columns' in locals() and non_agg_columns:
                sql_parts.append("GROUP BY " + ", ".join(non_agg_columns))
            
            # ORDER BY clause
            if entities['order_by']:
                order_clauses = []
                for order in entities['order_by']:
                    order_clauses.append(f"{order['column']} {order['direction']}")
                sql_parts.append("ORDER BY " + ", ".join(order_clauses))
            
            # LIMIT clause
            sql_parts.append(f"LIMIT {entities['limit']}")
            
            # Combine all parts
            sql_query = "\n".join(sql_parts)
            
            # Log the generated SQL for debugging
            logger.debug(f"Generated SQL: {sql_query}")
            
            return sql_query
            
        except Exception as e:
            logger.error(f"Error generating SQL from NL: {str(e)}")
            # Fallback to a simple search query
            return (
                "SELECT * FROM employees "
                "WHERE first_name ILIKE '%' || :query || '%' "
                "OR last_name ILIKE '%' || :query || '%' "
                "OR email ILIKE '%' || :query || '%' "
                "LIMIT 100"
            )
    
    def _generate_cache_key(self, query: str, user_id: str = None) -> str:
        """Generate a cache key for the query."""
        import hashlib
        key = f"{query}:{user_id or ''}"
        return hashlib.md5(key.encode('utf-8')).hexdigest()
    
    def clear_cache(self) -> None:
        """Clear the query cache."""
        self.cache = {}
    
    def get_query_history(self, user_id: str = None, limit: int = 50) -> List[Dict[str, Any]]:
        """
        Get query history, optionally filtered by user.
        
        Args:
            user_id: Optional user ID to filter by
            limit: Maximum number of history items to return
            
        Returns:
            List of query history items
        """
        # In a real implementation, this would query a database
        return [
            {
                'query': k.split(':')[0],
                'user_id': k.split(':')[1] if ':' in k else None,
                'timestamp': v.get('timestamp')
            }
            for k, v in self.cache.items()
            if user_id is None or (':' in k and k.split(':')[1] == user_id)
        ][:limit]
    
    def get_table_schema(self, table_name: str) -> Dict[str, Any]:
        """
        Get schema information for a specific table.
        
        Args:
            table_name: Name of the table
            
        Returns:
            Dictionary containing table schema information
        """
        if self.schema is None:
            self.analyze_schema()
        
        return self.schema['tables'].get(table_name, {})
    
    def get_related_tables(self, table_name: str) -> List[Dict[str, Any]]:
        """
        Get tables related to the specified table.
        
        Args:
            table_name: Name of the table
            
        Returns:
            List of related table information
        """
        if self.schema is None:
            self.analyze_schema()
        
        related = []
        for rel in self.schema['relationships']:
            if rel['source_table'] == table_name:
                related.append({
                    'table': rel['target_table'],
                    'relationship': 'one-to-many',
                    'foreign_key': rel['source_columns'][0],
                    'references': rel['target_columns'][0]
                })
            elif rel['target_table'] == table_name:
                related.append({
                    'table': rel['source_table'],
                    'relationship': 'many-to-one',
                    'foreign_key': rel['source_columns'][0],
                    'references': rel['target_columns'][0]
                })
        
        return related
