<div align="center">

![공유 캔버스 서버](docs/assets/social-preview.png)

# 공유 캔버스 서버

**여러 프로세스가 한 캔버스에 동시에 그리는 C 서버를 세 가지 IPC로 구현하고, 무엇이 언제 빠른지 측정으로 답한 프로젝트**

[![CI](https://github.com/unix-ipc-canvas/canvas/actions/workflows/ci.yml/badge.svg)](https://github.com/unix-ipc-canvas/canvas/actions/workflows/ci.yml)
![C](https://img.shields.io/badge/C-gnu11-A8B9CC?style=flat-square&logo=c&logoColor=white)
![Linux](https://img.shields.io/badge/Linux-POSIX-FCC624?style=flat-square&logo=linux&logoColor=black)
![GNU Make](https://img.shields.io/badge/build-GNU%20Make-A42E2B?style=flat-square&logo=gnu&logoColor=white)
![IPC](https://img.shields.io/badge/IPC-pipe%20%C2%B7%20message%20queue%20%C2%B7%20shared%20memory-2563EB?style=flat-square)

[역할 분담](#역할-분담) · [핵심 결과](#핵심-결과) · [구조](#구조) · [문제 해결](#문제-해결) · [시작하기](#시작하기) · [문서](#관련-문서)

<img src="docs/assets/readme/demo.gif" alt="터미널 두 개에서 draw_shm 을 실행해 같은 캔버스에 동시에 그리는 화면" width="840">

<sub>서버 하나에 그리기 클라이언트 두 개를 붙인 실제 실행 화면. 한쪽에서 그린 것이 다른 쪽에도 나타난다. (마우스 입력은 스크립트로 넣었다)</sub>

</div>

## 소개

서버는 1024 × 1024칸(1MB) 캔버스 하나를 가지고, 최대 16개의 클라이언트가 동시에 붙는다. 요청은 두 가지다. `DRAW`는 수십 바이트짜리 작은 명령이고, `SNAPSHOT`은 최대 1MB의 화면 데이터를 돌려받는다. 이렇게 **작은 메시지와 큰 메시지가 섞인 통신**에서 pipe, message queue, shared memory 중 무엇을 골라야 하는지가 이 프로젝트의 질문이다.

공정하게 비교하려고 서버와 클라이언트 코드는 한 벌만 두고 전송 계층만 바꿔 끼웠다. 예측을 먼저 커밋한 뒤 구현하고 측정했으며, 예측이 틀린 곳은 원인을 찾아 설계를 고쳤다.

| 3가지 IPC | 3,510회 | 1.81배 | 76개 |
| :---: | :---: | :---: | :---: |
| 서버·클라이언트 코드는 한 벌 | 본 측정 실행, 실패 0회 | 설계 개선 뒤 shm 처리량 (클라이언트 8) | 자동 검사 항목 |

<sub>2026년 2학기 UNIX시스템프로그래밍 설계과제 · 3인 팀 · 2026년 11월</sub>

## 역할 분담

IPC는 한 사람이 하나씩 맡고, 공통 코드는 셋으로 나눴다. 측정 분석과 결론은 셋이 함께 했다.

<table>
  <tr>
    <td align="center" width="250"><a href="https://github.com/pinoba"><img src="https://avatars.githubusercontent.com/u/261892491?v=4&s=240" alt="pinoba 프로필 사진" width="100"></a><br><a href="https://github.com/pinoba"><b>@pinoba</b></a></td>
    <td align="center" width="250"><a href="https://github.com/hyungunoh321"><img src="https://avatars.githubusercontent.com/u/219138241?v=4&s=240" alt="hyungunoh321 프로필 사진" width="100"></a><br><a href="https://github.com/hyungunoh321"><b>@hyungunoh321</b></a></td>
    <td align="center" width="250"><a href="https://github.com/Movinggun-bit"><img src="https://avatars.githubusercontent.com/u/242567724?v=4&s=240" alt="Movinggun-bit 프로필 사진" width="100"></a><br><a href="https://github.com/Movinggun-bit"><b>@Movinggun-bit</b></a></td>
  </tr>
  <tr>
    <td align="center"><b>pipe</b></td>
    <td align="center"><b>message queue</b></td>
    <td align="center"><b>shared memory</b></td>
  </tr>
  <tr>
    <td align="center" nowrap>FIFO 전송 계층<br>캔버스와 타일 락<br>멀티스레드 서버<br>실행 검사</td>
    <td align="center">메시지 큐 전송 계층 (분할·재조립)<br>워크로드 명세와 성능 예측<br>측정 클라이언트, 요청 생성기<br>검증기</td>
    <td align="center">링 버퍼·세마포어 전송 계층<br>1단계 벤치마크와 측정 도구<br>설계 개선 실험<br>그리기 클라이언트</td>
  </tr>
</table>

<details>
<summary>보고서·발표까지 포함한 세부 분담표</summary>

| | A: pipe + 서버 | B: mq + 클라이언트, 예측·문서 총괄 | C: shm + 측정 |
| --- | --- | --- | --- |
| 팀원 | [@pinoba](https://github.com/pinoba) | [@hyungunoh321](https://github.com/hyungunoh321) | [@Movinggun-bit](https://github.com/Movinggun-bit) |
| IPC | `transport_pipe.c` | `transport_mq.c` (큰 메시지 분할·재조립, 응답 큐 방식 결정) | `transport_shm.c` (링 버퍼, 슬롯, 세마포어, 알림 방식 결정) |
| 공통 코드 | `canvas.c`, `server.c` (스레드, 작업 큐, 락 옵션, 종료 처리) | `client.c` (워크로드 생성, CSV 출력), `verify.c` | `util.c`, `bench.c` |
| 검증·측정 | `verify.sh`의 실행 검사 T-10~T-31 | T-40·T-41, `readme.txt`, `make dist`와 tar 점검 | 측정 스크립트, 그래프, CSV 열 확정, 측정용 컴퓨터 관리 |
| 앞장설 단계 | T6 설계 개선 구현 (타일 락, rwlock, 메모리 절감) | T3 워크로드 명세와 예측 | T2 1단계 측정, T5 원인 확인 실험 설계 |
| 보고서 | 4장, 5장, 6.1, 6.5 | 표지, 1장, 3장, 7장, 8.2 | 2장, 6.2~6.4 |
| 발표 | 데모 촬영 | 발표자료 취합, 제출 점검 | 측정 결과 슬라이드 |
| 그 밖 | FIFO를 pipe로 인정하는지 교수님께 확인 | AI 활용 기록 정리 | 측정 환경 기록, 저장소 관리(owner: 헤더 변경 승인, `main` 보호 규칙) |

</details>

## 핵심 결과

**1. "shared memory가 가장 빠르다"는 큰 데이터에서만 맞았다.** 1MB 응답에서는 shm이 pipe의 3.7배였지만, 작은 요청이 90%인 이 응용의 기준 조건에서는 오히려 pipe가 shm의 1.5배였다.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/size-vs-mix-dark.svg">
  <img src="docs/assets/readme/size-vs-mix-light.svg" alt="처리량 막대그래프. 1MB SNAPSHOT만: shm 11,221, mq 5,276, pipe 3,036 요청/s. DRAW 90% 혼합: pipe 275,190, mq 255,763, shm 181,568 요청/s" width="840">
</picture>

**2. 느렸던 이유는 IPC가 아니라 동기화 설계였다.** 모든 클라이언트가 요청 링 하나를 세마포어로 다투고 있었다. 링을 클라이언트마다 나누자 클라이언트 8개에서 처리량이 1.81배가 되어 세 IPC 중 가장 빨라졌다.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/ring-split-dark.svg">
  <img src="docs/assets/readme/ring-split-light.svg" alt="클라이언트 수별 처리량 선그래프. 클라이언트 8개에서 shm 클라이언트별 링 300,909, pipe 264,794, mq 235,390, shm 공유 링 166,340 요청/s" width="840">
</picture>

<sub>모든 프로세스를 P코어에 고정하고 조건마다 30번 실행한 중앙값(Intel Core 5 120U, Ubuntu 26.04). 다른 컴퓨터에서는 순위가 달라질 수 있다. [측정 결과](docs/measurement/stage2.md#p코어-고정-측정-1129)</sub>

**3. 그래서 무엇을 고를까.** 전체 근거는 [IPC 선택 가이드라인](docs/measurement/guideline.md)에 있다.

| 상황 | 선택 |
| --- | --- |
| 16KB 이하 메시지의 왕복 지연이 중요하다 | 차이가 2µs 안이다. 구현이 쉬운 pipe나 mq |
| 64KB 이상의 큰 데이터를 옮긴다 | shm |
| 여러 클라이언트가 작은 요청을 보낸다 | 클라이언트별 링을 둔 shm. 채널을 공유해야 하면 pipe |

## 구조

```mermaid
flowchart LR
    CS["클라이언트 × 1~16<br/>송신 스레드"] --> REQ(["요청 채널<br/>pipe / mq / shm"])
    REQ --> SR
    subgraph S["서버 프로세스"]
        SR["수신 스레드"] --> Q[("작업 큐")] --> W["워커 스레드 × N"]
        W <--> CV[("캔버스 1MB")]
    end
    W --> RESP(["응답 채널<br/>pipe / mq / shm"]) --> CR["클라이언트<br/>수신 스레드"]
    classDef swap fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    class REQ,RESP swap
```

세 버전에서 달라지는 것은 파란색 채널 두 개뿐이다.

- **바꿔 끼우는 전송 계층**: 응용 코드는 [transport.h](include/transport.h)의 함수만 부르고, 어떤 IPC인지는 링크할 때 정해진다. 그래서 측정 차이가 IPC에서만 나온다.
- **생산자/소비자 서버**: 수신 스레드가 유한 버퍼인 작업 큐에 넣고 워커가 꺼내 처리한다. 워커는 락 안에서 복사만 하고 응답은 락 밖에서 보낸다.
- **교착 없는 타일 락**: 캔버스를 타일로 나눠 잠글 수 있고(`-l tile`), 여러 타일에 걸친 요청은 항상 번호 오름차순으로 락을 잡는다.
- **옵션으로 바꾸는 설계**: 락 방식, 타일 크기, 워커 수를 다시 빌드하지 않고 실행 옵션으로 바꿔 실험한다.

스레드별 역할과 동기화를 고른 이유는 [설계 명세](docs/design/README.md)에 있다.

<details>
<summary>디렉터리 구조</summary>

```text
canvas/
├── AGENTS.md         # 작업 지침
├── Makefile
├── readme.txt        # 제출용 readme
├── include/          # proto.h, transport.h
├── src/
│   ├── transport/    # IPC별 전송 계층 (pipe, mq, shm, 벤치마크 전용 익명 pipe upipe)
│   ├── common/       # 캔버스, 서버, 클라이언트, 검증기
│   ├── bench/        # 1단계 echo 벤치마크
│   └── test/         # 시험 도구 (전송 계층 tptest, 서버 apptest)
├── scripts/          # 검증·측정 스크립트
├── results/          # 측정 원자료 CSV (폴더별 안내: results/README.txt)
└── docs/
    ├── assignment/     # 과제 원문과 핵심 정리
    ├── requirements/   # 요구사항
    ├── design/         # 설계 명세, 구현 계획
    ├── measurement/    # 측정 방법
    ├── verification/   # 테스트 명세
    ├── submission/     # 최종보고서·발표 준비
    ├── records/        # 성능 예측, AI 활용 기록, 작업 시간
    ├── assets/         # 문서에 쓰는 이미지
    └── CONTRIBUTING.md # 이슈·PR 작성 규칙
```

파일별 책임은 [구현 방향](docs/design/plan.md#구현-방향)을 참고한다.

</details>

## 문제 해결

### shm이 가장 느렸다

- **문제**: 클라이언트를 1개에서 8개로 늘리자 shm의 처리량이 0.68배로 떨어졌다. pipe는 1.03배로 그대로였다.
- **원인**: 왕복 시간을 구간별로 나눠 재니 shm만 요청 전송이 5.2µs에서 52.1µs로 늘었다. 서버의 락을 타일 락으로 바꾸면 pipe는 1.13배 빨라졌지만 shm은 그대로여서, 병목은 서버가 아니라 요청 링의 세마포어였다.
- **해결**: 요청 링을 클라이언트마다 하나씩 두었다.
- **결과**: 클라이언트 8개에서 166,340 → 300,909 요청/s(1.81배). 대가로 서버 메모리가 1.17배 늘었다.

### 메시지 큐로 1MB를 보내야 했다

- **문제**: System V 메시지 하나는 기본 8KB까지다. 큐는 상대가 죽어도 알려 주지 않아 `kill -9` 뒤에 영원히 기다릴 수 있다.
- **해결**: 메시지를 조각으로 나눠 보내고 받는 쪽에서 다시 붙인다. `mtype`으로 클라이언트를 구분하고 클라이언트별 송신 mutex로 조각이 섞이지 않게 했다. 살아 있다는 표시는 커널이 풀어 주는 파일 잠금으로 남기고, 감시 스레드가 200ms마다 확인한다.
- **결과**: 클라이언트 8개와 워커 8개가 최대 크기 응답을 주고받아도 내용이 섞이지 않고, 한쪽이 강제로 죽어도 상대가 멈추지 않는다(테스트 T-04).

### 같은 코드인데 잴 때마다 순위가 바뀌었다

- **문제**: 첫 본 측정은 실행 사이 편차가 18~64%여서 IPC의 순위를 가릴 수 없었다.
- **원인**: CPU 배치만 바꾼 실험으로, 스레드가 P코어와 E코어에 흩어지고 주파수가 오르내리는 것이 원인임을 확인했다.
- **해결**: 모든 프로세스를 P코어에 고정하고 반복을 20번에서 30번으로 늘려 본 측정을 다시 했다.
- **결과**: 기준 조건의 편차가 5~8%로 줄어 순위를 가릴 수 있었다.

### 동시에 그린 결과가 맞는지 어떻게 아는가

- **문제**: 실행할 때마다 스레드 순서가 달라 정답 화면을 미리 정해 둘 수 없다.
- **해결**: `DRAW`를 덮어쓰기가 아닌 더하기(mod 256)로 정해 순서와 무관하게 결과가 같게 했다. 검증기가 같은 시드의 요청을 스레드 하나로 다시 그려 체크섬을 비교한다.
- **결과**: 세 버전과 락 방식 세 가지에서 체크섬이 모두 정답과 같다. 동기화를 하나씩 뺀 빌드로 갱신 유실, 교착, 응답 섞임을 재현해 볼 수도 있다([race-demo.sh](scripts/race-demo.sh)).

> [!NOTE]
> 개선이 모두 성공하지는 않았다. pipe 버퍼를 64KB에서 1MB로 키우면 1MB 응답이 빨라질 것으로 예측했지만, 처리량은 0.92배로 나아지지 않았다. 대신 64KB 응답이 1.26배 빨라졌다.

## 기술 스택

| 영역 | 사용한 것 |
| --- | --- |
| 언어·빌드 | C(gnu11), gcc, GNU make. 외부 라이브러리 없음 |
| IPC | FIFO, System V message queue, System V shared memory와 semaphore |
| 동시성 | POSIX 스레드(mutex, 조건변수, rwlock), 세마포어, C11 원자적 변수 |
| 측정·시각화 | Bash, Python, matplotlib |
| 검증 | GitHub Actions, AddressSanitizer, UBSan, ThreadSanitizer |

세부 제약은 [요구사항](docs/requirements/README.md#실행-환경과-제약)을 참고한다.

## 시작하기

Linux에서 gcc와 make만 있으면 된다. Windows에서는 WSL2로 실행할 수 있다.

```bash
git clone https://github.com/unix-ipc-canvas/canvas.git
cd canvas
make
```

터미널 세 개를 열어 서버 하나와 그리기 클라이언트 둘을 띄우면 위 데모를 직접 해 볼 수 있다. 마우스로 끌어 그리고 `q`로 끝낸다.

```bash
./bin/server_shm      # 터미널 1
./bin/draw_shm        # 터미널 2
./bin/draw_shm        # 터미널 3
```

<details>
<summary>make 명령 전체</summary>

| 명령 | 동작 |
| --- | --- |
| `make` | 전체 빌드. 소스가 있는 것만 빌드한다 |
| `make bench` | 1단계 벤치마크 3종 |
| `make app` | 2단계 응용(서버, 클라이언트) 3종 |
| `make pipe` / `make mq` / `make shm` | 그 IPC 버전만 |
| `make check` | 헤더 검사와 지금 빌드 가능한 대상 보기 |
| `make ipcclean` | 비정상 종료로 남은 IPC 자원과 FIFO 삭제 |
| `make dist` | 제출용 `osproject_2.tar` 만들기 |

커밋할 사람은 처음 한 번 `git config commit.template .gitmessage`로 커밋 형식 안내를 켠다.

</details>

## 사용 방법

`bin/`에 `bench_<ipc>`, `server_<ipc>`, `client_<ipc>`, `draw_<ipc>`(사람이 그리는 클라이언트), `verify`가 생긴다(`<ipc>`는 `pipe`, `mq`, `shm`). 1단계 벤치마크에는 강의 5장의 익명 pipe로 만든 `bench_upipe`도 있다. 익명 pipe는 fork로 물려받아야 이어지므로 서버·클라이언트는 만들지 않는다. 서버·클라이언트 옵션의 뜻은 [실행 옵션](docs/design/README.md#실행-옵션)에 있다.

### 사람이 그리는 클라이언트

<details>
<summary>여러 터미널에서 같은 캔버스에 그리기: 조작법</summary>

서버를 띄운 뒤 터미널마다 `draw_<ipc>`를 실행하면 여러 사람이 같은 캔버스에 동시에 그린다. 마우스를 지원하는 터미널(Ptyxis, GNOME 터미널, xterm 등)에서 쓰며 외부 라이브러리는 필요 없다. 번호는 비어 있는 것을 스스로 고른다.

```bash
./bin/server_shm &              # 서버 하나
./bin/draw_shm                  # 터미널 A
./bin/draw_shm                  # 터미널 B (서로 그린 것이 보인다)
```

| 조작 | 뜻 |
| --- | --- |
| 왼쪽 버튼 끌기 | 붓 모드면 칠하기, 사각형 모드면 끈 영역에 사각형 |
| `1`~`9` | 색(더할 값) |
| `b`, `r` | 붓 모드, 사각형 모드 |
| `[`, `]` | 붓 크기 |
| 휠, `+`, `-`, `0` | 확대, 축소, 전체 보기 |
| 방향키, `h` `j` `k` `l` | 보는 곳 옮기기 |
| `q`, Ctrl+C | 끝내기 |

- 응용의 연산 그대로 값을 더하므로(mod 256) 같은 곳에 겹쳐 그리면 색이 바뀐다. 상태 줄에 접속한 클라이언트 수, 서버가 처리한 DRAW 수, 마지막 왕복 시간이 보인다.
- 보이는 영역을 `-I`(기본 150ms)마다 SNAPSHOT으로 다시 받아 그린다.
- 표준 입력이 터미널이 아니면 명령 줄(`draw X Y W H V`, `sync`, `snap X Y W H`, `stats`, `sleep MS`, `quit`)을 읽는다. 시험(T-19)과 스크립트용이다.
- 서버가 멈춰 있어도(서버 터미널의 Ctrl+Z 등) `q`·Ctrl+C로 끝난다. 끝낼 때 남은 응답을 단계마다 3초까지만 기다리고, 끝내는 중에 신호를 또 받으면 바로 끝낸다(종료 코드 1).

</details>

### 1단계 벤치마크

<details>
<summary>메시지 크기·클라이언트 수별 echo 왕복 측정: 예시와 옵션</summary>

한 번 실행하면 서버 1개와 클라이언트 N개를 띄워 조건 하나를 재고, 결과 한 줄을 화면(stderr)에 낸다. `-o`를 주면 CSV에 두 줄(client, server)을 덧붙인다. 측정 방법은 [1단계 벤치마크](docs/measurement/README.md#1단계-벤치마크)를 따른다.

```bash
make bench
./bin/bench_shm -c 4 -s 65536 -n 10000            # 클라이언트 4개, 64KB, 지연 (동시 요청 1)
./bin/bench_shm -c 4 -s 65536 -n 10000 -f 16      # 동시 요청 16개, 처리량
./bin/bench_pipe -c 8 -s 1048576 -n 500 -V        # 모든 응답의 내용까지 검사 (시험용, 측정에 쓰지 않는다)
```

| 옵션 | 뜻 (기본값) |
| --- | --- |
| `-c N` | 동시 클라이언트 수, 1~16 (1) |
| `-s B` | 메시지 payload 바이트, 0~1048608(`MAX_PAYLOAD`, 1MB + 32B) (64) |
| `-n N` | 잴 메시지 수, 모든 클라이언트 합 (10000) |
| `-w N` | 클라이언트마다 워밍업 메시지 수 (100) |
| `-f N` | 클라이언트마다 동시에 띄워 둘 요청 수. 1이면 지연, 크면 처리량 (1) |
| `-e S`, `-r N` | CSV의 실험 이름, 반복 번호 |
| `-o F` | 결과 CSV 경로 |
| `-V` | 모든 응답의 내용을 검사한다 |
| `-K` | `clock_gettime` 비용만 잰다 |

1단계 전체 측정은 측정용 컴퓨터에서 다른 무거운 작업을 멈추고 돌린다(약 20분). 코드를 커밋한 뒤에만 돈다.

```bash
scripts/bench.sh                  # results/bench_*.csv, results/bench_env.txt
python3 scripts/plot-bench.py results docs/assets/bench   # docs/assets/bench/ 에 그래프와 요약표 (matplotlib 필요: sudo apt install python3-matplotlib)
python3 scripts/plot-bench.py results/stage1-r20 docs/assets/bench/stage1-r20   # 다른 폴더의 원자료
scripts/exp-stage1.sh             # CPU 배치를 바꾼 원인 확인 실험 → results/exp-*/
python3 scripts/compare-bench.py docs/assets/bench/experiments.md results/stage1-r20:results/exp-pcore   # 기준:실험 비교 표
```

`REPS`, `SIZES`, `CLIENTS`, `IPCS`, `INFLIGHT`, `OUT` 환경 변수로 일부만 돌릴 수 있다. 예: `REPS=1 SIZES="64 1048576" CLIENTS="1 8" OUT=/tmp/x scripts/bench.sh`

</details>

### 2단계 서버

<details>
<summary>캔버스 서버: 예시와 옵션</summary>

서버를 띄우면 Ctrl+C(SIGINT)나 SIGTERM을 받을 때까지 요청을 처리한다. 끝날 때 캔버스를 PGM으로 저장하고, stdout에 `checksum <16진수>`(검증기와 같은 형식), 처리 건수, 실행 전체의 CPU 시간·컨텍스트 스위치·VmRSS를 쓴다. 이때 만든 IPC 자원과 FIFO를 모두 지운다.

```bash
make app
./bin/server_pipe                                  # 기준 조건: 워커 4, 전역 락
./bin/server_shm -w 8 -l tile -t 16                # 워커 8, 타일 락, 타일 16 × 16
./bin/server_mq -l tile-rw -p /tmp/mq.pgm          # 타일 rwlock, PGM 경로 지정
```

| 옵션 | 뜻 (기본값) |
| --- | --- |
| `-w N` | 워커 수, 1~64 (4) |
| `-l S` | 락 방식 `global`, `tile`, `tile-rw`, `none` (global). `none`은 경쟁 상태 시연 전용이다 |
| `-t N` | 타일 한 변, 16~1024의 2의 거듭제곱 (64). `tile`, `tile-rw`에서만 뜻이 있다 |
| `-d` | 작업 큐와 워커 없이 수신 스레드가 직접 처리한다(큐 비용 확인용) |
| `-p F` | 끝날 때 저장할 PGM 경로 (`canvas_<ipc>.pgm`) |
| `-O F` | 끝날 때 CSV F에 서버 줄(`stage=app`, `role=server`) 하나를 덧붙인다. CPU 시간·컨텍스트 스위치는 스레드를 만든 때부터 거둔 때까지의 값이다 |
| `-e S`, `-R N` | `-O` 줄의 실험 이름, 반복 번호(1) |

- pipe 서버는 환경 변수 `OSP_PIPE_SZ`(바이트)로 FIFO 버퍼 크기를 바꾼다. 예: `OSP_PIPE_SZ=1048576 ./bin/server_pipe`. 주지 않으면 커널 기본값(64KB)이다. shm 서버의 링 크기 환경 변수는 [설계 명세의 실행 옵션](docs/design/README.md#실행-옵션)에 있다.
- 서버는 IPC마다 하나만 띄울 수 있다. 이미 떠 있으면 stderr에 한 줄을 쓰고 종료 코드 1로 끝나며, 떠 있는 서버의 자원은 건드리지 않는다.
- 캔버스를 벗어나거나 크기가 0인 요청에는 오류로 응답하고 캔버스를 바꾸지 않는다.
- 멈춘 클라이언트(Ctrl+Z 등)가 있으면 첫 Ctrl+C로는 그 응답을 기다리느라 끝나지 않는다. 한 번 더 보내면 기다리지 않고 자원을 지운 뒤 종료 코드 1로 끝난다(PGM 저장과 체크섬 출력 없음).

</details>

### 2단계 클라이언트

<details>
<summary>시드로 만든 요청을 보내고 통계를 내는 클라이언트: 예시와 옵션</summary>

서버(`server_<ipc>`)를 먼저 띄운 뒤 같은 IPC의 클라이언트를 띄운다. 클라이언트는 워밍업 뒤 정해진 수의 요청을 보내고, 끝나면 통계(왕복 지연, 구간별 시간, 처리량, CPU 시간)를 stdout에 쓴다. `-o`를 주면 CSV에 한 줄(`stage=app`, `role=client`)을 덧붙인다. 재는 방법은 [2단계 실험](docs/measurement/README.md#2단계-실험)을 따른다.

```bash
make app
./bin/client_mq -i 0                                   # 기준 조건: DRAW 90%, 사각형 16, SNAPSHOT 256, 요청 20000개, 지연 (동시 요청 1)
for i in 0 1 2 3; do ./bin/client_shm -i $i -f 16 -c 4 -o /tmp/app.csv & done; wait   # 클라이언트 4개, 처리량
./bin/client_pipe -i 0 -m 0 -S 1024 -n 500             # 캔버스 전체(1MB) SNAPSHOT만
```

| 옵션 | 뜻 (기본값) |
| --- | --- |
| `-i N` | 클라이언트 번호, 0~15 (0). 동시에 띄우는 클라이언트는 번호가 달라야 한다 |
| `-s N` | 시드 (번호 + 1) |
| `-n N` | 잴 요청 수 (20000) |
| `-w N` | 워밍업 요청 수. DRAW의 v를 0으로 보내 캔버스를 바꾸지 않는다 (500) |
| `-m N` | DRAW 비율 %, 나머지는 SNAPSHOT (90) |
| `-r N`, `-S N` | DRAW 사각형 한 변, SNAPSHOT 영역 한 변, 1~1024 (16, 256) |
| `-f N` | 동시에 띄워 둘 요청 수, 1~1024. 1이면 지연, 크면 처리량 (1) |
| `-o F` | 결과 CSV 경로 |
| `-e S`, `-R N` | CSV의 실험 이름(latency 또는 throughput), 반복 번호(1) |
| `-c N`, `-L S`, `-T N` | CSV의 clients, lock, tile 칸. 서버 설정을 그대로 적는다. 동작은 바꾸지 않는다 |
| `-G` | 워밍업이 끝나면 stderr에 `준비`를 쓰고 SIGUSR2를 받을 때까지 측정을 미룬다. 여러 클라이언트의 측정 시작을 맞출 때 쓴다 |

- 서버가 받는 요청은 클라이언트마다 HELLO 1 + 워밍업 `-w` + 측정 `-n` + STATS 1 + BYE 1개다. 워밍업은 캔버스를 바꾸지 않으므로 검증기는 측정 요청(시드, `-n`, `-m`, `-r`, `-S`)만 재생하면 된다.
- Ctrl+C(SIGINT)나 SIGTERM을 받으면 새 요청을 멈추고, 띄워 둔 요청의 응답을 다 받은 뒤 그때까지의 통계를 쓰고 끝난다. 다 재지 못한 실행이라 CSV에 쓰지 않고 종료 코드 1로 끝난다. 서버가 멈춰 응답이 오지 않으면 한 번 더 보내면 남은 응답을 기다리지 않고 바로 끝난다.
- 서버가 없거나, 같은 번호의 클라이언트가 실행 중이거나, 도중에 서버가 끝나면 stderr에 한 줄을 쓰고 종료 코드 1로 끝난다. 응답의 종류·길이·서버 시각 순서가 어긋나도 오류로 세어 종료 코드 1로 끝난다.

</details>

### 2단계 측정

<details>
<summary>전체 실험 다시 돌리기와 그래프 만들기</summary>

측정용 컴퓨터에서 돌린다. 서버와 클라이언트를 실험 조건마다 새로 띄우고, 모든 클라이언트가 워밍업을 마치면 SIGUSR2로 함께 측정을 시작시킨다. 결과는 `results/app_<실험>.csv`(실행마다 클라이언트 줄들과 서버 줄 하나)와 `results/app_env.txt`다. 실험 목록은 [2단계 실험](docs/measurement/README.md#2단계-실험), 결과는 [2단계 측정 결과](docs/measurement/stage2.md)에 있다.

```bash
scripts/app-bench.sh                                      # 전체, 반복 REPS번(기본 20, 약 26분)
REPS=1 EXPS="base clients" OUT=/tmp/x scripts/app-bench.sh # 일부만, 다른 곳에
python3 scripts/plot-app.py results docs/assets/app       # docs/assets/app/ 에 요약표와 그래프 (matplotlib 필요)
scripts/exp-stage2.sh                                     # CPU 배치·워커 수를 바꾼 원인 확인 실험 → results/exp-app-*/
python3 scripts/plot-app.py results/exp-app-pcore-mix docs/assets/app/exp-app-pcore-mix   # 실험 요약
python3 scripts/plot-readme.py                            # docs/assets/readme/ 에 이 README의 그래프
```

</details>

### 검증기

<details>
<summary>정답 체크섬 계산: 예시와 옵션</summary>

클라이언트들이 보낸 측정 요청을 같은 시드와 옵션으로 다시 만들어 스레드 하나로 그리고, 정답 체크섬을 `checksum <16진수>` 한 줄로 stdout에 쓴다. 서버가 끝날 때 출력하는 줄과 같은 형식이다. IPC를 쓰지 않으므로 세 버전 모두 이 검증기 하나와 비교한다. `make`가 `bin/verify`를 만든다.

```bash
./bin/verify -c 4                          # 기본 시드로 띄운 클라이언트 0~3 (client -i 0 ~ -i 3), 기준 조건
./bin/verify -s 7 -s 9 -n 5000 -m 100      # 시드 7, 9인 클라이언트 2개, 요청 5000개, DRAW만
./bin/verify                               # 시드가 없으면 빈 캔버스 (T-17)
```

| 옵션 | 뜻 (기본값) |
| --- | --- |
| `-s N` | 재생할 클라이언트의 시드. 클라이언트마다 하나씩 여러 번 준다 |
| `-c K` | 클라이언트 번호 0~K-1의 기본 시드(번호 + 1)를 더한다, 1~16 |
| `-n N`, `-m N`, `-r N`, `-S N` | 클라이언트와 같은 뜻과 기본값. 모든 클라이언트가 같은 값으로 돌았다고 본다 |

- 클라이언트가 신호로 도중에 멈췄으면 보낸 요청 수가 `-n`과 달라 체크섬이 맞지 않는다. 비교에는 끝까지 돈 실행만 쓴다.

</details>

## 테스트

```bash
make test
```

문서 검사(링크, 요구사항과 테스트의 대응)와 빌드·동작 검사를 실행하고 항목마다 PASS, FAIL, SKIP을 출력한다. 항목과 판정 기준은 [테스트 명세](docs/verification/README.md)를 따른다. SKIP은 검증 완료가 아니다. 우리 서버가 떠 있지 않을 때 돌린다. 서버·클라이언트를 세 버전 각각 여러 번 띄우므로 1~2분 걸린다.

전송 계층 시험(T-04)만 따로 돌리거나 새니타이저로 돌릴 수 있다.

```bash
make && scripts/test-transport.sh shm              # 고른 IPC 만 (생략하면 셋 다)
make clean && make EXTRA_CFLAGS='-fsanitize=address,undefined' && scripts/test-transport.sh
make clean && make EXTRA_CFLAGS='-fsanitize=thread' && scripts/test-transport.sh
```

## 관련 문서

문서는 일의 순서대로 폴더를 나눴다: 과제(`assignment`) → 요구사항(`requirements`) → 설계(`design`) → 측정(`measurement`) → 검증(`verification`) → 제출(`submission`). 덧붙이기만 하는 기록은 `records`에 둔다.

문서 관리 원칙은 [작업 지침](AGENTS.md)을 따른다. 아래에서 변경할 내용의 담당 문서를 찾는다.

### 과제

| 문서 | 담당 내용 |
| --- | --- |
| [과제 핵심 정리](docs/assignment/README.md) | 과제가 요구하는 조건, 제출물, 배점, 확인이 필요한 것 |
| [과제 소개](docs/assignment/UNIX시스템프로그래밍설계과제물소개%282026년%29.pdf) | 원문. 일정, 수행 방법, 주의 사항 |
| [설계과제 안내문](docs/assignment/UNIX시스템프로그래밍_설계과제_안내문.docx) | 원문. 1·2단계 요건, 측정 요건, 제한 요건, 배점 |
| [최종보고서 서식](docs/assignment/UNIX시스템프로그래밍_설계과제_최종보고서서식.docx) | 원문. 보고서 목차, 발표자료 구성 |

### 요구사항·설계·측정·검증

| 문서 | 담당 내용 |
| --- | --- |
| [요구사항](docs/requirements/README.md) | 범위, 용어, 기능, 제약, 완료 기준, 문서 배치 |
| [구현 계획](docs/design/plan.md) | 구조, 파일 책임, 일정, 미결정 |
| [설계 명세](docs/design/README.md) | 채널, 스레드, 공유 자원과 동기화, 실행 옵션 |
| [측정 방법](docs/measurement/README.md) | 타임스탬프 위치, 통계, 자원 사용량, 원자료 형식 |
| [1단계 측정 결과](docs/measurement/stage1.md) | 1단계 측정 기록, 결과, 해석과 확인할 가설 |
| [2단계 측정 결과](docs/measurement/stage2.md) | 2단계 측정 기록, 결과, 원인 확인 실험, 설계 개선 실험, 예측과 비교 |
| [IPC 선택 가이드라인](docs/measurement/guideline.md) | 측정 결과로 정리한 상황별 IPC 선택 (보고서 6.6절) |
| [테스트 명세](docs/verification/README.md) | 검증 항목과 판정 기준 |

### 협업

| 문서 | 담당 내용 |
| --- | --- |
| [작업 지침](AGENTS.md) | 읽는 순서, 문서별 역할, 코드·측정·기록 규칙 |
| [이슈·PR 작성 규칙](docs/CONTRIBUTING.md) | 이슈·브랜치·커밋·PR의 제목과 본문 작성 방법 |
| [팀 프로젝트 안내서](https://claude.ai/artifact/9rcWLcBnxL2cK6A4RLx5Lc) | 처음 보는 팀원을 위해 쉬운 말로 쓴 안내 |

### 발표·제출

| 문서 | 담당 내용 |
| --- | --- |
| [최종보고서·제출 준비 기준](docs/submission/report.md) | 제출물 점검, 보고서 절별 출처, 캡처 목록 |
| [최종 발표 준비 기준](docs/submission/presentation.md) | 발표·제출 조건, 발표자료 구성, 데모 시나리오 |
| [발표 질의응답 준비](docs/submission/qa.md) | C 담당(shm 전송 계층, 측정)이 직접 설명할 질문과 답, 연습 명령 |

### 기록

| 문서 | 담당 내용 |
| --- | --- |
| [성능 예측](docs/records/prediction.md) | 워크로드 명세와 예측. 구현 전에 커밋하고 이후에는 덧붙이기만 한다 |
| [AI 활용 기록](docs/records/ai-log.md) | AI 사용 내용, AI가 틀린 사례, AI 코드의 결함 |
| [작업 시간](docs/records/worklog.csv) | 날짜, 이름, 한 일, 시간 |
