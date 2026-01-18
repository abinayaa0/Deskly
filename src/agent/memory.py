import sqlite3
import chromadb
from sentence_transformers import SentenceTransformer
import os
from typing import List, Dict, Any
from datetime import datetime

class MemorySystem:
    def __init__(self):
        self.db_path = "config/memory.db"
        self.chroma_client = chromadb.PersistentClient(path="config/chroma_db")
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        self.collection = self.chroma_client.get_or_create_collection("conversations")

        # Initialize SQLite for conversation history
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY,
                    timestamp TEXT,
                    user_input TEXT,
                    agent_response TEXT,
                    tools_used TEXT
                )
            ''')
            conn.execute('''
                CREATE TABLE IF NOT EXISTS user_preferences (
                    key TEXT PRIMARY KEY,
                    value TEXT
                )
            ''')

    async def store_conversation(self, messages: List[Dict[str, Any]]):
        # Extract user input and agent response
        user_msg = next((m for m in messages if m.get("role") == "user"), None)
        agent_msg = next((m for m in messages if m.get("role") == "assistant"), None)

        if user_msg and agent_msg:
            # Store in SQLite
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    "INSERT INTO conversations (timestamp, user_input, agent_response) VALUES (?, ?, ?)",
                    (datetime.now().isoformat(), user_msg["content"], agent_msg["content"])
                )

            # Store in ChromaDB for semantic search
            text = f"User: {user_msg['content']} Agent: {agent_msg['content']}"
            embedding = self.embedding_model.encode(text).tolist()
            self.collection.add(
                documents=[text],
                embeddings=[embedding],
                ids=[f"conv_{datetime.now().timestamp()}"]
            )

    async def retrieve_context(self, query: str, top_k: int = 5) -> str:
        # Semantic search in ChromaDB
        query_embedding = self.embedding_model.encode(query).tolist()
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k
        )

        context = ""
        if results['documents'] and len(results['documents']) > 0:
            context = "\n".join(results['documents'][0])

        return context

    def get_recent_conversations(self, limit: int = 10) -> List[Dict[str, Any]]:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT * FROM conversations ORDER BY timestamp DESC LIMIT ?",
                (limit,)
            )
            return [dict(row) for row in cursor.fetchall()]

    def update_preference(self, key: str, value: str):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO user_preferences (key, value) VALUES (?, ?)",
                (key, value)
            )

    def get_preference(self, key: str) -> str:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT value FROM user_preferences WHERE key = ?", (key,))
            result = cursor.fetchone()
            return result[0] if result else ""
