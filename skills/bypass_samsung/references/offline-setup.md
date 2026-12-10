# 오프라인 우선 설치 (scripts/setup.sh)

목표: 회사 머신에서 `git clone` 다음 `bash scripts/setup.sh` 하나로 끝. 패키지 인덱스에 못 가도 되도록 필요한 것을 리포에 담고,
인덱스가 필요한 부분은 사내 미러로 돌리거나 건너뛸 수 있게 합니다. 시작점: [../templates/scripts/setup.sh](../templates/scripts/setup.sh).

## 1. 무엇을 동봉하나

| 동봉함 | 동봉하지 않음 (미러/허용된 다운로드, 실패해도 핵심 기능은 동작) |
|---|---|
| 앱이 쓰는 휠 (정확한 버전, cp312, manylinux x86_64) | PyTorch + CUDA 라이브러리 (~3 GB) |
| uv 휠 (`wheels/tools/`) | 모델 가중치, 큰 데이터셋 |
| 미러에 자주 없는 작은 휠 (`wheels/extra/`) | Isaac Sim / Blender 같은 큰 외부 프로그램 |
| PyPI가 아닌 곳에서 오는 휠 (예: pypi.nvidia.com의 warp-lang), 직접 빌드한 C++ 확장 휠 | Python 인터프리터 자체 (시스템 python3.12 또는 uv가 받음) |

앱 자체는 가능한 한 **표준 라이브러리 + 소수 패키지**(numpy, av, pyarrow 정도)로 만들어 동봉 크기를 줄입니다.
(예: OpenCV/Pillow 대신 PyAV mjpeg 인코더로 JPEG 미리보기)

## 2. 휠 만들기: scripts/vendor_wheels.sh

```bash
# 작업 환경에서, 프로젝트 루트에서
bash <skill>/scripts/vendor_wheels.sh requirements.txt wheels          # requirements의 정확한 버전을 cp312/x86_64로 받기
bash <skill>/scripts/vendor_wheels.sh requirements.txt wheels --uv     # uv 휠도 wheels/tools/ 에
```
- `pip download --only-binary=:all: --platform manylinux_2_28_x86_64 --python-version 3.12 --implementation cp --abi cp312 --no-deps`
  로 받으므로 작업 환경의 OS/파이썬과 무관합니다. 의존성까지 필요하면 requirements.txt에 전부 정확한 버전으로 적습니다
  (`uv pip compile --python-platform x86_64-manylinux_2_28 --python-version 3.12` 결과를 그대로 쓰면 편함).
- 95MB 넘는 파일은 `name.whl.part00`, `.part01`로 나누고 원본 `.whl`은 지우며, SHA256SUMS에는 **합친 원본**의 해시를 적습니다.
  setup.sh가 `cat name.whl.part* > name.whl` 후 `sha256sum -c`.
- 분할된 휠을 setup.sh가 합친 `.whl`은 커밋하지 않습니다: 분할한 파일 이름을 `.gitignore`에 한 줄씩 추가 (예: `wheels/warp_lang-1.19.0-...whl`).
- `.gitattributes`에 `*.whl binary`, `*.part* binary` ([../templates/.gitattributes](../templates/.gitattributes)). git-lfs는 쓰지 않습니다 (회사에서 LFS 다운로드가 막히거나 할당량 문제).

## 3. setup.sh 단계 (순서 중요)

1. 환경 변수 정리: `UV_SYSTEM_CERTS=true`(OS 인증서 저장소 사용), `PYPI_MIRROR` → `UV_DEFAULT_INDEX`/`PIP_INDEX_URL`,
   `SSL_CERT_FILE` 존재 확인 후 `REQUESTS_CA_BUNDLE`/`CURL_CA_BUNDLE`, `PYTHONPATH`/`PYTHONHOME` unset.
2. 동봉 휠: `.part*` 합치기 → `sha256sum -c --quiet SHA256SUMS`. 실패 = 클론이 끊김 → `git pull` 안내.
3. uv: PATH에 `.tools/bin`, `~/.local/bin`. 없으면 x86_64에서는 동봉 휠에서 풀기(python3 zipfile → unzip 순), 그 외엔 공식 설치 스크립트 → `pip install --user uv`.
   uv < 0.9는 `UV_NATIVE_TLS=1`.
4. Python: `PYTHON`이 주어지면 그것, 아니면 `uv python find 3.12`, 없으면 `uv python install 3.12` (실패 시 apt/deadsnakes/미러 안내).
5. venv: `uv venv --allow-existing -p "$PY" .venv`.
6. 패키지: x86_64 + 3.12면 `uv pip install --offline --no-index --find-links wheels -r requirements.txt`.
   안 맞으면 `--find-links wheels` + 인덱스(미러). 다른 Python 버전이면 범위 버전(`numpy>=1.24` 등)으로.
7. 선택 기능(GPU torch 등): `SKIP_X=1`로 건너뛰기, 드라이버로 빌드 선택, 실패하면 노란 경고만 내고 계속.
8. 점검 + `--selftest` + "Done. Start the GUI with: bash scripts/run_gui.sh".

## 4. upstream 서브모듈이 있는 경우 (Supermimic_GUI, Real_to_sim)

- `git submodule sync --recursive && git submodule update --init --recursive` (큰 것은 `--depth 1`).
- 각 upstream은 **자기 venv**(`<upstream>/.venv`)를 따로 가집니다. 서로의 고정 버전이 섞이지 않게.
- upstream에 `uv.lock`이 있으면 `uv export --frozen --no-hashes --no-dev --no-emit-project` → constraints로 써서
  **upstream이 테스트한 정확한 버전**으로 설치 (`uv pip install --no-sources -c cons.txt`).
- 사내 미러가 뒤처져 특정 버전이 없으면 `relax_pins.py`: 하나씩 `uv pip compile --no-deps`로 확인 → 없는 것만 `name<=pinned` override,
  바꾼 목록 출력. torch처럼 바꾸면 안 되는 것은 `--keep`.
- 빌드가 필요한 패키지는 `-b build-constraints.txt`로 빌드 도구 버전 고정 (예: `packaging>=24.2`).
- `uv lock`이 없는 upstream은 테스트한 환경을 freeze해서 `scripts/<name>-constraints.txt`로.

## 5. run_gui.sh

```bash
set -euo pipefail
cd "$(dirname "$0")/.."
[ -x .venv/bin/python ] || { echo "Run setup first:  bash scripts/setup.sh"; exit 1; }
[ "${APP_KEEP_PYTHONPATH:-0}" = "1" ] || unset PYTHONPATH PYTHONHOME
exec .venv/bin/python app_pkg/app.py "$@"
```

## 6. 사용자에게 주는 환경 변수 (매뉴얼 "회사 네트워크에서 설치할 때" 표에 그대로)

| 변수 | 용도 |
|---|---|
| `PYPI_MIRROR=https://<미러>/.../simple` | 사내 PyPI 미러 |
| `SSL_CERT_FILE=/path/ca-bundle.pem` | 사내 루트 인증서 (또는 시스템에 등록: `/usr/local/share/ca-certificates/` + `update-ca-certificates`) |
| `UV_PYTHON_INSTALL_MIRROR=<미러>` | uv가 Python을 받는 곳 (GitHub 릴리스가 막힌 경우) |
| `PYTHON=/usr/bin/python3` | 다른 Python 사용 (패키지는 인덱스에서) |
| `SKIP_<X>=1` | 무거운 선택 기능 생략 |
| `<APP>_CUDA=cu12\|cu13` | CUDA 빌드 강제 |
| `HF_ENDPOINT=https://<미러>` | Hugging Face 미러 (실행 시) |
