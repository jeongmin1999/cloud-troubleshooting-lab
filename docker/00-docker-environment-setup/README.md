# Docker 실행 환경 점검 및 동작 원리 학습

## 1. 학습 배경

AWS Cloud School 교육 과정에서는 지급받은 Windows 환경에서 Docker 실습을 진행하였음.

이후 개인 macOS 환경에서 Docker 실습을 재개하기 위해 기존에 설치되어 있던 Docker의 실행 환경을 점검함.

환경 점검 과정에서 Docker Daemon 연결 오류를 확인하였으며, 이를 해결하면서 Docker Client와 Daemon의 역할 및 macOS에서 Docker가 실행되는 구조를 학습함.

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

![Docker 연결 상태 확인](./images/01-daemon-connection-failed.png)

Docker Client가 정상적으로 설치되어 있는 것을 확인함.

다만 docker version 명령어 실행 시 Client 정보는 출력되었으나 Docker Daemon에 연결하지 못하여 Server 정보가 출력되지 않음.

Docker CLI의 설치 여부와 Docker Engine의 실행 상태는 별도로 확인해야 함을 알게 됨.

### 3-2. Docker 관련 프로세스 확인

Docker Daemon의 연결 오류가 발생한 원인을 확인하기 위해 macOS에서 실행 중인 Docker 관련 프로세스를 조회함.

```bash
ps aux | grep -i docker
```

![Docker 프로세스 확인](./images/02-docker-process-check.png)

#### 명령어 및 옵션 해석

| 명령어 및 옵션 | 의미 |
|---|---|
| ps | Process Status, 프로세스 상태 조회 |
| a | 다른 사용자의 터미널 프로세스도 포함 |
| u | User-oriented, 사용자 중심의 상세 출력 형식 |
| x | 터미널에 연결되지 않은 프로세스도 포함 |
| \| | Pipe, 앞 명령어의 출력을 다음 명령어의 입력으로 전달 |
| grep | 특정 패턴과 일치하는 행 검색 |
| -i | Ignore Case, 대소문자 구분 없이 검색 |
| docker | 검색 대상 문자열 |

Daemon은 일반적으로 터미널에 연결되지 않은 백그라운드 프로세스이므로 x 옵션을 사용하여 조회 대상에 포함함.

ps aux를 통해 조회한 프로세스 정보 중 docker라는 문자열을 포함하는 행만 필터링함.

해당 명령어는 현재 작업 디렉토리와 관계없이 macOS에서 실행 중인 프로세스를 조회하며, 프로세스 상태나 설정을 변경하지 않음.

#### 조회 결과

- grep -i docker
- com.docker.vmnetd

grep 프로세스는 검색 명령어 자체가 검색 조건에 포함되어 출력된 것임.

com.docker.vmnetd는 관리자 권한이 필요한 일부 작업을 지원하는 Docker Desktop의 보조 프로세스임.

보조 프로세스는 확인되었으나 Docker Desktop의 주요 백엔드 프로세스는 확인되지 않아 Docker Desktop이 실행되지 않은 상태일 가능성이 높다고 판단함.

### 3-3. Docker Desktop 실행 및 연결 상태 재확인

```bash
open -a Docker
docker version
```

![Docker Desktop 실행 및 연결 확인](./images/03-daemon-connection-success.png)

open 명령어를 사용하여 터미널에서 Docker Desktop을 실행함.

- open: macOS에서 파일이나 애플리케이션을 여는 명령어
- -a: Application, 사용할 애플리케이션 지정
- Docker: 실행할 애플리케이션 이름

Docker Desktop 실행 이후 Client와 Server의 정보가 모두 정상적으로 출력되는 것을 확인함.

Docker Desktop이 실행되지 않은 상태에서는 Docker CLI가 설치되어 있더라도 Docker Engine에 연결할 수 없음을 확인함.

### 3-4. 컨테이너 실행 검증

Docker Engine과의 연결뿐만 아니라 이미지 다운로드 및 실제 컨테이너 실행이 가능한지 확인함.

```bash
docker run --rm hello-world
```

![컨테이너 실행 확인](./images/04-container-run-success.png)

#### 명령어 해석

- run: 이미지를 기반으로 새로운 컨테이너를 생성하고 실행
- --rm: Remove, 컨테이너 종료 시 자동 삭제
- hello-world: Docker 동작 여부를 확인하기 위한 테스트 이미지

로컬 Docker 환경에 hello-world 이미지가 존재하지 않아 Docker Hub에서 이미지를 다운로드한 후 컨테이너를 생성하고 실행함.

Hello from Docker! 메시지가 정상적으로 출력되는 것을 확인함.

--rm 옵션을 사용하였으므로 컨테이너는 종료 후 자동 삭제되며, 다운로드한 이미지는 로컬 Docker 환경에 유지됨.

## 4. 환경 점검 결과

- Docker CLI 설치 확인
- Docker Client와 Daemon 간 연결 확인
- Docker Hub 접근 및 이미지 다운로드 확인
- 컨테이너 생성 및 실행 확인
- Docker 실습 환경 준비 완료

## 5. 학습한 내용

### 5-1. Docker Client와 Docker Daemon

Docker Client는 사용자가 입력한 명령어를 Docker Daemon에 전달하는 프로그램임.

Docker Daemon(dockerd)은 Client의 요청을 받아 이미지, 컨테이너, 네트워크, 볼륨 등의 리소스를 관리하는 백그라운드 프로세스임.

Docker Client가 정상적으로 설치되어 있어도 Docker Daemon과 연결되지 않으면 컨테이너를 생성하거나 실행할 수 없음.

### 5-2. Docker Socket

Docker Client와 Daemon은 Docker API를 통해 통신함.

이번 환경에서는 다음 Unix Domain Socket을 통해 Docker Desktop의 Engine에 접근함.

```text
~/.docker/run/docker.sock
```

Socket은 프로세스 간 통신에 사용되는 접점이며, Unix Domain Socket은 동일한 호스트 내부의 프로세스 간 통신에 사용됨.

Docker Desktop 환경에서는 macOS 측 Socket을 통해 내부 Linux VM에서 실행 중인 Docker Engine으로 요청이 전달됨.

Socket 연결 오류가 발생하더라도 Socket 파일 자체에 문제가 있다고 단정할 수 없으며, 연결 대상 프로세스의 실행 상태 및 연결 대상 설정을 함께 확인해야 함.

### 5-3. macOS에서 Docker가 실행되는 구조

docker version 명령어의 출력 결과에서 Client와 Server의 운영체제가 서로 다른 것을 확인함.

| 구분 | OS/Architecture |
|---|---|
| Client | darwin/arm64 |
| Server | linux/arm64 |

컨테이너는 실행 환경의 운영체제 커널을 공유하는 방식으로 동작함.

macOS는 Linux 커널을 사용하지 않기 때문에 Linux 컨테이너를 실행하기 위해 Docker Desktop 내부에 Linux VM을 구성함.

따라서 macOS 터미널에서 Docker 명령어를 실행하더라도 실제 Linux 컨테이너는 Docker Desktop 내부 Linux VM에서 실행됨.

```text
macOS Terminal (zsh)
        |
        v
Docker Client
        |
        | Docker API / Socket
        v
Docker Desktop
        |
        v
Linux VM
        |
        v
Docker Daemon
        |
        v
Container
```

### 5-4. Docker Context

docker version 출력 결과에서 다음 Context를 확인함.

```text
Context: desktop-linux
```

Docker Context는 Docker CLI가 연결할 Docker 환경에 대한 설정임.

Docker CLI는 반드시 로컬 Engine에만 연결되는 것이 아니라 Context 설정에 따라 다른 Docker Engine에도 연결할 수 있음.

따라서 연결 오류 발생 시 Docker Engine의 실행 상태와 함께 현재 Context 및 연결 대상도 확인할 필요가 있음.

### 5-5. Docker 관련 조회 명령어의 차이

| 명령어 | 조회 대상 |
|---|---|
| docker -v | Docker Client 버전 |
| docker version | Docker Client 및 Server 버전 |
| docker info | Docker 실행 환경 및 상세 정보 |
| ps aux | 운영체제에서 실행 중인 프로세스 |

Docker CLI의 설치 여부, Daemon과의 연결 상태, 실제 컨테이너 실행 여부는 각각 다른 확인 과정임을 학습함.

### 5-6. 컨테이너와 이미지의 생명주기

이미지는 컨테이너를 생성하기 위한 기반이며, 컨테이너는 해당 이미지로부터 생성된 실행 단위임.

컨테이너를 종료하거나 삭제하더라도 기반 이미지가 함께 삭제되는 것은 아님.

docker run --rm 명령어를 사용하면 컨테이너 종료 후 컨테이너는 자동 삭제되지만, 이미지는 유지되어 이후 새로운 컨테이너 생성에 재사용할 수 있음.


