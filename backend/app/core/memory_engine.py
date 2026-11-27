"""
KRATOS Graph-Aware Vector Memory Engine
Implements multi-criteria memory retrieval combining:
1. Semantic relevance (dense vector cosine similarity)
2. Exponential recency decay (temporal halflife)
3. Subjective stance importance
4. Geodesic network proximity across social graph edges
5. Maximal Marginal Relevance (MMR) deduplication to mitigate echo-chamber redundancy.
"""

import os
import math
import hashlib
from typing import List, Dict, Optional, Tuple, Any, Union
import numpy as np
import networkx as nx

from app.schemas import MemoryItem, ProvenanceType


class EmbeddingEngine:
    """
    Lightweight embedding provider with graceful fallbacks:
    1. sentence-transformers ('all-MiniLM-L6-v2' or 'BGE-small')
    2. ChromaDB ONNX default embedding function
    3. High-entropy deterministic pseudo-semantic hash vector fallback (for offline/zero-dependency test runs).
    """

    def __init__(self, model_name: str = "all-MiniLM-L6-v2", dimension: int = 384):
        self.model_name = model_name
        self.dimension = dimension
        self._st_model = None
        self._chroma_ef = None
        self._init_backend()

    def _init_backend(self):
        # Try sentence-transformers first
        try:
            from sentence_transformers import SentenceTransformer
            try:
                self._st_model = SentenceTransformer(self.model_name, local_files_only=True)
                return
            except Exception:
                self._st_model = SentenceTransformer(self.model_name)
                return
        except Exception:
            self._st_model = None

        # Fallback to Chroma default ONNX embedding function
        try:
            import chromadb.utils.embedding_functions as ef
            self._chroma_ef = ef.DefaultEmbeddingFunction()
            return
        except Exception:
            self._chroma_ef = None

    def embed_text(self, text: str) -> List[float]:
        """Generates a normalized dense vector embedding for a given text."""
        if not text:
            return [0.0] * self.dimension

        if self._st_model is not None:
            emb = self._st_model.encode(text, convert_to_numpy=True, normalize_embeddings=True)
            return emb.tolist()

        if self._chroma_ef is not None:
            emb_list = self._chroma_ef([text])
            emb = np.array(emb_list[0], dtype=np.float32)
            norm = np.linalg.norm(emb)
            if norm > 0:
                emb = emb / norm
            return emb.tolist()

        # Deterministic lightweight n-gram pseudo-embedding fallback
        return self._fallback_embed(text)

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Batch encodes multiple text sequences."""
        if not texts:
            return []

        if self._st_model is not None:
            embs = self._st_model.encode(texts, convert_to_numpy=True, normalize_embeddings=True)
            return embs.tolist()

        if self._chroma_ef is not None:
            embs_list = self._chroma_ef(texts)
            results = []
            for item in embs_list:
                emb = np.array(item, dtype=np.float32)
                norm = np.linalg.norm(emb)
                if norm > 0:
                    emb = emb / norm
                results.append(emb.tolist())
            return results

        return [self._fallback_embed(t) for t in texts]

    def _fallback_embed(self, text: str) -> List[float]:
        """
        Deterministic pseudo-semantic projection for test isolation.
        Preserves lexical similarity via character/word hash buckets.
        """
        vec = np.zeros(self.dimension, dtype=np.float32)
        words = text.lower().split()
        for i, word in enumerate(words):
            h = int(hashlib.md5(word.encode("utf-8")).hexdigest(), 16)
            idx = h % self.dimension
            val = ((h >> 8) % 1000) / 1000.0
            vec[idx] += float(val)
            # Bi-gram coupling
            if i > 0:
                bigram = f"{words[i-1]}_{word}"
                bh = int(hashlib.sha256(bigram.encode("utf-8")).hexdigest(), 16)
                bidx = bh % self.dimension
                vec[bidx] += 1.5

        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm
        return vec.tolist()


class GraphAwareMemoryEngine:
    """
    Graph-Aware Vector Memory Engine with composite multi-criteria scoring
    and Maximal Marginal Relevance (MMR) diversification.
    """

    def __init__(
        self,
        persist_directory: Optional[str] = None,
        collection_name: str = "sociosim_agent_memories",
        decay_lambda: float = 0.15,
        default_weights: Optional[Dict[str, float]] = None,
        in_memory: bool = False,
    ):
        """
        Args:
            persist_directory: Local disk path for embedded vector storage. If None, in-memory is used.
            collection_name: Vector store collection name.
            decay_lambda: Exponential recency decay constant lambda (default = 0.15).
            default_weights: Dict with keys ('relevance', 'recency', 'importance', 'graph').
            in_memory: If True, uses ephemeral in-memory ChromaDB instance.
        """
        self.decay_lambda = decay_lambda
        self.weights = default_weights or {
            "relevance": 0.35,
            "recency": 0.25,
            "importance": 0.20,
            "graph": 0.20,
        }
        self.embedding_engine = EmbeddingEngine()
        self.network_graph: Optional[nx.Graph] = None
        self.edge_weights: Dict[Tuple[str, str], float] = {}
        self._memory_cache: Dict[str, MemoryItem] = {}

        # Initialize embedded ChromaDB storage
        self.in_memory = in_memory
        self.persist_directory = persist_directory
        self._init_chroma(collection_name)

    def _init_chroma(self, collection_name: str):
        """Initializes embedded ChromaDB client and collection."""
        try:
            import chromadb
            if self.in_memory or not self.persist_directory:
                import uuid
                self.client = chromadb.Client()
                c_name = f"{collection_name}_{uuid.uuid4().hex[:8]}"
            else:
                os.makedirs(self.persist_directory, exist_ok=True)
                self.client = chromadb.PersistentClient(path=self.persist_directory)
                c_name = collection_name
            self.collection = self.client.get_or_create_collection(
                name=c_name,
                metadata={"hnsw:space": "cosine"}
            )
        except Exception as e:
            # Fallback mock collection if ChromaDB fails to initialize
            self.client = None
            self.collection = None

    def clear_agent_memories(self, agent_id: str):
        """Clears memories for an agent from memory cache and ChromaDB."""
        current_agent_id = str(agent_id)
        to_del = [m_id for m_id, m in self._memory_cache.items() if m.agent_id == current_agent_id]
        for m_id in to_del:
            self._memory_cache.pop(m_id, None)
        if self.collection is not None:
            try:
                self.collection.delete(where={"agent_id": current_agent_id})
            except Exception:
                pass

    def set_network_graph(
        self,
        graph: nx.Graph,
        edge_weights: Optional[Dict[Tuple[str, str], float]] = None
    ):
        """
        Associates a social network topology for geodesic distance and edge weight lookups.
        """
        self.network_graph = graph
        if edge_weights:
            self.edge_weights = edge_weights
        elif graph is not None:
            # Extract weights from graph attributes if present
            weights = {}
            for u, v, data in graph.edges(data=True):
                w = data.get("weight", 1.0)
                weights[(str(u), str(v))] = w
                weights[(str(v), str(u))] = w
            self.edge_weights = weights

    def add_memory(
        self,
        memory: Optional[MemoryItem] = None,
        *,
        agent_id: Optional[str] = None,
        origin_agent_id: Optional[str] = None,
        text_content: Optional[str] = None,
        provenance: Union[ProvenanceType, str] = ProvenanceType.DIRECT_OBSERVATION,
        importance_score: float = 6.0,
        geodesic_distance: Optional[int] = None,
        tick_timestamp: int = 0,
        memory_id: Optional[str] = None
    ) -> MemoryItem:
        """
        Embeds and indexes a single memory item into the vector substrate.
        Supports passing either a MemoryItem instance or keyword parameters:
        (agent_id, origin_agent_id, text_content, provenance, importance_score, geodesic_distance, tick_timestamp).
        """
        if memory is None:
            if agent_id is None or text_content is None:
                raise ValueError("Either memory or (agent_id and text_content) must be provided.")
            current_agent = str(agent_id)
            origin_agent = str(origin_agent_id) if origin_agent_id is not None else current_agent
            
            if isinstance(provenance, str):
                prov_upper = provenance.upper()
                prov_val = ProvenanceType.HEARSAY if "HEARSAY" in prov_upper else ProvenanceType.DIRECT_OBSERVATION
            else:
                prov_val = provenance
                
            if geodesic_distance is None:
                geodesic_distance = 0 if current_agent == origin_agent else self.compute_geodesic_distance(current_agent, origin_agent)

            import uuid
            mem_id = memory_id or f"mem_{current_agent}_{uuid.uuid4().hex[:8]}"
            memory = MemoryItem(
                memory_id=mem_id,
                agent_id=current_agent,
                origin_agent_id=origin_agent,
                text_content=text_content,
                tick_timestamp=int(tick_timestamp),
                importance_score=float(importance_score),
                provenance=prov_val,
                geodesic_distance=int(geodesic_distance)
            )

        if memory.embedding is None:
            memory.embedding = self.embedding_engine.embed_text(memory.text_content)

        self._memory_cache[memory.memory_id] = memory

        if self.collection is not None:
            metadata = {
                "agent_id": str(memory.agent_id),
                "tick_timestamp": int(memory.tick_timestamp),
                "importance_score": float(memory.importance_score),
                "provenance": memory.provenance.value if hasattr(memory.provenance, "value") else str(memory.provenance),
                "origin_agent_id": str(memory.origin_agent_id),
                "geodesic_distance": int(memory.geodesic_distance),
            }
            try:
                self.collection.upsert(
                    ids=[str(memory.memory_id)],
                    documents=[str(memory.text_content)],
                    embeddings=[memory.embedding],
                    metadatas=[metadata]
                )
            except Exception:
                pass

        return memory

    def add_memories(self, memories: List[MemoryItem]) -> List[MemoryItem]:
        """Batch indexes multiple memory items."""
        texts_to_embed = [m.text_content for m in memories if m.embedding is None]
        if texts_to_embed:
            generated_embeddings = self.embedding_engine.embed_batch(texts_to_embed)
            gen_idx = 0
            for m in memories:
                if m.embedding is None:
                    m.embedding = generated_embeddings[gen_idx]
                    gen_idx += 1

        for m in memories:
            self._memory_cache[m.memory_id] = m

        if self.collection is not None and memories:
            ids = [str(m.memory_id) for m in memories]
            docs = [str(m.text_content) for m in memories]
            embeddings = [m.embedding for m in memories]
            metadatas = [
                {
                    "agent_id": str(m.agent_id),
                    "tick_timestamp": int(m.tick_timestamp),
                    "importance_score": float(m.importance_score),
                    "provenance": m.provenance.value if hasattr(m.provenance, "value") else str(m.provenance),
                    "origin_agent_id": str(m.origin_agent_id),
                    "geodesic_distance": int(m.geodesic_distance),
                }
                for m in memories
            ]
            try:
                self.collection.upsert(
                    ids=ids,
                    documents=docs,
                    embeddings=embeddings,
                    metadatas=metadatas
                )
            except Exception:
                pass

        return memories

    def get_memory(self, memory_id: str) -> Optional[MemoryItem]:
        """Retrieves a memory item by ID."""
        return self._memory_cache.get(memory_id)

    def compute_geodesic_distance(self, agent_id: str, origin_agent_id: str) -> int:
        """
        Computes the topological shortest path length between querying agent and origin agent.
        Returns 0 if direct observation (same agent), shortest path if reachable, or 999 if unreachable.
        """
        if agent_id == origin_agent_id:
            return 0
        if self.network_graph is None:
            return 1

        try:
            if self.network_graph.has_node(agent_id) and self.network_graph.has_node(origin_agent_id):
                dist = nx.shortest_path_length(self.network_graph, source=agent_id, target=origin_agent_id)
                return int(dist)
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            return 999
        return 1

    def get_edge_weight(self, agent_id: str, origin_agent_id: str) -> float:
        """Looks up or defaults the social edge weight between two agents."""
        if agent_id == origin_agent_id:
            return 1.0
        w = self.edge_weights.get((agent_id, origin_agent_id))
        if w is not None:
            return float(w)
        w = self.edge_weights.get((origin_agent_id, agent_id))
        if w is not None:
            return float(w)
        return 1.0

    @staticmethod
    def cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
        """Computes cosine similarity between two float vectors."""
        a = np.array(vec_a, dtype=np.float32)
        b = np.array(vec_b, dtype=np.float32)
        norm_a = np.linalg.norm(a)
        norm_b = np.linalg.norm(b)
        if norm_a == 0.0 or norm_b == 0.0:
            return 0.0
        sim = float(np.dot(a, b) / (norm_a * norm_b))
        return max(0.0, min(1.0, sim))

    def compute_memory_score(
        self,
        memory: MemoryItem,
        query_embedding: List[float],
        current_tick: int,
        querying_agent_id: Optional[str] = None,
        weights: Optional[Dict[str, float]] = None
    ) -> Tuple[float, Dict[str, float]]:
        """
        Computes the formal multi-criteria score for memory m at simulation tick t:
        Score(m) = w_r * S_rel(m, q) + w_t * S_rec(m, t) + w_i * S_imp(m) + w_g * S_graph(m)
        """
        w = weights or self.weights
        w_r = w.get("relevance", 0.35)
        w_t = w.get("recency", 0.25)
        w_i = w.get("importance", 0.20)
        w_g = w.get("graph", 0.20)

        # 1. Semantic Relevance S_rel(m, q)
        if memory.embedding is None:
            memory.embedding = self.embedding_engine.embed_text(memory.text_content)
        s_rel = self.cosine_similarity(query_embedding, memory.embedding)

        # 2. Exponential Recency Decay S_rec(m, t) = exp(-lambda * (t - t_m))
        delta_ticks = max(0, current_tick - memory.tick_timestamp)
        s_rec = float(math.exp(-self.decay_lambda * delta_ticks))

        # 3. Stance/Subjective Importance S_imp(m) = importance / 10.0
        s_imp = float(max(1.0, min(10.0, memory.importance_score)) / 10.0)

        # 4. Geodesic Network Proximity S_graph(m)
        # S_graph = 1.0 if DIRECT_OBSERVATION else EdgeWeight / max(1, geodesic_distance)
        agent_id = querying_agent_id or memory.agent_id
        if memory.provenance in (ProvenanceType.HEARSAY, "HEARSAY"):
            is_direct = False
        elif memory.provenance in (ProvenanceType.DIRECT_OBSERVATION, "DIRECT_OBSERVATION"):
            is_direct = True
        else:
            is_direct = (agent_id == memory.origin_agent_id)

        if is_direct:
            s_graph = 1.0
            geo_dist = 0
        else:
            geo_dist = memory.geodesic_distance
            if geo_dist <= 0:
                geo_dist = self.compute_geodesic_distance(agent_id, memory.origin_agent_id)
            edge_w = self.get_edge_weight(agent_id, memory.origin_agent_id)
            s_graph = float(edge_w / max(1, geo_dist))
            s_graph = max(0.0, min(1.0, s_graph))

        total_score = (w_r * s_rel) + (w_t * s_rec) + (w_i * s_imp) + (w_g * s_graph)

        breakdown = {
            "relevance": s_rel,
            "recency": s_rec,
            "importance": s_imp,
            "graph": s_graph,
            "semantic_rel": s_rel,
            "recency_decay": s_rec,
            "graph_proximity": s_graph,
            "geodesic_distance": int(geo_dist),
        }
        return float(total_score), breakdown

    def get_agent_memories(self, agent_id: str) -> List[MemoryItem]:
        """Returns all registered memories for a given agent."""
        return [m for m in self._memory_cache.values() if m.agent_id == agent_id]

    def retrieve_scored_candidates(
        self,
        agent_id: str,
        query: str,
        current_tick: int,
        top_candidates: int = 20,
        weights: Optional[Dict[str, float]] = None
    ) -> List[Tuple[MemoryItem, float, Dict[str, float]]]:
        """
        Retrieves and ranks candidate memories for an agent using composite multi-criteria scoring.
        Ensures candidates from ChromaDB are strictly filtered by agent_id (no cross-agent leakage).
        """
        current_agent_id = str(agent_id)
        candidates_map: Dict[str, MemoryItem] = {}
        for m in self.get_agent_memories(current_agent_id):
            if str(m.agent_id) == current_agent_id:
                candidates_map[m.memory_id] = m

        query_emb = self.embedding_engine.embed_text(query)

        # Query ChromaDB strictly scoped by agent_id
        if self.collection is not None:
            try:
                # ChromaDB query must strictly filter by the current agent
                results = self.collection.query(
                    query_embeddings=[query_emb],
                    n_results=top_candidates * 3,
                    where={"agent_id": str(agent_id)}
                )
                if results and results.get("ids") and len(results["ids"]) > 0:
                    res_ids = results["ids"][0]
                    res_docs = results.get("documents", [[]])[0]
                    res_metas = results.get("metadatas", [[]])[0]
                    res_embs = results.get("embeddings", [[]])[0] if results.get("embeddings") is not None else []
                    for idx, m_id in enumerate(res_ids):
                        meta = res_metas[idx] if idx < len(res_metas) else {}
                        mem_agent = str(meta.get("agent_id", current_agent_id))
                        # Prevent cross-agent leakage
                        if mem_agent != current_agent_id:
                            continue
                        if m_id not in candidates_map:
                            if m_id in self._memory_cache:
                                cand_mem = self._memory_cache[m_id]
                                if str(cand_mem.agent_id) == current_agent_id:
                                    candidates_map[m_id] = cand_mem
                            else:
                                doc = res_docs[idx] if idx < len(res_docs) else ""
                                emb = res_embs[idx] if idx < len(res_embs) else None
                                prov_str = meta.get("provenance", "DIRECT_OBSERVATION")
                                prov = ProvenanceType.HEARSAY if "HEARSAY" in str(prov_str).upper() else ProvenanceType.DIRECT_OBSERVATION
                                item = MemoryItem(
                                    memory_id=m_id,
                                    agent_id=current_agent_id,
                                    origin_agent_id=str(meta.get("origin_agent_id", current_agent_id)),
                                    text_content=doc,
                                    tick_timestamp=int(meta.get("tick_timestamp", 0)),
                                    importance_score=float(meta.get("importance_score", 5.0)),
                                    provenance=prov,
                                    geodesic_distance=int(meta.get("geodesic_distance", 0)),
                                    embedding=emb
                                )
                                self._memory_cache[m_id] = item
                                candidates_map[m_id] = item
            except Exception:
                pass

        agent_memories = [m for m in candidates_map.values() if str(m.agent_id) == current_agent_id]
        if not agent_memories:
            return []

        scored_list = []
        for mem in agent_memories:
            score, breakdown = self.compute_memory_score(
                memory=mem,
                query_embedding=query_emb,
                current_tick=current_tick,
                querying_agent_id=current_agent_id,
                weights=weights
            )
            scored_list.append((mem, score, breakdown))

        # Sort descending by composite score
        scored_list.sort(key=lambda x: x[1], reverse=True)
        return scored_list[:top_candidates]

    def recall_memories(
        self,
        agent_id: str,
        query: str,
        top_k: int = 3,
        current_tick: Optional[int] = None,
        lambda_mmr: float = 0.5
    ) -> List[MemoryItem]:
        """
        Recalls top-k memories for an agent from ChromaDB and memory cache.
        CRITICAL FIX FOR CROSS-AGENT MEMORY LEAKAGE:
        1. When querying ChromaDB, the query strictly filters by where={'agent_id': str(agent_id)}.
           DO NOT query ChromaDB globally without a where filter!
        2. The query filter checks the memory OWNER ('agent_id'), NOT 'origin_agent_id'.
           This correctly fetches both direct experiences (origin_agent_id == agent_id)
           and heard rumors / hearsay (origin_agent_id != agent_id).
        """
        current_agent_id = str(agent_id)
        query_vector = self.embedding_engine.embed_text(query)

        # Retrieve candidates from ChromaDB strictly scoped by agent_id
        if self.collection is not None:
            try:
                # ChromaDB query must strictly filter by the current agent
                results = self.collection.query(
                    query_embeddings=[query_vector],
                    n_results=top_k * 3,
                    where={"agent_id": str(agent_id)}
                )
                if results and results.get("ids") and len(results["ids"]) > 0:
                    res_ids = results["ids"][0]
                    res_docs = results.get("documents", [[]])[0]
                    res_metas = results.get("metadatas", [[]])[0]
                    res_embs = results.get("embeddings", [[]])[0] if results.get("embeddings") is not None else []
                    for idx, m_id in enumerate(res_ids):
                        meta = res_metas[idx] if idx < len(res_metas) else {}
                        mem_agent = str(meta.get("agent_id", current_agent_id))
                        # Prevent cross-agent leakage
                        if mem_agent != current_agent_id:
                            continue
                        if m_id not in self._memory_cache:
                            doc = res_docs[idx] if idx < len(res_docs) else ""
                            emb = res_embs[idx] if idx < len(res_embs) else None
                            prov_str = meta.get("provenance", "DIRECT_OBSERVATION")
                            prov = ProvenanceType.HEARSAY if "HEARSAY" in str(prov_str).upper() else ProvenanceType.DIRECT_OBSERVATION
                            item = MemoryItem(
                                memory_id=m_id,
                                agent_id=current_agent_id,
                                origin_agent_id=str(meta.get("origin_agent_id", current_agent_id)),
                                text_content=doc,
                                tick_timestamp=int(meta.get("tick_timestamp", 0)),
                                importance_score=float(meta.get("importance_score", 5.0)),
                                provenance=prov,
                                geodesic_distance=int(meta.get("geodesic_distance", 0)),
                                embedding=emb
                            )
                            self._memory_cache[m_id] = item
            except Exception:
                pass

        agent_mems = [m for m in self.get_agent_memories(current_agent_id) if str(m.agent_id) == current_agent_id]
        if not agent_mems:
            return []

        eff_tick = current_tick if current_tick is not None else max((m.tick_timestamp for m in agent_mems), default=1)
        mmr_results = self.retrieve_mmr(
            agent_id=current_agent_id,
            query=query,
            current_tick=eff_tick,
            k=top_k,
            lambda_mmr=lambda_mmr
        )
        return [mem for mem, score, breakdown in mmr_results if str(mem.agent_id) == current_agent_id]

    def get_relevant_memories(
        self,
        agent_id: str,
        query: str,
        top_k: int = 3,
        current_tick: Optional[int] = None
    ) -> List[MemoryItem]:
        """
        Alias for recall_memories() strictly filtered by agent_id.
        """
        return self.recall_memories(
            agent_id=agent_id,
            query=query,
            top_k=top_k,
            current_tick=current_tick
        )

    def retrieve_mmr(
        self,
        agent_id: str,
        query: str,
        current_tick: int,
        k: int = 3,
        lambda_mmr: float = 0.5,
        candidate_pool_size: int = 20,
        weights: Optional[Dict[str, float]] = None
    ) -> List[Tuple[MemoryItem, float, Dict[str, float]]]:
        r"""
        Maximal Marginal Relevance (MMR) selection over top-K candidates:
        MMR = argmax_{m in C \ R} [ lambda_mmr * Score(m) - (1 - lambda_mmr) * max_{m' in R} cos(e_m, e_m') ]
        
        Eliminates redundant echo-chamber opinions and selects diverse, high-relevance memories.
        """
        candidates = self.retrieve_scored_candidates(
            agent_id=agent_id,
            query=query,
            current_tick=current_tick,
            top_candidates=candidate_pool_size,
            weights=weights
        )

        if not candidates:
            return []

        if len(candidates) <= k:
            return candidates

        # Selected set R and unselected pool U
        selected: List[Tuple[MemoryItem, float, Dict[str, float]]] = []
        unselected = list(candidates)

        # 1. First item is the one with highest base Score(m)
        first_item = unselected.pop(0)
        selected.append(first_item)

        # 2. Iteratively select remaining items maximizing MMR
        while len(selected) < k and unselected:
            best_mmr_score = -float("inf")
            best_idx = -1

            for idx, (cand_mem, base_score, breakdown) in enumerate(unselected):
                cand_emb = cand_mem.embedding or self.embedding_engine.embed_text(cand_mem.text_content)

                # Find maximum redundancy with already selected items
                max_redundancy = 0.0
                for sel_mem, _, _ in selected:
                    sel_emb = sel_mem.embedding or self.embedding_engine.embed_text(sel_mem.text_content)
                    sim = self.cosine_similarity(cand_emb, sel_emb)
                    if sim > max_redundancy:
                        max_redundancy = sim

                # Formal MMR objective formula
                mmr_val = (lambda_mmr * base_score) - ((1.0 - lambda_mmr) * max_redundancy)

                if mmr_val > best_mmr_score:
                    best_mmr_score = mmr_val
                    best_idx = idx

            if best_idx >= 0:
                selected.append(unselected.pop(best_idx))
            else:
                break

        return selected

    def seed_archetype_memories_if_empty(
        self,
        agent_id: str,
        agent_name: str = "Citizen",
        occupation: str = "Resident",
        current_tick: int = 1
    ):
        """Seeds realistic initial memories for an agent if none exist yet in vector store."""
        existing = self.get_agent_memories(agent_id)
        if len(existing) >= 4:
            return

        import uuid
        occ_lower = (occupation or "citizen").lower()
        if "doctor" in occ_lower or "health" in occ_lower:
            mems = [
                ("Reviewed primary healthcare budget proposal and generic drug procurement briefing.", ProvenanceType.DIRECT_OBSERVATION, agent_id, 0, 8.8, max(0, current_tick - 1)),
                ("Observed critical medical supply shortages and patient queue times at district ward.", ProvenanceType.DIRECT_OBSERVATION, agent_id, 0, 9.2, max(0, current_tick)),
                ("Hospital administrator warned that supply import tariffs could spike antibiotic costs by 18%.", ProvenanceType.HEARSAY, f"admin_peer_{agent_id}", 1, 7.5, max(0, current_tick - 2)),
                ("Medical council report warns of healthcare equipment tariff increases and price inflation.", ProvenanceType.HEARSAY, f"council_{agent_id}", 2, 7.2, max(0, current_tick - 1)),
                ("Attended resident welfare meeting regarding local clinic timings and doctor availability.", ProvenanceType.DIRECT_OBSERVATION, agent_id, 0, 6.0, max(0, current_tick - 3)),
                ("Overheard market vendors discussing general inflation on daily consumer staples.", ProvenanceType.HEARSAY, f"vendor_{agent_id}", 2, 4.8, max(0, current_tick - 4)),
            ]
        elif "farm" in occ_lower or "agri" in occ_lower:
            mems = [
                ("Directly inspected crop yields and calculated diesel irrigation pump expenditure.", ProvenanceType.DIRECT_OBSERVATION, agent_id, 0, 9.0, max(0, current_tick - 1)),
                ("Village cooperative notified farmers of fertilizer subsidy revisions and diesel pricing.", ProvenanceType.HEARSAY, f"coop_lead_{agent_id}", 1, 8.2, max(0, current_tick)),
                ("Paddy buyers in mandi warned that transportation costs will reduce crop sale margins.", ProvenanceType.HEARSAY, f"mandi_agent_{agent_id}", 1, 7.8, max(0, current_tick - 2)),
                ("Read agricultural notice about diesel rate increases cutting harvest profitability.", ProvenanceType.HEARSAY, f"agri_notice_{agent_id}", 2, 7.6, max(0, current_tick - 1)),
                ("Family calculated upcoming debt repayment installment for rural cooperative bank.", ProvenanceType.DIRECT_OBSERVATION, agent_id, 0, 8.5, max(0, current_tick - 3)),
                ("Neighbor mentioned that monsoon arrival is delayed in southern taluks.", ProvenanceType.HEARSAY, f"neighbor_{agent_id}", 1, 5.2, max(0, current_tick - 4)),
            ]
        else:
            mems = [
                (f"Reviewed household utility and grocery bills, noting an uptick in daily living costs.", ProvenanceType.DIRECT_OBSERVATION, agent_id, 0, 8.5, max(0, current_tick - 1)),
                (f"Directly analyzed personal savings buffer and discretionary monthly expenditure.", ProvenanceType.DIRECT_OBSERVATION, agent_id, 0, 8.0, max(0, current_tick)),
                (f"Colleague at work discussed government policy impact on middle-class tax slabs and subsidies.", ProvenanceType.HEARSAY, f"colleague_{agent_id}", 1, 7.4, max(0, current_tick - 2)),
                (f"Workplace coworker warned about rising transport fuel and tariff expenses.", ProvenanceType.HEARSAY, f"peer_{agent_id}", 1, 7.1, max(0, current_tick - 1)),
                (f"Attended neighborhood welfare committee discussion on public infrastructure and safety.", ProvenanceType.DIRECT_OBSERVATION, agent_id, 0, 6.5, max(0, current_tick - 3)),
                (f"Overheard transit commuters complaining about metro fare revisions.", ProvenanceType.HEARSAY, f"commuter_{agent_id}", 2, 4.5, max(0, current_tick - 4)),
            ]

        for text, prov, orig, dist, imp, tick in mems:
            mem_item = MemoryItem(
                memory_id=f"mem_{agent_id}_{uuid.uuid4().hex[:6]}",
                agent_id=agent_id,
                text_content=text,
                tick_timestamp=tick,
                importance_score=imp,
                provenance=prov,
                origin_agent_id=orig,
                geodesic_distance=dist
            )
            self.add_memory(mem_item)

    def audit_memory_retrieval(
        self,
        agent_id: str,
        query: str,
        current_tick: int,
        k: int = 2,
        lambda_mmr: float = 0.5,
        candidate_pool_size: int = 15,
        weights: Optional[Dict[str, float]] = None,
        agent_name: str = "Citizen",
        occupation: str = "Resident"
    ) -> Dict[str, Any]:
        """
        Executes a complete, auditable memory recall pipeline:
        1. Multi-criteria scored retrieval over candidate memory pool.
        2. Maximal Marginal Relevance (MMR) diversification.
        3. Detailed score breakdown (semantic relevance, recency decay, importance, graph proximity, geodesic distance).
        4. Explicit audit trail of suppressed/penalized memories and redundancy similarities.
        """
        self.seed_archetype_memories_if_empty(agent_id, agent_name=agent_name, occupation=occupation, current_tick=current_tick)

        candidates = self.retrieve_scored_candidates(
            agent_id=agent_id,
            query=query,
            current_tick=current_tick,
            top_candidates=candidate_pool_size,
            weights=weights
        )

        total_evaluated = len(self.get_agent_memories(agent_id))

        if not candidates:
            return {
                "agent_id": agent_id,
                "agent_name": agent_name,
                "occupation": occupation,
                "evaluated_memories_count": 0,
                "retrieved_memories": [],
                "suppressed_memories": []
            }

        selected: List[Tuple[MemoryItem, float, Dict[str, float]]] = []
        unselected = list(candidates)

        # 1. Select top candidate by composite score
        first_item = unselected.pop(0)
        selected.append(first_item)

        # 2. Evaluate remaining candidates with MMR
        while len(selected) < k and unselected:
            best_mmr_score = -float("inf")
            best_idx = -1

            for idx, (cand_mem, base_score, breakdown) in enumerate(unselected):
                cand_emb = cand_mem.embedding or self.embedding_engine.embed_text(cand_mem.text_content)

                max_redundancy = 0.0
                for sel_mem, _, _ in selected:
                    sel_emb = sel_mem.embedding or self.embedding_engine.embed_text(sel_mem.text_content)
                    sim = self.cosine_similarity(cand_emb, sel_emb)
                    if sim > max_redundancy:
                        max_redundancy = sim

                mmr_val = (lambda_mmr * base_score) - ((1.0 - lambda_mmr) * max_redundancy)

                # Channel diversification incentive:
                # If currently selected memories are homogeneous in provenance (e.g. only DIRECT_OBSERVATION)
                # and this candidate introduces HEARSAY (or vice versa), reward provenance diversity
                # so the UI demonstrates both [DIRECT_OBSERVATION] and [HEARSAY] channels immediately.
                selected_provs = {m.provenance for m, _, _ in selected}
                if cand_mem.provenance not in selected_provs and len(selected_provs) == 1:
                    mmr_val += 0.15

                if mmr_val > best_mmr_score:
                    best_mmr_score = mmr_val
                    best_idx = idx

            if best_idx >= 0:
                selected.append(unselected.pop(best_idx))
            else:
                break

        # Collect suppressed / discarded items
        suppressed_memories: List[Dict[str, Any]] = []
        for cand_mem, base_score, breakdown in unselected:
            cand_emb = cand_mem.embedding or self.embedding_engine.embed_text(cand_mem.text_content)
            max_redundancy = 0.0
            for sel_mem, _, _ in selected:
                sel_emb = sel_mem.embedding or self.embedding_engine.embed_text(sel_mem.text_content)
                sim = self.cosine_similarity(cand_emb, sel_emb)
                if sim > max_redundancy:
                    max_redundancy = sim

            mmr_val = (lambda_mmr * base_score) - ((1.0 - lambda_mmr) * max_redundancy)
            if cand_mem.provenance in (ProvenanceType.HEARSAY, "HEARSAY"):
                is_direct = False
            elif cand_mem.provenance in (ProvenanceType.DIRECT_OBSERVATION, "DIRECT_OBSERVATION"):
                is_direct = True
            else:
                is_direct = (cand_mem.agent_id == cand_mem.origin_agent_id)

            suppression_reason = (
                f"Echo-Chamber Redundancy penalty: {round(max_redundancy * 100, 1)}% semantic overlap with selected memory"
                if max_redundancy >= 0.65
                else f"Penalized by MMR diversification (MMR score {round(mmr_val, 3)} vs base {round(base_score, 3)})"
            )

            suppressed_memories.append({
                "memory_id": cand_mem.memory_id,
                "text_content": cand_mem.text_content,
                "provenance": "DIRECT_OBSERVATION" if is_direct else "HEARSAY",
                "composite_score": round(float(base_score), 4),
                "similarity_to_selected": round(float(max_redundancy), 4),
                "mmr_score": round(float(mmr_val), 4),
                "suppression_reason": suppression_reason
            })

        retrieved_memories = []
        for mem, score, breakdown in selected:
            if mem.provenance in (ProvenanceType.HEARSAY, "HEARSAY"):
                is_direct = False
            elif mem.provenance in (ProvenanceType.DIRECT_OBSERVATION, "DIRECT_OBSERVATION"):
                is_direct = True
            else:
                is_direct = (mem.agent_id == mem.origin_agent_id)
            geo_dist = breakdown.get("geodesic_distance", 0 if is_direct else 1)
            retrieved_memories.append({
                "memory_id": mem.memory_id,
                "text_content": mem.text_content,
                "provenance": "DIRECT_OBSERVATION" if is_direct else "HEARSAY",
                "composite_score": round(float(score), 4),
                "score_breakdown": {
                    "semantic_rel": round(float(breakdown.get("semantic_rel", breakdown.get("relevance", 0.0))), 4),
                    "recency_decay": round(float(breakdown.get("recency_decay", breakdown.get("recency", 0.0))), 4),
                    "importance": round(float(breakdown.get("importance", 0.0)), 4),
                    "graph_proximity": round(float(breakdown.get("graph_proximity", breakdown.get("graph", 0.0))), 4),
                    "geodesic_distance": int(geo_dist)
                }
            })

        return {
            "agent_id": agent_id,
            "agent_name": agent_name,
            "occupation": occupation,
            "evaluated_memories_count": total_evaluated,
            "retrieved_memories": retrieved_memories[:k],
            "suppressed_memories": suppressed_memories[:5]
        }
