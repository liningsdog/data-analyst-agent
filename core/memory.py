"""
Memory Module - Vector-based context storage and retrieval

This module provides:
- Document storage and retrieval using vector embeddings
- Semantic search capabilities
- Context management for multi-turn conversations
"""

from typing import Dict, List, Optional, Any
import hashlib
import logging
from pathlib import Path

import chromadb
from chromadb.config import Settings
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MemoryStore:
    """
    Persistent memory store using ChromaDB for semantic search

    This store provides vector-based context management for agents,
    enabling them to recall past interactions and data.
    """

    def __init__(
        self,
        persist_dir: str = "data/analytics_memory",
        embedding_model: str = "text-embedding-ada-002",
        collection_name: str = "agent_memory"
    ):
        """
        Initialize the memory store

        Args:
            persist_dir: Directory for persisting the vector database
            embedding_model: OpenAI embedding model to use
            collection_name: Name of the collection to store documents
        """
        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)

        # Initialize ChromaDB client with persistence
        self.client = chromadb.PersistentClient(
            path=str(self.persist_dir)
        )

        self.collection_name = collection_name
        self.embedding_model = embedding_model
        self.collection = None

        self._init_collection()

    def _init_collection(self):
        """Initialize or get the collection"""
        try:
            self.collection = self.client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"}
            )
            logger.info(f"Connected to collection: {self.collection_name}")
        except Exception as e:
            logger.error(f"Error initializing collection: {e}")
            raise

    def _generate_id(self, content: str) -> str:
        """Generate a unique ID for content"""
        return hashlib.md5(content.encode()).hexdigest()[:16]

    def store(self, content: str, metadata: Optional[Dict] = None) -> str:
        """
        Store content in the memory store

        Args:
            content: Text content to store
            metadata: Additional metadata about the content

        Returns:
            Document ID for future reference
        """
        if metadata is None:
            metadata = {}

        doc_id = self._generate_id(content)
        metadata['content'] = content

        self.collection.add(
            documents=[content],
            metadatas=[metadata],
            ids=[doc_id]
        )

        logger.debug(f"Stored document: {doc_id}")
        return doc_id

    def store_multiple(self, contents: List[Dict[str, str]]) -> List[str]:
        """
        Store multiple documents at once

        Args:
            contents: List of dicts with 'content' and optional 'metadata'

        Returns:
            List of document IDs
        """
        docs = []
        metadatas = []
        ids = []

        for item in contents:
            content = item['content']
            metadata = item.get('metadata', {})
            doc_id = self._generate_id(content)

            docs.append(content)
            metadatas.append(metadata)
            ids.append(doc_id)

        self.collection.add(
            documents=docs,
            metadatas=metadatas,
            ids=ids
        )

        return ids

    def search(
        self,
        query: str,
        top_k: int = 5,
        filter_dict: Optional[Dict] = None
    ) -> List[Dict[str, Any]]:
        """
        Search for relevant content

        Args:
            query: Search query
            top_k: Number of results to return
            filter_dict: Metadata filters

        Returns:
            List of results with content, score, and metadata
        """
        results = self.collection.query(
            query_texts=[query],
            n_results=top_k,
            where=filter_dict
        )

        return [
            {
                'content': content,
                'score': score,
                'metadata': metadata
            }
            for content, score, metadata in zip(
                results['documents'][0],
                results['distances'][0],
                results['metadatas'][0]
            )
        ]

    def get(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve a document by ID

        Args:
            doc_id: Document ID

        Returns:
            Document content and metadata, or None if not found
        """
        result = self.collection.get(ids=[doc_id])

        if not result['ids'][0]:
            return None

        return {
            'id': doc_id,
            'content': result['documents'][0],
            'metadata': result['metadatas'][0]
        }

    def update(self, doc_id: str, content: str, metadata: Optional[Dict] = None):
        """
        Update existing document

        Args:
            doc_id: Document ID to update
            content: New content
            metadata: Updated metadata
        """
        if metadata is None:
            metadata = {}
        metadata['content'] = content

        self.collection.update(
            ids=[doc_id],
            documents=[content],
            metadatas=[metadata]
        )

        logger.debug(f"Updated document: {doc_id}")

    def delete(self, doc_id: str):
        """
        Delete a document

        Args:
            doc_id: Document ID to delete
        """
        self.collection.delete(ids=[doc_id])
        logger.debug(f"Deleted document: {doc_id}")

    def list_all(self) -> List[Dict[str, Any]]:
        """List all documents in the store"""
        result = self.collection.get()

        return [
            {
                'id': doc_id,
                'content': content,
                'metadata': metadata
            }
            for doc_id, content, metadata in zip(
                result['ids'],
                result['documents'],
                result['metadatas']
            )
        ]

    def clear(self):
        """Clear all documents from the store"""
        self.client.delete_collection(self.collection_name)
        self._init_collection()
        logger.info("Cleared all documents from store")

    def get_stats(self) -> Dict[str, Any]:
        """Get statistics about the store"""
        result = self.collection.get()
        return {
            'total_documents': len(result['ids']),
            'collection_name': self.collection_name,
            'persist_dir': str(self.persist_dir)
        }


class AgentContextManager:
    """
    Manages conversation context for agents

    This class handles context accumulation, summarization, and retrieval
    for multi-turn conversations.
    """

    def __init__(self, memory_store: MemoryStore):
        """
        Initialize context manager

        Args:
            memory_store: Memory store instance for persistence
        """
        self.memory_store = memory_store
        self.session_id: Optional[str] = None
        self.context_window_size = 10  # Number of turns to keep in memory

    def start_session(self, session_id: str):
        """Start a new conversation session"""
        self.session_id = session_id
        logger.info(f"Started session: {session_id}")

    def add_message(self, role: str, content: str, metadata: Optional[Dict] = None):
        """
        Add a message to the current session

        Args:
            role: Message role ('user', 'assistant', 'system', 'tool')
            content: Message content
            metadata: Additional metadata
        """
        if not self.session_id:
            raise ValueError("No active session. Call start_session first.")

        store_metadata = {
            'session_id': self.session_id,
            'role': role,
            'content': content
        }
        store_metadata.update(metadata or {})

        self.memory_store.store(content, store_metadata)

    def get_context(self, max_turns: Optional[int] = None) -> List[Dict[str, str]]:
        """
        Get recent conversation context

        Args:
            max_turns: Maximum number of turns to retrieve

        Returns:
            List of messages in the conversation
        """
        if not self.session_id:
            return []

        max_turns = max_turns or self.context_window_size
        results = self.memory_store.search(
            query=f"session:{self.session_id}",
            top_k=max_turns * 2
        )

        messages = []
        for result in results:
            msg = {
                'role': result['metadata'].get('role', 'unknown'),
                'content': result['content']
            }
            messages.append(msg)

        return messages[-max_turns:]

    def summarize_context(self) -> str:
        """
        Create a summary of the conversation context

        This can be used to reduce context size for LLM calls.
        """
        messages = self.get_context(max_turns=20)

        summary_parts = []
        user_messages = [m['content'] for m in messages if m['role'] == 'user']
        assistant_messages = [m['content'] for m in messages if m['role'] == 'assistant']

        if user_messages:
            summary_parts.append(f"User asked: {' | '.join(user_messages)}")
        if assistant_messages:
            summary_parts.append(f"Assistant responded: {' | '.join(assistant_messages)}")

        return " | ".join(summary_parts) if summary_parts else "No context available"

    def clear_session(self):
        """Clear the current session"""
        # Note: In production, you'd want to delete specific session documents
        # For now, we just reset the session ID
        self.session_id = None
        logger.info("Cleared current session")


class DataSchemaRetriever:
    """
    Specialized retriever for database/schema information

    This provides semantic search over database schemas and analysis rules.
    """

    def __init__(self, memory_store: MemoryStore):
        self.memory_store = memory_store
        self.collection_name = "data_schemas"

    def register_schema(self, table_name: str, schema: Dict, description: str):
        """
        Register a database schema for retrieval

        Args:
            table_name: Name of the table
            schema: Schema definition (column names, types)
            description: Description of what the table contains
        """
        full_description = f"Table: {table_name}\nDescription: {description}\nSchema: {schema}"

        metadata = {
            'type': 'schema',
            'table_name': table_name,
            'description': description
        }

        self.memory_store.store(full_description, metadata)

    def register_rule(self, rule_name: str, rule_description: str, usage_example: str):
        """
        Register an analysis rule for retrieval

        Args:
            rule_name: Name of the rule
            rule_description: What the rule does
            usage_example: How to use the rule
        """
        full_description = f"Rule: {rule_name}\n{rule_description}\nExample: {usage_example}"

        metadata = {
            'type': 'rule',
            'rule_name': rule_name
        }

        self.memory_store.store(full_description, metadata)

    def retrieve_schema(self, query: str, top_k: int = 3) -> List[Dict]:
        """
        Retrieve relevant schema information

        Args:
            query: Search query
            top_k: Number of results

        Returns:
            List of matching schemas
        """
        results = self.memory_store.search(
            query=query,
            top_k=top_k,
            filter_dict={'type': 'schema'}
        )
        return results

    def retrieve_rule(self, query: str, top_k: int = 3) -> List[Dict]:
        """
        Retrieve relevant analysis rules

        Args:
            query: Search query
            top_k: Number of results

        Returns:
            List of matching rules
        """
        results = self.memory_store.search(
            query=query,
            top_k=top_k,
            filter_dict={'type': 'rule'}
        )
        return results
