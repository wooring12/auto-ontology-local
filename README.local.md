# auto-ontology 로컬 수정분

- 원본: https://github.com/NVIDIA/auto-ontology (기준 커밋 c447003f72a822301e927196a4ecb5b597c308d5)
- 이 저장소는 원본 위에 덧붙인 파일만 담음: `patches/*.py`, `patches/sglang_cmd_before.json`, `compose.local.yaml`
- 위치: 원본 복제 폴더 안의 별도 git 폴더 `.git-local` (원본 `.git`은 변경 없음)
- 사용: `git --git-dir=.git-local --work-tree=. status` / 추가는 `add -f <파일>`
