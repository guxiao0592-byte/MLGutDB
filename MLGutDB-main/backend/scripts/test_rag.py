import json
import os
import sys
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BASE_DIR.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config_loader import load_env_file
from backend.rag_services.graph_service import GraphService
from backend.rag_services.rag_service import RagService

load_env_file(override=True)


NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "")


def pretty_print(title: str, data):
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)
    print(json.dumps(data, ensure_ascii=False, indent=2))


def main():
    if len(sys.argv) < 2:
        print("用法:")
        print('  python backend/scripts/test_rag.py "Bacteroides ovatus和阿尔兹海默症的关系是什么？"')
        sys.exit(1)

    if not NEO4J_PASSWORD:
        print("[ERROR] 未检测到 NEO4J_PASSWORD 环境变量。")
        print('请先设置：export NEO4J_PASSWORD="your_password"')
        sys.exit(1)

    question = sys.argv[1]

    graph_service = GraphService(
        uri=NEO4J_URI,
        user=NEO4J_USER,
        password=NEO4J_PASSWORD,
    )
    rag_service = RagService(graph_service=graph_service)

    try:
        compact = rag_service.answer_question_compact(question=question, use_llm=True)
        pretty_print("RAG COMPACT RESULT", compact)

        if not rag_service.llm_available():
            print("\n[INFO] 当前未检测到完整的 LLM 配置。")
            print("请设置以下环境变量后再试：")
            print('  export LLM_BASE_URL="https://your-openai-compatible-endpoint/v1"')
            print('  export LLM_API_KEY="your_api_key"')
            print('  export LLM_MODEL="your_model_name"')

    finally:
        graph_service.close()


if __name__ == "__main__":
    main()
