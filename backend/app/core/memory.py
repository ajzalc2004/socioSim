import math
import datetime
import re

class MemoryStream:
    def __init__(self, agent_id: str):
        self.agent_id = agent_id
        self.memories = []  # List of dicts: {"description": str, "importance": float, "timestamp": datetime, "id": int}
        self.next_id = 1
        
    def add_memory(self, description: str, importance: float, timestamp: datetime.datetime = None):
        if not timestamp:
            timestamp = datetime.datetime.utcnow()
        self.memories.append({
            "id": self.next_id,
            "description": description,
            "importance": importance,
            "timestamp": timestamp
        })
        self.next_id += 1

    def _get_keyword_relevance(self, query: str, memory_desc: str) -> float:
        # A simple keyword overlap helper for local search when no embeddings are available
        query_words = set(re.findall(r'\w+', query.lower()))
        memory_words = set(re.findall(r'\w+', memory_desc.lower()))
        if not query_words:
            return 0.0
        intersection = query_words.intersection(memory_words)
        return len(intersection) / len(query_words)

    def retrieve(self, query: str, current_time: datetime.datetime, limit: int = 5,
                 w_recency: float = 0.5, w_importance: float = 0.3, w_relevance: float = 0.2):
        """
        Stanford Generative Agents retrieval algorithm:
        score = w_recency * recency + w_importance * importance + w_relevance * relevance
        """
        if not self.memories:
            return []
            
        scored_memories = []
        
        for m in self.memories:
            # 1. Recency: exponential decay
            hours_elapsed = (current_time - m["timestamp"]).total_seconds() / 3600.0
            # Decay rate: 0.99 per hour
            recency_score = math.pow(0.99, hours_elapsed)
            
            # 2. Importance: scale 1-10 normalized to 0-1
            importance_score = m["importance"] / 10.0
            
            # 3. Relevance: keyword overlap normalized
            relevance_score = self._get_keyword_relevance(query, m["description"])
            
            # Aggregate Score
            score = (w_recency * recency_score) + (w_importance * importance_score) + (w_relevance * relevance_score)
            
            scored_memories.append((score, m))
            
        # Sort by score descending
        scored_memories.sort(key=lambda x: x[0], reverse=True)
        
        # Return top N memories
        return [item[1] for item in scored_memories[:limit]]

    def get_all(self):
        return sorted(self.memories, key=lambda x: x["timestamp"], reverse=True)
