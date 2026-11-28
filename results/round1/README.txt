results/round1/ — 1차 측정 원자료 (최종보고서 3.3절)

2단계는 두 번 했다. 이 폴더는 1차(그림판 1개, 클라이언트 1~8개. 1차 예측 11/18 → 구현
11/18~11/20 → 측정)의 원자료다. 보고서 6장의 2단계 결과는 2차(results/app/)이고, 1차 원자료는
3.3절에서 1차 예측을 검증하고 예측을 바꾼 이유를 보이는 데에만 쓴다. 1단계 원자료(results/ 바로
아래의 bench_*.csv, results/stage1-r20/, results/exp-*/)는 1차와 2차가 함께 쓴다.

1차 코드는 지금 코드와 다르고 이 tar에는 들어 있지 않다(팀 저장소 이력에 있다). 실험마다
app_env.txt의 "===" 줄에 측정 시각과 코드 커밋이 있다. CSV 형식도 1차 코드의 것이라 지금의 원자료
검사(make test 의 T-41, T-42)에서는 뺐다.

측정은 모두 측정용 컴퓨터(커널 7.0.0-43)의 터미널에서 했다.

  app_*.csv, app_env.txt     11/20 21:12~21:35  본 측정. 실험 7가지(요청 종류, 기준, 클라이언트 수,
                                                 워커 수, 락 방식, 타일 크기, DRAW 비율), 반복 20번,
                                                 실행 2,340번, 실패 0번
  exp-app-servercmp/         11/20 21:04~21:12  서버 구현 두 가지의 비교 (실행 432번)
  exp-app-wsteps/            11/20 21:35~21:45  원인 확인: 워커 수 1~8 세분
  exp-app-ecore/, exp-app-pcore/, exp-app-ecore-mix/, exp-app-pcore-mix/
                                                 원인 확인: E코어·P코어에 묶어 다시 잰 것
  exp-app-placement/                             원인 확인: 스레드 배치와 CPU 주파수 표본
                                                 (원인 확인 실험 합계 실행 789번)
  exp-app-pipesz/, exp-app-pipesz2/, exp-pipesz-bench/
                             11/23 20:22~20:56  설계 개선: pipe 버퍼 64KB / 256KB / 1MB
  exp-app-shmmem/            11/23 20:31~20:38  설계 개선: shm 링 크기 줄이기 (메모리)
  exp-app-shmring/           11/24 02:33~02:39  설계 개선: shm 클라이언트별 요청 링 (클라이언트 상한 16)
  exp-pipe-lockwait/         같은 때            원인 확인: pipe 송신 잠금 대기 (1단계 벤치)
  exp-pipecpu/               같은 때            원인 확인: pipe 버퍼 × CPU 수 (1단계 벤치)
