results/ 안내 - 측정 원자료

이 폴더의 파일 789개(이 안내 제외)는 모두 측정 스크립트(scripts/bench.sh, app-bench.sh, exp-stage1.sh,
exp-stage2.sh)가 측정하면서 쓴 원자료이고, 손으로 고친 값은 없다. 측정은 모두 같은 측정용 컴퓨터에서 했다.

먼저 볼 곳 (보고서 수치의 출처)
  보고서 2장     1단계 IPC 기초 성능 (11/19, 반복 20번)              stage1-r20/
  보고서 3장     성능 예측의 근거, 1단계 첫 측정 (11/18, 반복 5번)   이 폴더 바로 아래의 bench_*.csv, bench_env.txt
  보고서 6장     2단계 본 측정 (11/29, P코어 고정, 반복 30번)        이 폴더 바로 아래의 app_*.csv, app_env.txt
  보고서 6.5절   설계 개선 전후 (11/29, 30번 번갈아)                 exp-app-pipesz30/, exp-app-shmring30/,
                                                                     exp-app-shmmem30/
나머지 폴더는 이 측정에 이르기까지의 앞선 측정과 원인 확인 실험이고, 보고서에는 근거로 나온다(2절).


1. 파일 종류

  bench_latency.csv     1단계 echo 벤치마크의 지연 실행 (동시 요청 1)
  bench_throughput.csv  1단계 echo 벤치마크의 처리량 실행 (동시 요청 16)
  bench_clock.csv       시각 측정(clock_gettime) 한 번의 비용
  bench_pipe.csv        pipe 버퍼 크기를 바꾼 echo 벤치마크 (exp-pipesz-bench/ 에만 있다)
  app_<실험>.csv        2단계 응용. 실험은 7가지: base 기준 조건, type 요청 종류별, draw DRAW 비율,
                        clients 클라이언트 수, workers 워커 수, lock 락 방식, tile 타일 크기
  bench_env.txt         측정을 시작할 때의 환경(시각, 커밋, 반복 수, CPU, 커널, IPC 한도, 그때 CPU 를 쓰던
  app_env.txt           프로세스)과 끝난 시각, 실행 수, 실패 수
  placement.jsonl       워커 실험 동안 모은 스레드별 CPU 번호와 주파수 표본 (exp-app-placement/)
  meas.log              11/29 측정 창의 화면 출력. 시작 전 부하 확인부터 끝까지 (meas-1129/)

  CSV 는 모두 같은 열을 쓴다(include/util.h 의 CSV_HEADER). 한 줄이 실행 한 번의 클라이언트 하나 또는 서버
  하나이고(role 칸), 아래의 "실행 수"는 서버 줄의 수다.
    stage, ipc, role         bench(1단계) / app(2단계), pipe·mq·shm(1단계는 익명 pipe 인 upipe 도), client / server
    experiment, commit, run  실험 이름, 측정한 코드의 커밋, 같은 조건 안의 반복 번호
    조건                     msg_size, clients, inflight(동시 요청), workers, lock, tile, draw_pct, rect, snap,
                             n(요청 수)
    결과                     elapsed_s(측정 구간), lat_mean_us·lat_p50_us·lat_p99_us·lat_max_us(왕복 지연),
                             thr_msg_s(초당 요청), thr_mb_s(초당 MB),
                             req_us·queue_us·lock_us·work_us·resp_us(요청 하나의 구간별 평균: 요청 전송, 큐 대기,
                             락 대기, 처리, 응답 전송. 2단계만), utime_s·stime_s(CPU 시간),
                             nvcsw·nivcsw(자발적·비자발적 문맥 교환), vmrss_kb·vmhwm_kb(메모리 RSS·최대 RSS)
  해당 없는 칸은 비어 있다.


2. 폴더별 내용 (측정한 순서)

  [1단계, 11/18 ~ 11/19]
  bench_*.csv, bench_env.txt (이 폴더 바로 아래)
        1단계 첫 측정, 반복 5번. 11/18 05:14~05:21, 커밋 4d29cb3, 실행 1,120번, 파일 4개. 보고서 3장
  stage1-r20/
        1단계 측정, 반복 20번. 11/19 22:28~22:59, 커밋 7fcc799, 실행 4,480번, 파일 4개. 보고서 2장
  exp-msgmax-up/   mq 한도를 올림(msgmax 8192 -> 1048640, msgmnb 16384 -> 16777216). mq 만, 전체 조합
  exp-cpu1/        모든 프로세스를 논리 CPU 하나(2번, P코어)에 묶음. 64KB·1MB, 클라이언트 1
  exp-pbig/        P코어(CPU 0~3)에 묶음. 64KB·1MB, 클라이언트 1 (exp-cpu1 의 대조군)
  exp-pcore/       P코어(CPU 0~3)에 묶음. 64B·4KB, 클라이언트 1
  exp-ecore/       E코어(CPU 4~11)에 묶음. 64B·4KB, 클라이언트 1
        1단계 원인 확인 실험, 반복 20번. 11/19 22:22~23:11, 커밋 7fcc799(exp-pbig 만 cbebff6),
        실행 2,080번(exp-msgmax-up 1,120번, 나머지 240번씩), 파일 4개씩. 보고서 2.4절

  [2단계 첫 측정과 원인 확인 실험, 11/20, 커밋 5986da6]
  exp-app-servercmp/
        서버 비교. main 의 서버(main-*, 커밋 5986da6)와 따로 만든 서버(alt-*, 커밋 0ad642b)를 기준 조건·워커 수
        실험으로 번갈아 잼(조건마다 6번). 21:04~21:12, 실행 432번, 폴더 12개. 보고서 9.4절(11/20)
  app-1120/
        2단계 첫 측정. CPU 를 고정하지 않음, 반복 20번. 21:12~21:35, 실행 2,340번(실험 7가지의 조건 39개
        × IPC 3 × 20), 파일 8개. 보고서 6.2절의 편차 비교 표, 6.4절 (4)
  exp-app-wsteps/      워커 1~8(3·5·6 포함), CPU 배치는 운영체제에 맡김. 21:35~21:37, 실행 105번
  exp-app-ecore/       워커 실험을 E코어(CPU 4~11)에 묶음. 21:38~21:39, 실행 60번
  exp-app-pcore/       워커 실험을 P코어(CPU 0~3)에 묶음. 21:39~21:40, 실행 60번
  exp-app-placement/   워커 실험을 돌리며 스레드의 CPU 와 주파수를 표본으로 모음. 21:40, 실행 24번
                       (표본 수집이 CPU 를 쓰므로 이 폴더의 처리량은 비교에 쓰지 않았다)
  exp-app-ecore-mix/   기준·클라이언트 수·DRAW 비율 실험을 E코어에 묶음. 21:40~21:43, 실행 270번
  exp-app-pcore-mix/   같은 실험을 P코어에 묶음. 21:43~21:45, 실행 270번
        원인 확인 실험: 같은 코드에서 CPU 배치 하나만 바꿈, 반복 5번(placement 는 2번). 보고서 6.4절 (4)

  [설계 개선 첫 실험, 11/23, 커밋 0e0042f]
  exp-app-pipesz/      pipe FIFO 버퍼 64KB(64k) / 1MB(1m). 요청 종류별·기준 실험, 조건마다 10번.
                       20:22~20:31, 실행 480번, 폴더 20개
  exp-app-shmmem/      shm 링 칸 수: 기본(def) / 요청 링만 최소 257칸(req) / 요청·응답 링 모두 최소(min).
                       클라이언트 수·요청 종류별 실험, 조건마다 6번. 20:31~20:38, 실행 504번, 폴더 18개
  exp-app-pipesz2/     exp-app-pipesz 의 교차 확인. 버퍼 64KB / 256KB / 1MB, 요청 종류별 실험, 조건마다 6번.
                       20:49~20:55, 실행 360번, 폴더 18개
  exp-pipesz-bench/    같은 세 버퍼로 1단계 echo 벤치(bench_pipe.csv: 256KB·1MB, 동시 요청 1·16, 5번 번갈아).
                       실행 120번
        CPU 를 고정하지 않은 것(free)과 P코어에 고정한 것(pcore)을 함께 잼. 보고서 6.5절
        (개선 3 의 "응답 링까지 줄이면" 결과는 exp-app-shmmem/ 의 min)

  [2단계 본 측정과 설계 개선 전후, 11/29, 커밋 60efe4f = 이 tar 의 코드]
  app_*.csv, app_env.txt (이 폴더 바로 아래)
        2단계 본 측정. 모든 프로세스를 P코어(CPU 0~3)에 고정, 반복 30번. 02:24~02:46,
        실행 3,510번(실험 7가지의 조건 39개 × IPC 3 × 30), 파일 8개. 보고서 6장
  exp-app-pipesz30/    개선 2. pipe FIFO 버퍼 64KB(64k) / 1MB(1m). 요청 종류별·기준 실험. 02:46~02:56, 실행 720번
  exp-app-shmring30/   개선 1. 세 IPC(shm 은 요청 링 하나를 함께 씀, shared) / shm 클라이언트별 요청 링(per).
                       기준·클라이언트 수 실험. 02:56~03:06, 실행 720번
  exp-app-shmmem30/    개선 3. shm 요청 링 1,028칸(def) / 257칸(req). 클라이언트 수·요청 종류별 실험.
                       03:06~03:16, 실행 840번
        모두 P코어에 고정하고 전후를 30번 번갈아 잼(짝수 번째는 순서를 바꿈), 폴더 60개씩. 보고서 6.5절
  meas-1129/meas.log   위 11/29 측정 창의 출력 (보고서 6.2절의 측정 조건)

  *_env.txt 의 "## 측정 끝" 줄에 실행 수와 실패 수가 있다(모두 실패 0번).


3. 실행마다 폴더가 따로 있는 실험 (파일 수가 많은 이유)

  서버 비교와 설계 개선 실험은 비교하는 조건들을 한 번씩 번갈아 실행해, 시간에 따라 컴퓨터 상태가 바뀌어도
  한쪽 조건에만 쏠리지 않게 했다. 번갈아 부를 때마다 결과를 새 폴더에 쓰므로 폴더 이름이 <조건>-<배치>-<번> 이다.
    조건   64k, 256k, 1m      pipe FIFO 버퍼 크기 (서버 환경 변수 OSP_PIPE_SZ)
           shared, per        shm 요청 링을 함께 쓰기 / 클라이언트마다 (OSP_SHM_REQ_RING)
           def, req, min      shm 링 칸 수 기본 / 요청 링만 최소 / 둘 다 최소 (OSP_SHM_REQ_CHUNKS 등)
           main, alt          main 의 서버 / 따로 만든 서버
    배치   free               CPU 를 고정하지 않음
           pcore              모든 프로세스를 P코어(CPU 0~3)에 고정
    번     번갈아 부른 차례 (1부터)
  폴더 하나에는 그 회차의 app_<실험>.csv 1~2개와 app_env.txt 가 있다. 이런 폴더가 7개 실험에 248개(파일 726개)라
  tar 의 파일이 많다. 같은 조건의 값은 폴더들을 함께 읽어 모은다(scripts/compare-app.py 가 그렇게 한다).


4. 다시 만들기와 검사

  - 요약표와 그래프는 scripts/plot-bench.py, plot-app.py, compare-bench.py, compare-app.py 가 이 원자료로 만든다
    (명령은 readme.txt 4절). 만든 요약과 그림은 공개 저장소의 docs/assets/ 에도 있다.
  - make test 의 T-40, T-41 이 원자료를 검사한다(1단계 조합이 다 있는가, 모든 CSV 의 머리글이 같은가).
  - CSV 의 commit 칸이 그 실행에 쓴 코드다. 이 tar 의 Makefile, include/, src/, scripts/ 는 11/29 측정의 커밋
    60efe4f 와 같다. 그보다 앞선 측정(11/18~11/23)을 그때의 코드로 다시 재려면 공개 저장소
    https://github.com/unix-ipc-canvas/canvas 에서 그 커밋을 받는다(0ad642b 는 브랜치 feat/server-stage2 에 있다).
      git clone https://github.com/unix-ipc-canvas/canvas.git && cd canvas && git checkout 5986da6
