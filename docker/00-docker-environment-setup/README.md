# Docker 실행 환경 점검 및 동작 원리 학습

## 1. 학습 배경

AWS Cloud School 교육 과정에서는 지급받은 Windows 환경에서 Docker 실습을 진행하였음.

이후 개인 macOS 환경에서 Docker 실습을 재개하기 위해 기존에 설치되어 있던 Docker의 실행 상태를 확인함.

환경 점검 과정에서 Docker Daemon 연결 오류가 발생하여 원인을 확인하고, 이를 해결하는 과정에서 Docker의 기본적인 실행 구조를 학습함.

## 2. 실습 환경

| 항목 | 환경 |
|---|---|
| OS | macOS |
| Architecture | ARM64 |
| Shell | zsh |
| Docker Client | 29.1.3 |
| Docker Desktop | 4.57.0 |

## 3. 환경 점검 과정

### 3-1. Docker 설치 및 연결 상태 확인

```bash
docker -v
docker version
```

![Docker Daemon 연결 실패](./images/01-daemon-connection-failed.png)

docker -v 명령어를 통해 Docker CLI가 설치되어 있음을 확인함.

이후 docker version 명령어를 실행하였으나 Client 정보만 출력되고 Server 정보는 출력되지 않음.

Docker가 설치되어 있음에도 정상적으로 사용할 수 없는 이유를 확인하기 위해 오류 메시지를 확인함.

```text
Cannot connect to the Docker daemon
Is the docker daemon running?
```

Docker Client가 Daemon에 연결하지 못하고 있다는 것을 확인하고, Docker 관련 프로세스의 실행 상태를 조회하기로 함.

### 3-2. Docker 관련 프로세스 확인

```bash
ps aux | grep -i docker
```

![Docker 프로세스 확인](./images/02-docker-process-check.png)

#### 명령어 해석

| 명령어 및 옵션 | 의미 |
|---|---|
| ps | Process Status, 실행 중인 프로세스 정보 조회 |
| a | 다른 사용자의 터미널 프로세스도 포함 |
| u | User-oriented, 사용자 중심의 상세 출력 |
| x | 터미널에 연결되지 않은 프로세스도 포함 |
| \| | Pipe, 앞 명령어의 출력을 다음 명령어의 입력으로 전달 |
| grep | 특정 문자열이나 패턴이 포함된 행 검색 |
| -i | Ignore Case, 대소문자 구분 없이 검색 |
| docker | 검색할 문자열 |

Daemon은 일반적으로 사용자 터미널과 관계없이 백그라운드에서 실행되는 프로세스이므로 x 옵션을 사용하여 조회 대상에 포함함.

해당 명령어는 현재 디렉토리의 파일을 조회하는 것이 아니라 macOS에서 실행 중인 프로세스를 조회하는 명령어임.

#### 조회 결과

다음 두 프로세스가 확인됨.

- grep -i docker
- com.docker.vmnetd

grep 프로세스는 검색 명령어 자체에 docker라는 문자열이 포함되어 출력된 것임.

com.docker.vmnetd라는 Docker 관련 프로세스가 실행 중이었으나, 앞서 Docker Daemon에 연결하지 못하는 상태임을 확인하였음.

해당 프로세스는 Docker Desktop의 일부 작업을 돕는 보조 프로세스이며, Docker Engine 자체와는 구분되는 것임을 학습함.

따라서 Docker 관련 프로세스가 존재한다는 것만으로 Docker Engine이 정상적으로 실행 중이라고 판단할 수 없음을 알게 됨.

### 3-3. Docker Desktop 실행

```bash
open -a Docker
docker version
```

![Docker Daemon 연결 성공](./images/03-daemon-connection-success.png)

Docker Desktop이 실행되지 않았을 가능성을 확인하기 위해 macOS 터미널에서 Docker Desktop을 실행함.

#### open 명령어

- open: macOS에서 파일, 디렉토리 또는 애플리케이션을 여는 명령어
- -a: Application, 사용할 애플리케이션 지정
- Docker: 실행할 애플리케이션 이름

open -a Docker는 Finder에서 Docker Desktop을 직접 실행하는 것과 같은 동작임.

Docker Desktop 실행 이후 docker version 명령어를 다시 실행하였으며, 이전에는 출력되지 않았던 Server 정보가 정상적으로 출력되는 것을 확인함.

이를 통해 Docker가 설치되어 있다는 것과 실제 Docker Engine이 실행 중이라는 것은 서로 다른 상태임을 확인함.

### 3-4. 실제 컨테이너 실행 확인

Docker Daemon과의 연결은 정상적으로 이루어졌으나, 실제 컨테이너 실행도 가능한지 확인하기 위해 hello-world 이미지를 사용함.

```bash
docker run --rm hello-world
```

![컨테이너 실행 성공](./images/04-container-run-success.png)

#### 명령어 해석

- run: 이미지를 기반으로 컨테이너를 생성하고 실행
- --rm: Remove, 실행이 종료된 컨테이너를 자동 삭제
- hello-world: Docker 동작 여부를 확인하기 위한 테스트 이미지

실행 결과 로컬 Docker 환경에 hello-world 이미지가 존재하지 않아 Docker Hub에서 이미지를 다운로드하는 과정이 확인됨.

이미지 다운로드 이후 컨테이너가 실행되었으며 Hello from Docker! 메시지가 정상적으로 출력됨.

이를 통해 Docker Engine과의 연결뿐만 아니라 이미지 다운로드 및 실제 컨테이너 실행까지 정상적으로 이루어진 것을 확인함.

## 4. 환경 점검 결과

- Docker CLI 설치 확인
- Docker Desktop 실행 및 Daemon 연결 확인
- Docker Hub 이미지 다운로드 확인
- 컨테이너 생성 및 실행 확인

이후 Docker 트러블슈팅 실습을 진행할 수 있는 환경이 구성됨.

## 5. 학습한 내용

### 5-1. Docker Client와 Daemon의 차이

기존에는 터미널에서 docker 명령어를 사용할 수 있으면 Docker가 정상적으로 실행 중인 상태라고 생각하였음.

이번 실습을 통해 Docker 명령어를 입력하는 프로그램과 실제 컨테이너를 관리하는 프로그램이 구분되어 있음을 확인함.

Docker Client는 사용자가 입력한 명령을 전달하는 역할을 하고, Docker Daemon은 요청을 받아 실제 이미지 다운로드, 컨테이너 생성 및 실행 등의 작업을 처리함.

```text
사용자
  |
  v
Docker Client
  |
  v
Docker Daemon
  |
  v
컨테이너 생성 및 실행
```

따라서 Client가 정상적으로 설치되어 있더라도 Daemon이 실행되지 않거나 연결할 수 없는 상태에서는 컨테이너를 실행할 수 없음.

### 5-2. Daemon과 Socket

Daemon은 사용자가 터미널에서 계속 명령을 입력하지 않아도 백그라운드에서 실행되면서 필요한 요청을 처리하는 프로세스임.

Docker Client가 컨테이너 실행 등의 작업을 요청하려면 Docker Daemon과 통신할 수 있어야 함.

이번 오류 메시지에서는 다음과 같은 Socket 경로가 확인되었음.

```text
~/.docker/run/docker.sock
```

Socket은 프로세스끼리 데이터를 주고받기 위해 사용하는 통신 접점임.

일반적인 파일처럼 경로가 존재하지만 문서나 이미지 파일을 저장하는 목적이 아니라 프로세스 간 통신에 사용됨.

Docker Desktop 환경에서는 macOS 측 Socket을 통해 Linux VM 내부의 Docker Engine으로 요청이 전달됨.

이번 실습에서는 Docker Desktop을 실행하는 것만으로 연결이 정상화되었으며, Socket 경로를 별도로 수정할 필요는 없었음.

### 5-3. macOS에서 Docker가 실행되는 구조

docker version 명령어의 결과에서 Client와 Server의 운영체제가 다르게 표시되는 것을 확인함.

| 구분 | OS/Architecture |
|---|---|
| Client | darwin/arm64 |
| Server | linux/arm64 |

darwin은 macOS 계열을 나타내고 arm64는 CPU 아키텍처를 나타냄.

Linux 컨테이너는 실행 환경의 Linux 커널을 공유하여 동작함.

macOS는 Linux 커널을 사용하지 않으므로 Docker Desktop 내부에 Linux VM을 실행하여 Linux 컨테이너가 동작할 수 있는 환경을 제공함.

```text
MacBook (macOS)
    |
    | Docker 명령어 입력
    v
Docker Client
    |
    | 요청 전달
    v
Docker Desktop 내부 Linux VM
    |
    v
Docker Daemon
    |
    v
Container
```

즉, macOS 터미널에서 명령어를 입력하지만 실제 Linux 컨테이너는 Docker Desktop 내부의 Linux 환경에서 실행되는 구조임.

### 5-4. 이미지와 컨테이너의 차이

hello-world 실행 과정에서 이미지 다운로드와 컨테이너 실행이 구분되어 이루어지는 것을 확인함.

이미지는 컨테이너를 생성하기 위해 필요한 프로그램과 파일 등이 포함된 기반이며, 컨테이너는 해당 이미지를 바탕으로 생성된 실행 단위임.

동일한 이미지로 여러 개의 컨테이너를 생성할 수 있음.

--rm 옵션은 컨테이너 실행이 종료되면 해당 컨테이너를 삭제하지만 기반 이미지까지 삭제하는 것은 아님.

이미지는 남아 있기 때문에 이후 컨테이너를 생성할 때 재사용할 수 있음.

### 5-5. 실행 상태를 확인하는 명령어의 차이

| 명령어 | 확인할 수 있는 내용 |
|---|---|
| docker -v | Docker Client 설치 및 버전 |
| docker version | Client 및 Server 연결 상태와 버전 |
| ps aux | 현재 운영체제에서 실행 중인 프로세스 |
| docker run --rm hello-world | 실제 이미지 다운로드 및 컨테이너 실행 여부 |

하나의 명령어만으로 전체 실행 환경이 정상이라고 판단하기보다는 설치 상태, 연결 상태, 실제 실행 여부를 순서대로 확인하는 것이 중요함을 학습함.
