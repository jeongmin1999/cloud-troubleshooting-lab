# Docker 호스트 포트 충돌로 인한 컨테이너 실행 실패

## 1. 실습 개요

Docker에서 동일한 호스트 포트를 사용하는 컨테이너를 실행할 경우 발생하는 포트 충돌을 재현하였다.

컨테이너 상태, 오류 메시지, 호스트의 포트 사용 현황을 확인하여 장애 원인을 분석하고, 기존 컨테이너를 중단하지 않고 새로운 컨테이너의 포트 매핑을 변경하여 해결하였다.

## 2. 실습 환경

| 항목 | 환경 |
|---|---|
| Host OS | macOS (ARM64) |
| Container Runtime 환경 | Docker Desktop |
| Container Image | nginx:latest |
| Nginx Version | 1.31.11 |
| Network | Docker 기본 Bridge Network |
| 실습 유형 | Host Port Conflict |

### 디렉토리 구조

```text
03-host-port-conflict/
├── README.md
└── images/
    ├── 01-existing-container-running.png
    ├── 02-host-port-conflict.png
    ├── 03-container-error-analysis.png
    ├── 04-host-port-usage.png
    └── 05-port-conflict-resolved.png
```

## 3. 장애 상황 재현

### 3-1. 기존 컨테이너 실행

Nginx 컨테이너를 실행하고 호스트의 8080번 포트를 컨테이너 내부의 80번 포트에 매핑하였다.

```bash
docker run -d --name nginx-web-01 -p 127.0.0.1:8080:80 nginx:latest
```

```bash
docker ps
curl -I http://localhost:8080
```

컨테이너가 Up 상태이며 HTTP 200 OK 응답이 반환되는 것을 확인하였다.

![기존 컨테이너 정상 실행](images/01-existing-container-running.png)

### 3-2. 동일한 호스트 포트로 컨테이너 실행

기존 컨테이너가 사용 중인 호스트 IP와 포트를 동일하게 지정하여 두 번째 컨테이너를 실행하였다.

```bash
docker run -d --name nginx-web-02 -p 127.0.0.1:8080:80 nginx:latest
```

실행 결과 다음과 같은 오류가 발생하였다.

```text
failed to set up container networking
Bind for 127.0.0.1:8080 failed: port is already allocated
```

## 4. 장애 증상 확인

```bash
docker ps
docker ps -a
```

컨테이너 상태를 확인한 결과는 다음과 같다.

| Container | Status | Host Port | Container Port |
|---|---|---|---|
| nginx-web-01 | Up | 8080 | 80 |
| nginx-web-02 | Created | 바인딩 실패 | 80 |

기존 컨테이너는 정상적으로 실행 중이었으며, 두 번째 컨테이너는 생성되었지만 실행되지 못한 Created 상태였다.

![호스트 포트 충돌 발생](images/02-host-port-conflict.png)

## 5. 장애 원인 분석

### 5-1. 컨테이너 로그 확인

```bash
docker logs nginx-web-02
```

컨테이너 로그를 확인하였으나 아무런 내용도 출력되지 않았다.

이전 컨테이너 종료 실습에서는 Nginx 설정 파일의 오류가 로그에 기록되었지만, 이번 실습에서는 Nginx가 실행되기 전 Docker의 네트워크 설정 단계에서 오류가 발생하였다.

따라서 컨테이너 내부 로그가 아닌 Docker가 기록한 오류 정보를 추가로 확인하였다.

### 5-2. 컨테이너 상세 상태 확인

```bash
docker inspect --format 'Status: {{.State.Status}}
ExitCode: {{.State.ExitCode}}
Error: {{.State.Error}}' nginx-web-02
```

실제 확인 결과는 다음과 같다.

```text
Status: created
ExitCode: 128
Error: failed to set up container networking
...
Bind for 127.0.0.1:8080 failed: port is already allocated
```

| 항목 | 확인 결과 |
|---|---|
| Status | created |
| ExitCode | 128 |
| Error | 호스트 포트 바인딩 실패 |

Nginx 프로세스가 실행되기 전에 Docker의 네트워크 설정 과정에서 실패한 것을 확인하였다.

ExitCode 128은 이번 환경에서 Docker가 기록한 값이며, 모든 포트 충돌 장애에서 동일한 값이 반환된다고 단정할 수는 없다.

![컨테이너 오류 분석](images/03-container-error-analysis.png)

### 5-3. 호스트 포트 점유 상태 확인

호스트에서 실제로 8080번 포트를 사용하고 있는 프로세스를 확인하였다.

```bash
lsof -nP -iTCP:8080 -sTCP:LISTEN
```

조회 결과 Docker 관련 프로세스가 127.0.0.1:8080에서 LISTEN 중인 것을 확인하였다.

```text
COMMAND    PID    ... NAME
com.docke  16698  ... TCP 127.0.0.1:8080 (LISTEN)
```

macOS의 Docker Desktop은 Linux 가상 머신을 기반으로 컨테이너를 실행하기 때문에 호스트에서는 Nginx 대신 Docker 관련 프로세스가 표시되었다.

이어서 해당 포트를 공개하고 있는 컨테이너를 확인하였다.

```bash
docker ps --filter publish=8080
```

실행 결과 nginx-web-01 컨테이너가 조회되었다.

현재 실습처럼 컨테이너 수가 적은 환경에서는 docker ps의 PORTS 항목만 확인해도 충분하지만, Docker 외부의 프로세스가 포트를 점유하고 있는 경우에는 lsof를 활용할 수 있다.

![호스트 포트 사용 현황](images/04-host-port-usage.png)

### 5-4. 최종 장애 원인

기존 nginx-web-01 컨테이너가 호스트의 127.0.0.1:8080을 사용하고 있는 상태에서 nginx-web-02 컨테이너도 동일한 호스트 IP와 TCP 포트를 사용하도록 설정하였다.

이로 인해 Docker가 두 번째 컨테이너의 포트를 바인딩하지 못하였다.

```text
macOS Host
127.0.0.1:8080
       |
       +----> nginx-web-01:80 (Running)
       |
       X----> nginx-web-02:80 (Created)
```

컨테이너 내부의 80번 포트가 중복된 것이 아니라 호스트의 8080번 포트가 중복된 것이 장애 원인이었다.

## 6. 장애 해결

기존 컨테이너를 중단하여 8080번 포트를 확보하는 방법도 있지만, 기존 서비스에 영향을 주지 않기 위해 두 번째 컨테이너의 호스트 포트를 8081번으로 변경하기로 하였다.

이미 생성된 컨테이너의 포트 매핑은 일반적인 Docker CLI 명령으로 변경할 수 없으므로 실행에 실패한 컨테이너를 삭제하였다.

```bash
docker rm nginx-web-02
```

이후 호스트 포트를 8081번으로 변경하여 컨테이너를 재생성하였다.

```bash
docker run -d --name nginx-web-02 -p 127.0.0.1:8081:80 nginx:latest
```

### 변경 전후 비교

| 항목 | 변경 전 | 변경 후 |
|---|---|---|
| nginx-web-01 | 8080:80 | 8080:80 |
| nginx-web-02 | 8080:80 | 8081:80 |
| 호스트 포트 충돌 | 발생 | 해결 |

```text
macOS Host
127.0.0.1:8080 ----> nginx-web-01:80
127.0.0.1:8081 ----> nginx-web-02:80
```

## 7. 정상 동작 검증

```bash
docker ps
curl -I http://localhost:8080
curl -I http://localhost:8081
```

두 컨테이너 모두 Up 상태이며 각각 HTTP 200 OK 응답을 반환하는 것을 확인하였다.

| Container | Container ID | Port Mapping | HTTP Status |
|---|---|---|---|
| nginx-web-01 | 9ac1b8d538a0 | 8080:80 | 200 OK |
| nginx-web-02 | 57113b0990a5 | 8081:80 | 200 OK |

기존 nginx-web-01의 컨테이너 ID가 유지되었으며, 실행 시간도 계속 증가한 것을 확인하였다.

이를 통해 기존 컨테이너를 재시작하지 않고 포트 충돌을 해결하였음을 확인하였다.

![포트 충돌 해결 및 정상 동작 검증](images/05-port-conflict-resolved.png)

## 8. 추가 학습 및 복습

### 8-1. Docker 포트 매핑과 IP 바인딩

Docker의 포트 매핑은 다음과 같은 구조로 구성된다.

```text
-p HOST_IP:HOST_PORT:CONTAINER_PORT
```

| 항목 | 의미 |
|---|---|
| HOST_IP | 요청을 수신할 호스트 IP 주소 |
| HOST_PORT | 호스트에서 요청을 수신할 포트 |
| CONTAINER_PORT | 컨테이너 내부에서 요청을 전달받을 포트 |

HOST_IP를 지정하는 방식에 따라 접근 가능한 범위가 달라진다.

| 설정 | 의미 |
|---|---|
| 127.0.0.1:8080:80 | 호스트 로컬에서만 접근 |
| 0.0.0.0:8080:80 | 모든 호스트 IPv4 인터페이스에서 요청 수신 |
| 8080:80 | 기본 설정에서 모든 호스트 인터페이스에 포트 공개 |
| 192.168.0.15:8080:80 | 지정된 호스트 IP에서 요청 수신 |

특정 IP 주소를 지정할 경우 일반적으로 호스트에 실제 할당된 IP 주소를 사용해야 한다.

이번 실습에서는 외부 접근이 필요하지 않으므로 127.0.0.1을 사용하였다.

### 8-2. 컨테이너 내부 포트가 중복되어도 되는 이유

기본 Bridge Network 환경에서 각 컨테이너는 독립적인 Network Namespace를 사용한다.

따라서 각 컨테이너에서 동일한 80번 포트를 사용하더라도 서로 충돌하지 않는다.

하지만 호스트의 동일한 IP와 TCP 포트를 여러 컨테이너에 동시에 매핑할 경우 충돌이 발생한다.

### 8-3. lsof 명령어

lsof는 List Open Files의 약자로 프로세스가 열고 있는 파일을 조회하는 명령어이다.

Unix 계열 운영체제에서는 네트워크 소켓도 파일 디스크립터를 통해 관리하기 때문에 포트를 점유하고 있는 프로세스를 확인할 수 있다.

```bash
lsof -nP -iTCP:8080 -sTCP:LISTEN
```

| 옵션 | 의미 |
|---|---|
| lsof | List Open Files |
| -n | IP 주소를 호스트 이름으로 변환하지 않음 |
| -P | 포트 번호를 서비스 이름으로 변환하지 않음 |
| -i | Internet, 네트워크 관련 파일 조회 |
| TCP:8080 | TCP 8080번 포트로 조회 범위 제한 |
| -sTCP:LISTEN | TCP LISTEN 상태의 소켓만 조회 |

간단하게 특정 포트의 사용 현황을 확인할 수도 있다.

```bash
lsof -i :8080
```

### 8-4. Created와 Exited 상태의 차이

| 상태 | 의미 |
|---|---|
| Created | 컨테이너가 생성되었지만 실행되지 않은 상태 |
| Running | 컨테이너가 실행 중인 상태 |
| Exited | 컨테이너가 실행된 이후 종료된 상태 |

이전 실습과 이번 실습의 장애 발생 지점을 비교하였다.

| 항목 | 02 Container Exit | 03 Host Port Conflict |
|---|---|---|
| 장애 원인 | Nginx 설정 오류 | 호스트 포트 충돌 |
| 장애 발생 단계 | Nginx 실행 단계 | Docker 네트워크 설정 단계 |
| 컨테이너 상태 | Exited | Created |
| ExitCode | 1 | 128 |
| docker logs | 오류 로그 존재 | 출력 없음 |
| 해결 방법 | 설정 수정 후 재시작 | 포트 변경 후 재생성 |

컨테이너가 정상적으로 실행되지 않는다는 동일한 증상이 발생하더라도 장애 발생 단계에 따라 확인해야 하는 정보와 해결 방법이 달라질 수 있다.

## 9. 실습을 통해 배운 점

- 호스트 포트와 컨테이너 내부 포트의 차이를 이해하였다.
- IP 바인딩 설정에 따라 서비스 접근 범위가 달라지는 것을 학습하였다.
- 동일한 호스트 IP와 포트를 사용하는 컨테이너를 실행할 경우 포트 충돌이 발생하는 것을 확인하였다.
- docker logs에 오류가 기록되지 않는 경우 docker inspect를 통해 추가적인 장애 정보를 확인할 수 있다는 것을 알게 되었다.
- docker ps와 lsof를 통해 컨테이너 및 호스트의 포트 사용 현황을 확인하였다.
- 기존 컨테이너를 중단하지 않고 새로운 컨테이너의 포트 매핑을 변경하여 장애를 해결하였다.
