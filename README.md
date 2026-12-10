# Claude 스킬: GitHub 핸드오프 개발 워크플로우

회사 GPU 서버처럼 Claude가 직접 접근할 수 없는 Linux 환경에서 쓸 도구를, Claude가 GitHub 리포에 구현하고
사용자는 회사가 허용한 `git clone` / `git pull`로 받아 실행하는 방식을 Claude 스킬로 정리했습니다.
아래 네 프로젝트에서 반복해서 쓴 방식을 그대로 옮겼습니다.

**설치와 사용법은 [사용자 매뉴얼](docs/MANUAL.md)을 보세요.**

| 프로젝트 | 무엇 | 이 스킬에 들어간 것 |
|---|---|---|
| [subtask_labeling_gui](https://github.com/Seungtae451/subtask_labeling_gui) | LeRobot 영상 서브태스크 라벨링 + 로컬 VLM 초안 | 127.0.0.1 표준 라이브러리 서버, Host 검사, 완전 오프라인, 원본 백업·원자적 저장, DESIGN.md |
| [Supermimic_GUI](https://github.com/Seungtae451/Supermimic_GUI) | SOMA 리타게팅 → SuperMimic 학습 GUI | 공식 코드를 서브모듈로 고정, upstream별 venv, 100MB 넘는 휠 분할 동봉, 사내 미러용 `relax_pins.py`, 드라이버별 CUDA 선택, 로그 기반 수정 루프 |
| [Image_Augmentation_GUI](https://github.com/Seungtae451/Image_Augmentation_GUI) | LeRobot 영상 오프라인 증강 | 모든 휠 + uv 동봉으로 인덱스 없이 설치, SHA256SUMS, selftest를 setup 마지막에 |
| [Real_to_sim](https://github.com/Seungtae451/Real_to_sim) | 영상 → Isaac Sim 장면 (Claude Code 에이전트) | 서브모듈 + setup 단계 확장(`--isaac`, `--full`), API 키 처리, 가짜 실행 파일로 selftest |

## 구성

```
skills/github-handoff-workflow/
├── SKILL.md                       # 작업 순서, 리포 구조, 설치 규칙, 검증, 전달, 수정 루프, 체크리스트
├── references/
│   ├── offline-setup.md           # 휠 동봉, setup.sh 단계, 서브모듈 upstream, 사내 미러/인증서 변수
│   ├── app-pattern.md             # 로컬 브라우저 GUI 서버·화면·selftest 규칙
│   ├── docs.md                    # README / MANUAL / DESIGN 틀
│   └── troubleshooting.md         # 회사 머신 로그 → 원인 → 처리 표
├── templates/
│   ├── scripts/setup.sh, run_gui.sh
│   ├── app/app.py, page.html      # 바로 돌아가는 최소 앱 (selftest 포함)
│   ├── DESIGN.md, .gitignore, .gitattributes
└── scripts/vendor_wheels.sh       # 대상(Linux x86_64, CPython 3.12) 휠 받기 + 95MB 분할 + SHA256SUMS
```

템플릿은 이 리포에서 실제로 확인했습니다: `vendor_wheels.sh`로 numpy/pyarrow/uv 휠을 받고(분할 포함), uv를 PATH에서 뺀 상태로
`setup.sh`를 돌려 동봉 uv 풀기 → 오프라인 설치 → selftest까지 통과, 휠 하나를 망가뜨리면 SHA256 단계에서 멈춤, 화면은 Playwright로
실행/중지와 콘솔 오류 없음 확인.

## 설치

Claude Code (CLI, 데스크톱, 웹)에서:

```bash
# 모든 프로젝트에서 쓰기
mkdir -p ~/.claude/skills && cp -r skills/github-handoff-workflow ~/.claude/skills/
# 또는 특정 리포에서만 쓰기
mkdir -p <repo>/.claude/skills && cp -r skills/github-handoff-workflow <repo>/.claude/skills/
```

claude.ai에서는 `skills/github-handoff-workflow` 폴더를 zip으로 묶어 설정의 Skills 메뉴에서 올립니다.

## 쓰는 법

Claude에게 이렇게 말하면 스킬이 쓰입니다:

> 회사 GPU 서버에서 쓸 ○○ GUI를 만들어 줘. 회사 서버는 인터넷이 막혀 있고 GitHub에서 clone/pull만 돼.

Claude는 DESIGN.md → 구현 → 오프라인 설치 스크립트 → selftest/브라우저 점검 → 매뉴얼 → PR 순서로 작업하고,
회사 머신에서 칠 명령(`git clone ...`, `bash scripts/setup.sh`, `bash scripts/run_gui.sh`)을 줍니다.
설치나 실행이 실패하면 마지막 수십 줄 로그를 붙여 주면 원인을 찾아 setup.sh/코드에서 고친 PR을 다시 엽니다.

회사가 허용한 경로(GitHub, 사내 PyPI 미러)만 쓰며, 회사 데이터·비밀번호·토큰·내부 주소·사내 인증서는 리포에 올리지 않고
실행할 때 환경 변수(`PYPI_MIRROR`, `SSL_CERT_FILE`)로만 넘깁니다.
