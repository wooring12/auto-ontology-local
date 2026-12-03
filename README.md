<div align="center">

# auto-ontology-local

**NVIDIA `auto-ontology`를 로컬 SGLang · 오프라인 vLLM · PostgreSQL(pgvector)과 한국어 응답 환경으로 구동하는 오버레이 & 패치 패키지**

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

`auto-ontology-local`은 [NVIDIA/auto-ontology](https://github.com/NVIDIA/auto-ontology)를 외부 클라우드 API(NVIDIA NIM) 없이 **사내 GPU 서버의 로컬 모델만으로 완전히 구동**할 수 있게 해 주는 경량 오버레이 패키지입니다. 원본 저장소 코드를 직접 수정하지 않고 Docker Compose 오버라이드와 읽기 전용 패치만 덧씌워, **SGLang(`Qwen3.8-27B`) 온톨로지 추출 · 오프라인 vLLM 임베딩/리랭킹 · PostgreSQL `pgvector` 고속 검색 · 한국어 Text-to-SQL 직접 요약**까지 즉시 사용할 수 있습니다.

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

> **비침투 오버레이 구조**: 원본 `NVIDIA/auto-ontology` 코드를 덮어쓰지 않고 `compose.local.yaml`로 `patches/*.py`를 `ao-backend`와 `ao-ingestion` 컨테이너에 읽기 전용(`:ro`) 마운트합니다. 모든 웹·DB 포트는 외부 노출을 막기 위해 `127.0.0.1` 루프백에만 바인딩됩니다.

---

## Key Features

| 영역 | 기존 원본(`NVIDIA/auto-ontology`) | `auto-ontology-local` 개선 사항 |
| :--- | :--- | :--- |
| **완전 로컬 모델 구동** | 외부 NVIDIA NIM / 클라우드 API 필요 | `compose.local.yaml`로 사내 SGLang(`Qwen3.8-27B`, 별칭 `qwen-llm`)과 오프라인 vLLM 임베딩(`Qwen3-Embedding-0.6B`)·리랭커(`BAAI/bge-reranker-v2-m3`, `HF_HUB_OFFLINE=1`)를 직접 연결 |
| **안정적인 구조화 출력(JSON)** | `ChatNVIDIA` 전용 경로로 로컬 OpenAI 호환 모델 호환성 부족 | [`patches/llm_invoke.py`](./patches/llm_invoke.py)에서 `LLM_CLIENT=openai` 시 `ChatOpenAI`(`json_schema`)를 사용하고, Qwen 템플릿 제약에 맞춰 시스템 메시지를 선두로 자동 병합하며 불필요한 `$` 아티팩트 키를 제거 |
| **동시성·타임아웃·재시도 제어** | 대량 문서 추출 시 타임아웃이나 일시 오류에 취약 | 동시 호출 상한(`LLM_MAX_INFLIGHT`), 요청 타임아웃(`LLM_INVOKE_TIMEOUT_S`, 기본 120s), 429/503 지수 백오프 재시도 및 non-reasoning → reasoning 자동 폴백 지원 |
| **고차원 벡터 저장 & 빠른 검색** | 2048차원 고정 및 기본 벡터 인덱스 | [`patches/postgres.py`](./patches/postgres.py)에서 `EMBED_DIMENSIONS` 환경변수화(기본 `2048`) 및 `halfvec` 전환 + `hnsw (embedding halfvec_cosine_ops)` 인덱스 자동 생성 |
| **한국어 SQL 설명 & 결과 요약** | 영문 위주 설명과 SQL 계산식만 출력 | [`patches/text_to_sql_models.py`](./patches/text_to_sql_models.py) · [`patches/text_to_sql_prompts.py`](./patches/text_to_sql_prompts.py)로 질문 언어에 맞춘 한국어 응답을 유도하고, [`patches/response.py`](./patches/response.py)에서 `AO_RESULT_ANSWER=1` 시 실제 DB 조회 행 기반 핵심 요약 + 마크다운 표(최대 12행)를 깔끔하게 출력(`<think>` 태그 자동 제거) |
| **안전한 로컬 포트 격리** | 기본 서비스명과 전체 인터페이스 포트 개방 | 모든 컨테이너명을 `ao-*`로 통일하고 `127.0.0.1`에만 바인딩(`3300` UI, `3301` 백엔드, `3302` 인제스천, `5052` pgAdmin, `${POSTGRES_PORT}` DB) |

---

## Download & Installation

이 저장소는 원본 [NVIDIA/auto-ontology](https://github.com/NVIDIA/auto-ontology) (기준 커밋 `c447003f72a822301e927196a4ecb5b597c308d5`) 위에 얹어 쓰는 오버레이 파일(`compose.local.yaml`, `patches/`)을 제공합니다.

### 1. 원본 저장소와 로컬 오버레이 배치

```bash
# 1) NVIDIA/auto-ontology 원본 클론 (기준 커밋 체크아웃)
git clone https://github.com/NVIDIA/auto-ontology.git
cd auto-ontology
git checkout c447003f72a822301e927196a4ecb5b597c308d5

# 2) auto-ontology-local 오버레이 파일 복사
git clone https://github.com/wooring12/auto-ontology-local.git ../auto-ontology-local
cp ../auto-ontology-local/compose.local.yaml ./compose.local.yaml
mkdir -p ./patches
cp ../auto-ontology-local/patches/* ./patches/
```

> 원본 `.git` 히스토리를 유지하면서 오버레이 변경분만 별도로 버전 관리하려면 [README.local.md](./README.local.md)의 `.git-local` 방식을 참고하세요.

### 2. 볼륨 경로 및 오프라인 모델 확인

[`compose.local.yaml`](./compose.local.yaml)은 데이터 및 모델 마운트 기본 경로로 `/srv/apps/auto-ontology/...`, `/srv/huggingface/hub/...`를 사용합니다. 실행 전 호스트 경로와 `.env`(`POSTGRES_PORT`, `LLM_CLIENT=openai`, `EMBED_DIMENSIONS`)를 서버 환경에 맞게 조정하세요.

| 서비스 | 컨테이너명 | 로컬 바인딩 | 역할 및 모델 |
| :--- | :--- | :--- | :--- |
| `auto-ontology-frontend` | `ao-frontend` | `127.0.0.1:3300:3000` | 웹 UI |
| `auto-ontology` | `ao-backend` | `127.0.0.1:3301:3001` | 백엔드 API (`postgres.py`, `llm_invoke.py` 마운트) |
| `ingestion-service` | `ao-ingestion` | `127.0.0.1:3302:3002` | 문서 수집·추출 서비스 (`postgres.py`, `llm_invoke.py` 마운트) |
| `postgres` | `ao-postgres` | `127.0.0.1:${POSTGRES_PORT}:5432` | PostgreSQL + `pgvector` 저장소 |
| `pgadmin` | `ao-pgadmin` | `127.0.0.1:5052:80` | DB 관리 웹 도구 |
| `ao-embed` | `ao-embed` | 내부 `8000` (`GPU 0`) | `vllm/vllm-openai:v0.17.0` (`Qwen3-Embedding-0.6B`, `--runner pooling`) |
| `ao-rerank` | `ao-rerank` | 내부 `8000` (`GPU 0`) | `vllm/vllm-openai:v0.17.0` (`BAAI/bge-reranker-v2-m3`, `--runner pooling`) |

---

## Quick Start

### 1. 로컬 오버레이 스택 실행

```bash
docker compose -p auto-ontology -f docker-compose.yml -f compose.local.yaml up -d
```

### 2. 상태 점검 및 주요 환경변수

```bash
# 실행 중인 컨테이너 상태 확인
docker compose -p auto-ontology -f docker-compose.yml -f compose.local.yaml ps

# 주요 패치 환경변수 (ao-backend / ao-ingestion)
# LLM_CLIENT=openai              # 로컬 SGLang·vLLM OpenAI 호환 엔드포인트 사용
# EMBED_DIMENSIONS=2048          # pgvector halfvec HNSW 임베딩 차원
# AO_RESULT_ANSWER=1             # SQL 실행 결과 기반 한국어 직접 요약 활성화 (기본값 1)
# LLM_INVOKE_TIMEOUT_S=120       # LLM 호출 타임아웃(초)
# LLM_MAX_INFLIGHT=0             # 동시 LLM 호출 상한 (0=제한 없음)
```

### 3. SGLang 서버 실행 옵션 참고

[`patches/sglang_cmd_before.json`](./patches/sglang_cmd_before.json)에 로컬 연동 검증에 사용한 `Qwen3.8-27B` SGLang 실행 인자(`--port 30000`, `--context-length 131072`, `--reasoning-parser qwen3`, `--tool-call-parser qwen3_coder`, `--attention-backend triton`)가 정리되어 있습니다.

### 4. `.git-local` 오버레이 추적 (선택)

```bash
git --git-dir=.git-local --work-tree=. status
git --git-dir=.git-local --work-tree=. add -f <파일>
```

---

## Project Structure

```text
auto-ontology-local/
├── README.md                        # 프로젝트 소개 · 데모 · 설치 가이드
├── README.local.md                  # .git-local 오버레이 기준 커밋 및 사용 메모
├── compose.local.yaml               # 로컬 SGLang · 오프라인 vLLM · 127.0.0.1 포트 오버라이드
├── docs/
│   ├── architecture.svg             # 로컬 아키텍처 다이어그램
│   └── demo.gif                     # 수집 · SPO 추출 · 지식 그래프 · 한국어 질의 데모
└── patches/
    ├── llm_invoke.py                # ChatOpenAI(LLM_CLIENT=openai) · Qwen system 병합 · 재시도/폴백
    ├── postgres.py                  # PGVectorStore v2 · EMBED_DIMENSIONS 설정 · halfvec HNSW
    ├── response.py                  # SQL 실행 행 기반 한국어 직접 요약(AO_RESULT_ANSWER)
    ├── sglang_cmd_before.json       # Qwen3.8-27B SGLang 서버 실행 인자 스냅샷
    ├── text_to_sql_models.py        # Pydantic v2 구조화 스키마 · 질문 언어 응답 규칙
    └── text_to_sql_prompts.py       # 다중 SQL 방언 규칙 · 근거 앵커 · 언어 일치 프롬프트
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
