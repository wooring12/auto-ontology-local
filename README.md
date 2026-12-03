<div align="center">

# auto-ontology-local

**NVIDIA `auto-ontology`를 SGLang · vLLM 오프라인 로컬 모델과 한국어 응답 환경으로 구동하기 위한 Docker Compose 오버레이 & 패치 모음**

[![Upstream Base](https://img.shields.io/badge/Upstream-NVIDIA%2Fauto--ontology-76B900?logo=nvidia&logoColor=white)](https://github.com/NVIDIA/auto-ontology)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Docker Compose](https://img.shields.io/badge/Docker-Compose%20Override-2496ED?logo=docker&logoColor=white)](./compose.local.yaml)
[![Vector DB](https://img.shields.io/badge/pgvector-halfvec%20HNSW-4169E1?logo=postgresql&logoColor=white)](./patches/postgres.py)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](https://www.apache.org/licenses/LICENSE-2.0)

<br/>

<p>
  <a href="#quick-start">
    <img src="https://img.shields.io/badge/Quick%20Start-Local%20Stack-1f6feb?style=for-the-badge&logo=rocket&logoColor=white" alt="Quick Start"/>
  </a>
  <a href="#architecture">
    <img src="https://img.shields.io/badge/Architecture-System%20Map-8957e5?style=for-the-badge&logo=diagramsdotnet&logoColor=white" alt="Architecture"/>
  </a>
  <a href="./README.local.md">
    <img src="https://img.shields.io/badge/Overlay%20Notes-README.local.md-238636?style=for-the-badge&logo=git&logoColor=white" alt="Overlay Notes"/>
  </a>
</p>

[Demo](#demo) · [Tech Stack](#tech-stack) · [Architecture](#architecture) · [Key Features](#key-features) · [Installation](#download--installation) · [Quick Start](#quick-start) · [Project Structure](#project-structure) · [References](#references--inspirations)

</div>

---

## Demo

<div align="center">
  <img src="./docs/demo.gif" alt="auto-ontology-local demo" width="100%"/>
</div>

`auto-ontology-local`은 원본 [NVIDIA/auto-ontology](https://github.com/NVIDIA/auto-ontology) (기준 커밋 `c447003f72a822301e927196a4ecb5b597c308d5`)의 `.git` 히스토리를 건드리지 않고, NVIDIA NIM/API 대신 서버 내부 **SGLang(`Qwen3.8-27B`) · vLLM 오프라인 풀링(`Qwen3-Embedding-0.6B`, `BAAI/bge-reranker-v2-m3`) · 로컬 `127.0.0.1` 포트 바인딩 · 한국어 SQL 설명/결과 요약**을 덧씌우기 위한 최소 오버레이 저장소입니다.

---

## Tech Stack

<div align="center">

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Docker](https://img.shields.io/badge/Docker%20Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL%20%2B%20pgvector-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)
![Pydantic](https://img.shields.io/badge/Pydantic%20v2-E92063?style=for-the-badge&logo=pydantic&logoColor=white)
![vLLM](https://img.shields.io/badge/vLLM%20v0.17.0-000000?style=for-the-badge&logo=nvidia&logoColor=white)
![SGLang](https://img.shields.io/badge/SGLang-Qwen3.8--27B-6741d9?style=for-the-badge&logo=fastapi&logoColor=white)

</div>

---

## Architecture

<div align="center">
  <img src="./docs/architecture.svg" alt="auto-ontology-local architecture" width="100%"/>
</div>

> **오버레이 구조 (`.git-local`)**: 원본 `NVIDIA/auto-ontology` 클론 내부에 별도 Git 디렉터리(`.git-local`)로 공존하며, `compose.local.yaml`이 `patches/*.py`를 `ao-backend`와 `ao-ingestion` 컨테이너 내부로 읽기 전용(`:ro`) 마운트합니다. 모든 노출 포트는 공용 서버 외부 비공개를 위해 `127.0.0.1`에만 바인딩됩니다.

---

## Key Features

| 영역 | 원본(`NVIDIA/auto-ontology`) | `auto-ontology-local` 오버레이 처리 |
| :--- | :--- | :--- |
| **로컬 LLM · 임베딩 · 리랭킹** | 외부 NVIDIA NIM / API 엔드포인트 의존 | `compose.local.yaml`로 내부 SGLang(`Qwen3.8-27B`, 별칭 `qwen-llm`) 및 오프라인 vLLM 풀링(`Qwen3-Embedding-0.6B`, `BAAI/bge-reranker-v2-m3`, `HF_HUB_OFFLINE=1`) 연결 |
| **OpenAI 호환 구조화 출력** | `ChatNVIDIA` 기본 경로 및 다중 `SystemMessage` 인터리빙 | [`patches/llm_invoke.py`](./patches/llm_invoke.py)에서 `LLM_CLIENT=openai` 분기 시 `ChatOpenAI`(`json_schema`) 사용, Qwen 템플릿 제약 대응을 위해 모든 `system`/`developer` 메시지를 선두로 병합, `$`-접두 아티팩트 키 제거(`StrictLLMOutputModel`) |
| **동시성 · 타임아웃 · 폴백 제어** | 고정 동시성/기본 타임아웃 | `LLM_MAX_INFLIGHT`, `limit_inflight`, `LLM_INVOKE_TIMEOUT_S`(기본 120s), 429/503/타임아웃 지수 백오프 재시도 및 non-reasoning → reasoning 모델 폴백 |
| **가변 임베딩 차원 & HNSW 인덱스** | 2048차원 고정 및 기본 벡터 저장 | [`patches/postgres.py`](./patches/postgres.py)에서 `EMBED_DIMENSIONS` 환경변수화(기본 `2048`) 및 `halfvec` 컬럼 전환 + `hnsw (embedding halfvec_cosine_ops)` 인덱스 자동 생성 |
| **한국어 SQL 설명 & 결과 요약** | 영문 위주 설명 및 계산 설명 단독 출력 | [`patches/text_to_sql_models.py`](./patches/text_to_sql_models.py) · [`patches/text_to_sql_prompts.py`](./patches/text_to_sql_prompts.py)에 질문 언어 일치(`Korean question -> Korean`) 지시 추가, [`patches/response.py`](./patches/response.py)에서 `AO_RESULT_ANSWER=1` 시 DB 실행 행 기반 직접 요약 + 최대 12행 마크다운 표 선행 삽입(`<think>...</think>` 제거) |
| **포트 격리 & 컨테이너 네이밍** | 기본 Compose 서비스명 및 외부 포트 바인딩 | 모든 컨테이너 `ao-*` 접두사 통일 및 `127.0.0.1` 루프백 바인딩(`3300` UI, `3301` 백엔드, `3302` 인제스천, `5052` pgAdmin, `${POSTGRES_PORT}` DB) |

---

## Download & Installation

이 저장소는 원본 [NVIDIA/auto-ontology](https://github.com/NVIDIA/auto-ontology) 위에 덧씌우는 **오버레이 파일(`compose.local.yaml`, `patches/`)**만 포함합니다.

### 1. 원본 저장소 및 로컬 오버레이 배치

```bash
# 1) NVIDIA/auto-ontology 원본 클론 (기준 커밋 체크아웃)
git clone https://github.com/NVIDIA/auto-ontology.git
cd auto-ontology
git checkout c447003f72a822301e927196a4ecb5b597c308d5

# 2) auto-ontology-local 오버레이 파일 배치
git clone https://github.com/wooring12/auto-ontology-local.git ../auto-ontology-local
cp ../auto-ontology-local/compose.local.yaml ./compose.local.yaml
mkdir -p ./patches
cp ../auto-ontology-local/patches/* ./patches/
```

> 기존 `.git`을 유지하면서 오버레이 변경분만 별도 Git으로 추적하려면 [README.local.md](./README.local.md) 안내대로 `--git-dir=.git-local --work-tree=.` 방식을 사용할 수 있습니다.

### 2. 볼륨 마운트 & 오프라인 모델 경로 확인

[`compose.local.yaml`](./compose.local.yaml)은 기본 마운트 경로로 서버 표준 경로(`/srv/apps/auto-ontology/...`, `/srv/huggingface/hub/...`)를 참조합니다. 배포 서버 환경에 맞게 호스트 경로와 `.env`(`POSTGRES_PORT`, `LLM_CLIENT=openai`, `EMBED_DIMENSIONS` 등)를 점검하세요.

| 서비스 | 컨테이너명 | 로컬 바인딩 | 모델 / 마운트 역할 |
| :--- | :--- | :--- | :--- |
| `auto-ontology-frontend` | `ao-frontend` | `127.0.0.1:3300:3000` | 웹 UI |
| `auto-ontology` | `ao-backend` | `127.0.0.1:3301:3001` | `postgres.py`, `llm_invoke.py` 마운트 (`:ro`) |
| `ingestion-service` | `ao-ingestion` | `127.0.0.1:3302:3002` | `postgres.py`, `llm_invoke.py` 마운트 (`:ro`) |
| `postgres` | `ao-postgres` | `127.0.0.1:${POSTGRES_PORT}:5432` | PostgreSQL + `pgvector` 데이터 영속화 |
| `pgadmin` | `ao-pgadmin` | `127.0.0.1:5052:80` | DB 관리 UI |
| `ao-embed` | `ao-embed` | 내부 `8000` (`GPU 0`) | `vllm/vllm-openai:v0.17.0` (`Qwen3-Embedding-0.6B`, `--runner pooling`) |
| `ao-rerank` | `ao-rerank` | 내부 `8000` (`GPU 0`) | `vllm/vllm-openai:v0.17.0` (`BAAI/bge-reranker-v2-m3`, `--runner pooling`) |

---

## Quick Start

### 1. 로컬 오버레이 스택 기동

```bash
docker compose -p auto-ontology -f docker-compose.yml -f compose.local.yaml up -d
```

### 2. 상태 및 패치 환경변수 확인

```bash
# 컨테이너 상태 점검
docker compose -p auto-ontology -f docker-compose.yml -f compose.local.yaml ps

# 주요 패치 환경변수 (ao-backend / ao-ingestion)
# LLM_CLIENT=openai              # SGLang·vLLM OpenAI 호환 엔드포인트 사용
# EMBED_DIMENSIONS=2048          # pgvector halfvec HNSW 차원 설정
# AO_RESULT_ANSWER=1             # SQL 실행 결과 기반 한국어 직접 요약 활성화 (기본값 1)
# LLM_INVOKE_TIMEOUT_S=120       # 요청 타임아웃(초)
# LLM_MAX_INFLIGHT=0             # 전역 동시 LLM 호출 상한 (0=제한 없음)
```

### 3. SGLang 기준 실행 인자 참고

[`patches/sglang_cmd_before.json`](./patches/sglang_cmd_before.json)에는 로컬 연동에 사용된 `Qwen3.8-27B` SGLang 서버 기준 플래그(`--port 30000`, `--context-length 131072`, `--reasoning-parser qwen3`, `--tool-call-parser qwen3_coder`, `--attention-backend triton`)가 기록되어 있습니다.

### 4. `.git-local` 오버레이 관리 (선택)

```bash
git --git-dir=.git-local --work-tree=. status
git --git-dir=.git-local --work-tree=. add -f <파일>
```

---

## Project Structure

```text
auto-ontology-local/
├── README.md                        # 프로젝트 문서 (아키텍처 · 데모 · 가이드)
├── README.local.md                  # .git-local 오버레이 기준 커밋 및 사용 메모
├── compose.local.yaml               # 로컬 SGLang · 오프라인 vLLM · 127.0.0.1 포트 오버라이드
├── docs/
│   ├── architecture.svg             # Excalidraw 스타일 로컬 아키텍처 다이어그램
│   └── demo.gif                     # 오버레이 확인 및 Compose 기동 데모
└── patches/
    ├── llm_invoke.py                # ChatOpenAI(LLM_CLIENT=openai) · Qwen system 병합 · 재시도/폴백
    ├── postgres.py                  # PGVectorStore v2 · EMBED_DIMENSIONS 환경변수화 · halfvec HNSW
    ├── response.py                  # SQL 실행 행 기반 다국어/한국어 직접 요약(AO_RESULT_ANSWER)
    ├── sglang_cmd_before.json       # Qwen3.8-27B SGLang 서버 기준 실행 인자 스냅샷
    ├── text_to_sql_models.py        # Pydantic v2 구조화 스키마 · 질문 언어 응답 규칙
    └── text_to_sql_prompts.py       # 다중 SQL 방언 규칙 · 증거/값 앵커 · 언어 일치 프롬프트
```

---

## References & Inspirations

| 분류 | 레퍼런스 | 반영 및 연동 사항 |
| :--- | :--- | :--- |
| **Upstream Project** | [NVIDIA/auto-ontology](https://github.com/NVIDIA/auto-ontology) | 기반 아키텍처 및 패치 대상 원본 (`c447003f72a822301e927196a4ecb5b597c308d5`) |
| **Local LLM Serving** | [SGLang (`sgl-project/sglang`)](https://github.com/sgl-project/sglang) | `Qwen3.8-27B` 추론 및 `qwen3` 리즈닝 · `qwen3_coder` 툴콜 파서 연동 |
| **Offline Embedding & Rerank** | [vLLM (`vllm-project/vllm`)](https://github.com/vllm-project/vllm) · [Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) · [BAAI/bge-reranker-v2-m3](https://huggingface.co/BAAI/bge-reranker-v2-m3) | `vllm/vllm-openai:v0.17.0` `--runner pooling` 오프라인 서빙 |
| **Vector Store & Indexing** | [langchain-postgres](https://github.com/langchain-ai/langchain-postgres) · [pgvector](https://github.com/pgvector/pgvector) | `PGVectorStore` v2 API 및 2000차원 초과 벡터용 `halfvec` HNSW 코사인 인덱스 |
| **LLM Client & Schema** | [LangChain OpenAI](https://python.langchain.com/docs/integrations/chat/openai/) · [Pydantic v2](https://docs.pydantic.dev/) | `ChatOpenAI` 구조화 출력(`json_schema`) 및 엄격 검증 모델(`ConfigDict(extra="forbid")`) |

---

## License

`patches/` 하위 파이썬 파일들은 원본 [NVIDIA/auto-ontology](https://github.com/NVIDIA/auto-ontology)의 `Apache-2.0` 라이선스(`SPDX-License-Identifier: Apache-2.0`, Copyright NVIDIA CORPORATION & AFFILIATES)를 유지합니다.
