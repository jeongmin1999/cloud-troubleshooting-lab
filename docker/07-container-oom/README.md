# Docker Container OOMKilled

## 1. 실습 목적

컨테이너의 메모리 사용량이 설정된 제한을 초과하면
어떤 문제가 발생하는지 확인하고, 원인을 분석하여 해결한다.

- 메모리 사용량 모니터링
- OOMKilled 발생 원인 확인
- 기존 컨테이너의 리소스 설정 변경

## 2. 실습 환경 구성

- Docker Desktop (macOS)
- Python 3.12 Slim
- Container: oom-lab

Python 스크립트 실행만 필요한 환경이므로 불필요한 패키지가
적은 slim 이미지를 사용했다.

```bash
docker pull python:3.12-slim
```

memory-test.py는 8MiB씩 12회에 걸쳐 총 96MiB의
데이터를 메모리에 저장하도록 구성했다.

반복 실행마다 3초씩 대기하여 메모리 사용량의 변화를
확인할 수 있도록 했다.

![Memory Test Configuration](images/01-memory-test-configuration.png)

## 3. 메모리 부족 상황 재현

```bash
docker run -d --name oom-lab \
  --memory=64m \
  --memory-swap=64m \
  -v "$(pwd)/memory-test.py:/memory-test.py:ro" \
  python:3.12-slim python -u /memory-test.py
```

| 옵션 | 사용 이유 |
|---|---|
| --memory | 메모리 사용량을 64MiB로 제한 |
| --memory-swap | memory와 동일하게 설정하여 Swap 사용 방지 |
| $(pwd) | 현재 작업 디렉터리의 절대 경로 |
| -v | 호스트의 Python 파일을 컨테이너에 마운트 |
| :ro | Read Only, 읽기 전용 |
| python -u | Unbuffered, 로그를 즉시 출력 |

Swap 사용을 제한한 이유는 메모리 부족 상황을
명확하게 재현하기 위해서이다.

```bash
docker stats oom-lab
```

stats는 Statistics의 줄임말로 컨테이너의 CPU,
메모리, 네트워크 및 디스크 I/O 사용량을 확인할 수 있다.

![Memory Usage Before OOM](images/02-memory-usage-before-oom.png)

메모리 사용량이 62MiB, 사용률이 96.88%까지 증가한
이후 컨테이너가 종료되었다.

## 4. 장애 원인 분석

```bash
docker ps -a
docker logs oom-lab
docker inspect --format '{{.State.OOMKilled}}' oom-lab
```

![Container OOM Killed](images/03-container-oom-killed.png)

확인 결과:

- Status: Exited (137)
- OOMKilled: true
- 마지막 메모리 할당 로그: 56MiB

OOM은 Out Of Memory의 약자로 메모리가 부족한 상태를 의미한다.

Exit Code 137은 SIGKILL(9)에 의해 프로세스가
종료되었음을 의미한다.

다만 Exit Code 137만으로는 OOM 여부를 판단할 수 없으므로
docker inspect를 통해 실제 종료 원인을 확인했다.

스크립트의 데이터 할당량 외에도 Python 실행에 필요한
메모리가 존재하기 때문에 64MiB 할당을 완료하기 전에 종료되었다.

## 5. 메모리 제한 변경

```bash
docker update --memory=128m --memory-swap=128m oom-lab
```

docker update를 사용하여 컨테이너를 재생성하지 않고
메모리 제한을 64MiB에서 128MiB로 변경했다.

```bash
docker start oom-lab
docker stats oom-lab
```

![Memory Limit Increased](images/04-memory-limit-increased.png)

메모리 제한 변경 후 99.64MiB까지 사용하는 것을 확인했다.

## 6. 해결 결과

```bash
docker ps -a
docker logs --tail 15 oom-lab
docker inspect --format 'OOMKilled={{.State.OOMKilled}} ExitCode={{.State.ExitCode}}' oom-lab
```

![OOM Resolved](images/05-oom-resolved.png)

| 항목 | 변경 전 | 변경 후 |
|---|---|---|
| 메모리 제한 | 64MiB | 128MiB |
| 관측 메모리 사용량 | 62MiB | 99.64MiB |
| 메모리 사용률 | 96.88% | 77.85% |
| Exit Code | 137 | 0 |

96MiB의 메모리 할당을 완료하고 정상 종료되었다.

메인 프로세스인 Python 스크립트가 실행을 완료하면
컨테이너도 함께 종료되므로 이번 실습에서는
Running이 아닌 Exit Code 0을 성공 기준으로 판단했다.

## 7. 추가 학습

### 메모리 설정 범위

메모리 제한을 설정하는 것은 해당 용량을 미리 확보하는
것이 아니라 최대 사용량을 지정하는 것이다.

- 최소 제한 설정값: 6MiB
- 실제 사용 가능량: 호스트 및 Docker VM의 리소스에 의존
- memory-reservation: 메모리 부족 시 적용되는 Soft Limit
- memory-swap: 메모리와 Swap의 합계 제한

Docker Desktop은 Linux VM에서 컨테이너를 실행하므로
Mac의 전체 메모리와 Docker에서 사용 가능한 메모리는 다를 수 있다.

### docker update로 변경 가능한 설정

| 옵션 | 역할 |
|---|---|
| --memory | 메모리 사용량 제한 |
| --memory-swap | 메모리와 Swap 제한 |
| --cpus | CPU 사용량 제한 |
| --cpuset-cpus | 사용 가능한 CPU 코어 지정 |
| --cpu-shares | CPU 경합 시 상대적 사용 비중 |
| --pids-limit | 프로세스 및 스레드 수 제한 |
| --blkio-weight | 블록 장치 I/O 가중치 |
| --restart | 재시작 정책 |

Docker는 Linux의 cgroups(Control Groups)를 활용하여
컨테이너의 CPU 및 메모리 등의 리소스를 제어한다.

앞선 실습에서는 포트 매핑과 볼륨 마운트 설정 변경을 위해
컨테이너를 재생성했지만, CPU와 메모리 제한은
docker update를 통해 변경할 수 있다는 것을 알게 되었다.

실제 운영 환경에서는 무조건 메모리 제한을 늘리는 것이 아니라
애플리케이션의 메모리 사용량과 누수 여부,
호스트의 가용 리소스도 함께 확인해야 한다.
