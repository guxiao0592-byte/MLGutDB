import os
import threading

try:
    from config_loader import load_env_file
    from rag_services import AdviceEngine, GraphService, RagService
except ImportError:
    from .config_loader import load_env_file
    from .rag_services import AdviceEngine, GraphService, RagService

load_env_file(override=True)


DEFAULT_NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
DEFAULT_NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
DEFAULT_NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "your_password")


class RagIntegrationManager:
    def __init__(self):
        self._lock = threading.Lock()
        self._graph_service = None
        self._rag_service = None
        self._advice_engine = None

    def _build_services(self):
        graph_service = GraphService(
            uri=DEFAULT_NEO4J_URI,
            user=DEFAULT_NEO4J_USER,
            password=DEFAULT_NEO4J_PASSWORD,
        )
        rag_service = RagService(graph_service=graph_service)
        advice_engine = AdviceEngine()
        return graph_service, rag_service, advice_engine

    def ensure_ready(self):
        if self._rag_service is not None:
            return

        with self._lock:
            if self._rag_service is not None:
                return
            self._graph_service, self._rag_service, self._advice_engine = self._build_services()

    @property
    def graph_service(self):
        self.ensure_ready()
        return self._graph_service

    @property
    def rag_service(self):
        self.ensure_ready()
        return self._rag_service

    @property
    def advice_engine(self):
        self.ensure_ready()
        return self._advice_engine

    def health(self):
        self.ensure_ready()
        neo4j_ok = self.graph_service.ping()
        return {
            "status": "ok" if neo4j_ok else "degraded",
            "neo4j": neo4j_ok,
            "llm_available": self.rag_service.llm_available(),
            "neo4j_uri": DEFAULT_NEO4J_URI,
        }

    def ask(self, question: str, use_llm: bool = True):
        self.ensure_ready()
        return self.rag_service.answer_question_compact(question=question, use_llm=use_llm)

    def debug(self, question: str, use_llm: bool = True):
        self.ensure_ready()
        return self.rag_service.answer_question(question=question, use_llm=use_llm)

    def advice(self, name: str):
        self.ensure_ready()
        report = self.graph_service.get_microorganism_report(name)
        if not report.get("found"):
            return {
                "ok": False,
                "message": f"Microorganism not found: {name}",
            }
        return self.advice_engine.analyze_microorganism_report(report)

    def close(self):
        if self._graph_service is not None:
            self._graph_service.close()


rag_manager = RagIntegrationManager()
