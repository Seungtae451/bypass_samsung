# 문서 세 가지

## README.md (한국어, 한 화면)

~~~~markdown
# <Project> GUI

<한두 문장: 무엇을 넣으면 무엇이 나오는지>. 원본: [<upstream>](<url>) ([논문](<arxiv>)).
디자인은 [subtask_labeling_gui](...)와 같은 스타일(로컬 브라우저 앱, 다크 테마, 3단 레이아웃), 설치 방식은 [Supermimic_GUI](...)를 따랐습니다.

**처음 쓰는 분은 [사용자 매뉴얼](docs/MANUAL.md)을 보세요.**

![screen](docs/screen.png)

## 설치 (Linux)
```bash
git clone --recursive https://github.com/<owner>/<Project>.git
cd <Project>
bash scripts/setup.sh
```
<동봉한 것, 네트워크가 필요한 것, setup.sh가 하는 일 한 줄>

### 설치 문제 해결 (회사/연구실 네트워크)
- <증상>: <명령>

## 실행
```bash
bash scripts/run_gui.sh      # 브라우저에서 http://127.0.0.1:<port>/
```
원격 서버라면 `ssh -N -L <port>:127.0.0.1:<port> <user>@<server>` 후 `http://localhost:<port>/`.

## 사용법 (번호 목록)
## 명령줄로 실행 (GUI 없이)
## 폴더 구조 (트리 + 한 줄 설명)
~~~~

## docs/MANUAL.md (한국어, 처음 쓰는 사람용)

목차 번호를 붙이고 이 순서를 지킵니다:

1. 한눈에 보기 (표: 형태, 주소, 지원 데이터, 결과, 네트워크, 원본 보호) + "핵심 규칙 세 가지"
2. 설치 — 2.1 요구 사항(OS, 드라이버, 디스크, apt 명령) / 2.2 받기와 설치(setup.sh가 하는 일 번호 목록, 성공 시 마지막 출력,
   "실패하면 마지막 수십 줄을 그대로 공유해 주세요") / 2.3 업데이트(`git pull` ...) / 2.4 회사 네트워크에서 설치할 때(상황 | 방법 표) / 2.x 설치 확인
3. 실행 — 실행 옵션 표, GPU 서버에서 실행하고 내 PC에서 보기(ssh 터널, tmux)
4~N. 화면 구성, 기능별 사용법 (화면 문구는 `굵게` 그대로)
- 파일과 폴더, 결과 형식
- 권장 작업 흐름
- 명령줄로 직접 실행
- 문제 해결 (설치 / 실행 / 기능별 소제목, 증상 | 해결 표)
- 자주 묻는 질문

## DESIGN.md (영어, 다음 Claude를 위한 기록)

[../templates/DESIGN.md](../templates/DESIGN.md). 결정마다 이유와, 사용자가 고른 것이면 날짜와 함께 "(user's choice, YYYY-MM-DD)".
"Verified here"에는 작업 환경에서 실제로 확인한 것만, "Open risks"에는 회사 머신에서 처음 확인될 것들.
