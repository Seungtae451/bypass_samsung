# 회사 머신에서 자주 나온 오류와 처리

사용자가 붙여 넣은 로그를 이 표와 먼저 대조합니다. 처리 방법은 가능하면 setup.sh/코드에 넣어 **다음부터 자동으로** 되게 하고,
사용자 매뉴얼의 문제 해결 표에도 한 줄 추가합니다.

| 로그에 보이는 것 | 원인 | 코드/스크립트에서 할 일 | 사용자에게 줄 명령 |
|---|---|---|---|
| `invalid peer certificate`, `CERTIFICATE_VERIFY_FAILED`, `UnknownIssuer` | 사내 TLS 검사 프록시 인증서 | `UV_SYSTEM_CERTS=true` (uv<0.9: `UV_NATIVE_TLS=1`), `SSL_CERT_FILE` 지원, 시계 확인 안내 | `sudo cp <사내CA>.crt /usr/local/share/ca-certificates/ && sudo update-ca-certificates` 또는 `SSL_CERT_FILE=... bash scripts/setup.sh`, `date` 확인 |
| `No solution found ... there is no version of X==Y` | 사내 미러가 PyPI보다 뒤처짐/필터 | `relax_pins.py`로 없는 핀만 `<=`로 완화하고 목록 출력. 작은 순수 파이썬 휠은 `wheels/extra/`에 동봉 | `PYPI_MIRROR=... bash scripts/setup.sh` |
| `setuptools >= 77.0.0 requires packaging >= 24.2`, 엉뚱한 패키지 버전이 import 됨 | ROS/conda의 `PYTHONPATH`가 venv/빌드에 섞임 | setup.sh와 run_gui.sh에서 `unset PYTHONPATH PYTHONHOME`, `unset PIP_NO_BUILD_ISOLATION UV_NO_BUILD_ISOLATION`, 빌드 constraints | `unset PYTHONPATH` 후 재실행 |
| `CUDA driver version is insufficient`, torch가 GPU를 못 봄 (드라이버 < 580) | 최신 torch/warp는 CUDA 13 빌드 | `nvidia-smi` 드라이버 주 버전 < 580 → cu12 (`torch==2.10.0`, warp `+cu12`), venv에만 설치, `.cuda_flavor` 기록 | `<APP>_CUDA=cu12 bash scripts/setup.sh` |
| `Could not get Python 3.12`, GitHub 릴리스 다운로드 실패 | uv가 python-build-standalone을 GitHub에서 받는데 막힘 | 시스템 python3.12 우선 사용, `PYTHON=` 지원, 실패 메시지에 apt/deadsnakes/미러 명령 | `sudo apt-get install -y python3.12` 또는 `UV_PYTHON_INSTALL_MIRROR=...` |
| `sha256sum: WARNING: ... did NOT match`, `wheels/ is incomplete` | 클론/풀이 중간에 끊김, `.part` 누락 | 시작할 때 SHA256 확인, 실패 메시지에 `git pull` | `git pull && bash scripts/setup.sh` |
| `pypi.nvidia.com` 등 특정 호스트 접속 실패 | 그 호스트가 허용 목록에 없음 | 그 휠을 `wheels/`에 동봉 (100MB 넘으면 분할) | 없음 (자동) |
| `git-lfs is missing`, LFS 파일이 포인터 텍스트로 남음 | upstream이 LFS 사용 | setup.sh에서 `git lfs install --skip-repo` + `git -C <sub> lfs pull`, 없으면 apt 명령 안내. 우리 파일은 LFS 안 씀 | `sudo apt-get install -y git-lfs` |
| GUI 페이지가 안 열림 (원격 서버) | 서버는 127.0.0.1에만 열림 | README/매뉴얼에 ssh 터널 | `ssh -N -L <port>:127.0.0.1:<port> <user>@<server>` |
| `Address already in use` | 같은 포트를 쓰는 프로세스 | `--port` 인자 | `fuser -k <port>/tcp` 또는 `--port <다른번호>` |
| 미리보기 영상이 검은 화면 | 브라우저가 AV1/HEVC를 못 틀음 | 서버에서 PyAV로 디코딩해 JPEG/H.264로 보냄 | 없음 |
| GUI를 끄니 작업이 멈춤 | 작업이 GUI 프로세스의 자식 | 이어서 실행 기능, 상태를 디스크에 기록 | `tmux`에서 `run_gui.sh` |
| 시스템 ffmpeg 유무로 동작이 달라짐 | 머신마다 다름 | 의존을 줄이거나(PyAV 내장 FFmpeg) 있을 때만 쓰고 대체 경로 | `sudo apt-get install -y ffmpeg` |

원인이 불분명하면 추측으로 여러 곳을 고치지 말고, 확인용 출력(버전, 경로, 설정 파일 내용: `uv.toml`, `UV_*`/`PIP_*` 환경 변수)을
setup.sh에 추가해 다음 로그에서 원인이 보이게 합니다 (Supermimic_GUI의 "Package index check" 단계).
