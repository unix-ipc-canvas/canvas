UNIX시스템프로그래밍 설계과제 - 공유 캔버스 서버
(이 tar 에 무엇이 있는지는 6절, 측정 원자료 results/ 의 폴더별 안내는 results/README.txt)

1. 실행 환경
   (모든 측정을 한 측정용 컴퓨터. 측정마다 results/.../bench_env.txt, results/app_env.txt 에 같은 내용이 남는다)
   - OS / 커널: Ubuntu 26.04.1 LTS / 11/18~11/23 측정 7.0.0-43-generic, 11/29 측정 7.0.0-44-generic
   - gcc: gcc (Ubuntu 15.2.0-16ubuntu1) 15.2.0
   - CPU / 코어 수 / 메모리: Intel Core 5 120U, 10코어(P코어 2개 + E코어 8개) 12스레드 / 메모리 14GiB
   - 가상화 여부: 없음 (systemd-detect-virt: none). CPU 주파수 관리자 powersave
   - IPC 한도(기본값): msgmax 8192, msgmnb 16384, PIPE_BUF 4096, pipe 버퍼 65536

2. 컴파일
   make            전체 (1단계 벤치마크 + 2단계 응용, 3가지 IPC)
   make bench      1단계 벤치마크만
   make app        2단계 응용만
   make pipe       pipe 버전만 (mq, shm 도 같음)
   make test       검증 스크립트 실행 (PASS / FAIL / SKIP 출력)

3. 실행
   서버를 먼저 띄우고(같은 IPC 의 서버는 하나만), 다른 터미널에서 같은 IPC 의 클라이언트를 띄운다.
     ./bin/server_shm                                 워커 4, 전역 락
     for i in 0 1 2 3; do ./bin/client_shm -i $i -f 16 & done; wait    클라이언트 4개 (번호는 서로 달라야 한다)
     ./bin/verify -c 4                                위 4개 클라이언트의 정답 체크섬
   서버는 Ctrl+C(SIGINT) 또는 kill -TERM 으로 끝낸다. 받은 요청을 다 처리한 뒤 canvas_shm.pgm 을 저장하고
   "checksum <16진수>" 를 출력한다. 이 값이 verify 의 출력과 같아야 한다.
   서버 옵션 (괄호는 기본값)
     -w N   워커 수 1~64 (4)
     -l S   락 방식 global, tile, tile-rw, none (global). none 은 경쟁 상태 시연용이다
     -t N   타일 한 변, 16~1024 의 2의 거듭제곱 (64). tile, tile-rw 에서만 쓴다
     -d     작업 큐와 워커 없이 수신 스레드가 직접 처리한다 (큐 비용 확인용)
     -p F   끝날 때 저장할 PGM 경로 (canvas_<ipc>.pgm)
     -O F   끝날 때 서버 자원 사용량을 CSV F 에 한 줄 덧붙인다. -e 실험, -R 반복, -C 커밋은 그 줄의 칸 (측정 스크립트용)
   서버 환경 변수 (실험용, 주지 않으면 기본값)
     pipe: OSP_PIPE_SZ (FIFO 버퍼 바이트, 기본은 커널 기본값 64KB)
     shm:  OSP_SHM_CHUNK, OSP_SHM_REQ_CHUNKS, OSP_SHM_RESP_CHUNKS (링의 칸 크기와 요청 링·응답 링의 칸 수)
           OSP_SHM_REQ_RING=per (요청 링을 클라이언트마다 따로 둔다. 기본 shared 는 링 하나를 함께 쓴다.
                                 이때 요청 링 칸 수는 2047 이하)
   클라이언트 주요 옵션: -i 번호 -n 요청수 -m DRAW비율 -f 동시요청수
   사람이 직접 그리기: 서버를 띄운 뒤 터미널마다 ./bin/draw_shm (pipe, mq 도 같음). 여러 명이 동시에 그린다.
     마우스 왼쪽 끌기=그리기, 1~9=색, b/r=붓/사각형, [ ]=붓 크기, 휠·+/-/0=확대, 방향키=이동, q=끝
   클라이언트, 검증기, 벤치마크(bench_*)의 모든 옵션과 기본값은 -h 로 본다. 예: ./bin/client_shm -h

4. 측정 재현
   제출 tar 에는 git 기록(.git)이 없다. 측정 스크립트(bench.sh, app-bench.sh 와 이를 부르는 exp-stage1.sh,
   exp-stage2.sh)는 측정한 코드의 커밋을 CSV 에 남기려고 검사하다가 "커밋하지 않은 코드 변경이 있다" 며 멈추므로,
   tar 에서 다시 잴 때는 먼저 export ALLOW_DIRTY=1 을 실행한다. 이때 CSV 의 commit 칸은 unknown-dirty 가 된다.
   1단계 (IPC 기초 성능, 측정용 컴퓨터에서 다른 무거운 프로그램을 끄고 실행)
     OUT=results/stage1-r20 scripts/bench.sh    반복 20번, 약 32분 -> results/stage1-r20/bench_*.csv, bench_env.txt
     scripts/exp-stage1.sh                      CPU 배치 실험 -> results/exp-cpu1, exp-pbig, exp-pcore, exp-ecore
     python3 scripts/plot-bench.py results/stage1-r20 docs/assets/bench/stage1-r20    그래프와 요약표
     python3 scripts/compare-bench.py docs/assets/bench/experiments.md results/stage1-r20:results/exp-msgmax-up results/stage1-r20:results/exp-pbig results/exp-pbig:results/exp-cpu1 results/stage1-r20:results/exp-pcore results/stage1-r20:results/exp-ecore
     mq 한도 상향 실험(관리자 권한): sudo sysctl -w kernel.msgmax=1048640 kernel.msgmnb=16777216
       뒤 IPCS=mq OUT=results/exp-msgmax-up scripts/bench.sh, 끝나면 sudo sysctl -w kernel.msgmax=8192 kernel.msgmnb=16384
     results/ 바로 아래의 bench_*.csv 는 처음 측정(반복 5번)으로, 성능 예측의 근거다.
   2단계 (응용, 모든 프로세스를 P코어에 고정)
     taskset -c 0-3 env REPS=30 scripts/app-bench.sh
                                                실험 7가지의 조건 39개 × IPC 3 × 반복 30번(3,510번), 약 22분 -> results/app_*.csv, app_env.txt
     python3 scripts/plot-app.py                그래프와 요약표 -> docs/assets/app/
     EXPS="pipesz30 shmring30 shmmem30" scripts/exp-stage2.sh
                                                설계 개선 전후를 30번 번갈아(2,280번, 약 30분) -> results/exp-app-pipesz30, exp-app-shmring30, exp-app-shmmem30
     python3 scripts/compare-app.py results/exp-app-pipesz30 docs/assets/app/exp-app-pipesz30 64k
                                                전후 비교표와 그래프 (shmring30 은 기준 shared, shmmem30 은 def)
     scripts/exp-stage2.sh                      원인 확인 실험(11/20, 약 10분) -> results/exp-app-*/
     results/app-1120/ 은 CPU 를 고정하지 않은 2단계 첫 측정(11/20, 반복 20번)이고, results/meas-1129/ 는 11/29 측정 창의 출력이다.

5. IPC 자원 확인
   실행 종료 후 ipcs 로 남은 자원이 없는지 확인한다.
   비정상 종료로 남았으면 make ipcclean

6. tar 안의 파일 (make dist 로 만든다)
   Makefile, readme.txt   빌드와 이 안내
   include/, src/         프로그램 소스 19개
     src/transport/       IPC 별 전송 계층 transport_pipe.c, transport_mq.c, transport_shm.c
                          (transport_upipe.c 는 1단계 벤치마크 전용 익명 pipe)
     src/common/          서버 server.c, 클라이언트 client.c, 그리기 클라이언트 draw.c, 검증기 verify.c,
                          캔버스 canvas.c, 워크로드 workload.c, 공통 함수 util.c
     src/bench/           1단계 echo 벤치마크 bench.c
     src/test/            make test 가 쓰는 시험 도구 tptest.c(전송 계층), apptest.c(서버)
   scripts/               측정(bench.sh, app-bench.sh, exp-stage1.sh, exp-stage2.sh), 그래프·요약표(plot-*.py,
                          compare-*.py), 시험(verify.sh = make test), 시연(demo.sh, race-demo.sh) 등 19개
   results/               측정 원자료 789개. 서버 비교와 설계 개선 실험은 번갈아 잰 회차마다 폴더를 따로 두어
                          파일이 많다(폴더 248개에 726개). 폴더마다 어느 측정인지(날짜, 커밋, 실행 수)와
                          보고서 어디에 쓰였는지는 results/README.txt 에 있다.
   이 tar 의 Makefile, include/, src/, scripts/ 는 11/29 측정 때의 커밋 60efe4f 와 같다. 그보다 앞선 원자료는
   그때의 커밋(CSV 의 commit 칸)으로 쟀다.
