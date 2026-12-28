# Nginx 설정 오류로 인한 컨테이너 종료 및 복구

## 1. 실습 개요

Nginx 컨테이너를 실행할 때 잘못된 설정 파일을 적용하여
컨테이너가 비정상적으로 종료되는 상황을 재현하였다.

컨테이너의 실행 상태와 로그를 확인하여 종료 원인을 파악하고,
설정 파일을 수정한 뒤 기존 컨테이너를 다시 실행하여 정상 동작을 확인하였다.

단순히 컨테이너를 재생성하는 것이 아니라 종료 원인을 확인하고
기존 컨테이너를 복구하는 것을 목적으로 진행하였다.

## 2. 실습 환경

- OS: macOS (ARM64)
- Docker Desktop
- Image: nginx:latest
- Container: nginx-exit-lab
- Host Port: 8080
- Container Port: 80
- 설정 파일 연결 방식: Bind Mount

### 디렉토리 구조

```text
02-container-exit/
├── README.md
├── config/
│   └── default.conf
└── images/
    ├── 01-nginx-config.webp
    ├── 02-container-startup-failed.webp
    ├── 03-container-error-logs.webp
    ├── 04-container-exit-analysis.webp
    ├── 05-nginx-config-fixed.webp
    └── 06-container-running-success.webp
```

## 3. 장애 상황 재현

### 3.1 Nginx 설정 파일 작성

실행 위치: cloud-troubleshooting-lab/docker

```bash
vi 02-container-exit/config/default.conf
```

Nginx 컨테이너에서 사용할 설정 파일을 작성하였다.

```nginx
server {
    listen 80;
    server_name localhost;

    location / {
        return 200 "Nginx is running\n"
    }
}
```

![Nginx 설정 파일](images/01-nginx-config.webp)

컨테이너 내부의 80번 포트로 요청을 받으며,
루트 경로(/)로 접근하면 HTTP 200 상태 코드와
문자열을 반환하도록 설정하였다.

장애 상황을 재현하기 위해 return 구문의 마지막
세미콜론(;)을 의도적으로 누락하였다.

### 3.2 설정 파일을 적용하여 컨테이너 실행

```bash
docker run -d --name nginx-exit-lab \
  -p 127.0.0.1:8080:80 \
  -v "$(pwd)/02-container-exit/config/default.conf:/etc/nginx/conf.d/default.conf:ro" \
  nginx:latest
```

#### 명령어 및 옵션

| 옵션 | 의미 |
| --- | --- |
| -d | 컨테이너를 백그라운드에서 실행 |
| --name | 컨테이너 이름 지정 |
| -p | 호스트와 컨테이너의 포트 연결 |
| -v | 호스트 파일 또는 저장 공간을 컨테이너에 마운트 |
| $(pwd) | 현재 작업 디렉토리의 절대 경로 사용 |
| ro | 읽기 전용(Read Only)으로 마운트 |
| nginx:latest | 컨테이너 생성에 사용할 이미지 |

이번 명령어는 현재 디렉토리를 기준으로 설정 파일의
경로를 지정하므로 실행 위치가 중요하다.

### Bind Mount

호스트에서 작성한 설정 파일을 컨테이너 내부의
Nginx 설정 파일 경로에 연결하였다.

```text
macOS Host
02-container-exit/config/default.conf
                |
                | Bind Mount
                v
Container
/etc/nginx/conf.d/default.conf
```

이미지를 직접 수정하거나 파일을 복사하는 것이 아니라,
호스트에 존재하는 파일을 컨테이너에서 사용할 수 있도록
연결하는 방식이다.

ro 옵션을 사용했기 때문에 컨테이너에서는 해당 파일을
읽을 수 있지만 수정할 수는 없다.

호스트에서는 기존과 동일하게 파일을 수정할 수 있다.

## 4. 장애 증상 확인

```bash
docker ps
docker ps -a
```

![컨테이너 실행 실패](images/02-container-startup-failed.webp)

이미지 다운로드와 컨테이너 생성은 정상적으로 진행되었으나,
docker ps 명령어에서 실행 중인 컨테이너가 확인되지 않았다.

docker ps -a 명령어를 통해 종료된 컨테이너까지 조회한 결과,
다음 상태를 확인하였다.

```text
Container ID: 3a46575aea33
Container Name: nginx-exit-lab
Status: Exited (1)
```

| 명령어 | 조회 대상 |
| --- | --- |
| docker ps | 현재 실행 중인 컨테이너 |
| docker ps -a | 종료된 컨테이너를 포함한 전체 컨테이너 |

컨테이너가 생성된 직후 종료되었으며,
종료 코드가 1인 것으로 보아 실행 과정에서
오류가 발생한 것으로 판단하였다.

일반적으로 종료 코드 0은 정상 종료를 의미하고,
0이 아닌 종료 코드는 오류 또는 비정상적인 종료를 나타낸다.

다만 종료 코드만으로는 구체적인 원인을 알 수 없으므로
컨테이너 로그를 추가로 확인하였다.

## 5. 장애 원인 분석

### 5.1 컨테이너 로그 확인

```bash
docker logs nginx-exit-lab
```

![컨테이너 오류 로그](images/03-container-error-logs.webp)

컨테이너가 종료된 상태이므로 docker exec를 통해
내부에서 명령어를 실행할 수 없었다.

docker logs는 종료된 컨테이너에서도 기록된 로그를
확인할 수 있으므로 해당 명령어를 사용하였다.

로그에서 다음 두 가지 메시지를 확인하였다.

#### 읽기 전용 파일 관련 메시지

```text
can not modify /etc/nginx/conf.d/default.conf
(read-only file system?)
```

컨테이너 생성 시 설정 파일을 ro 옵션으로 연결했기 때문에
초기화 스크립트에서 해당 파일을 수정하지 못한 것으로 확인하였다.

이후 다음 메시지가 출력되었다.

```text
Configuration complete; ready for start up
```

초기화 과정이 계속 진행되었으므로 읽기 전용 파일 관련
메시지는 이번 컨테이너 종료의 직접적인 원인이 아니었다.

#### Nginx 설정 오류

```text
nginx: [emerg] unexpected "}" in
/etc/nginx/conf.d/default.conf:7
```

default.conf 파일의 7번째 줄에서 예상하지 못한
닫는 중괄호(})가 발견되었다는 오류이다.

설정 파일을 확인한 결과, 중괄호 자체가 잘못된 것이 아니라
이전 return 구문의 마지막 세미콜론이 누락되어 있었다.

Nginx가 설정 파일을 정상적으로 읽지 못하면서
실행에 실패한 것이 이번 장애의 원인이었다.

### 5.2 컨테이너 상세 정보 확인

로그에서 확인한 오류와 함께 컨테이너의 실행 명령 및
종료 상태를 확인하기 위해 docker inspect를 사용하였다.

```bash
docker inspect --format 'Entrypoint: {{.Config.Entrypoint}}
CMD: {{.Config.Cmd}}
Status: {{.State.Status}}
ExitCode: {{.State.ExitCode}}' nginx-exit-lab
```

![컨테이너 종료 상태 분석](images/04-container-exit-analysis.webp)

실행 결과:

```text
Entrypoint: [/docker-entrypoint.sh]
CMD: [nginx -g daemon off;]
Status: exited
ExitCode: 1
```

docker inspect는 컨테이너의 상세 설정 및 상태 정보를
JSON 형식으로 조회하는 명령어이다.

--format 옵션을 사용하면 전체 정보 중 필요한 항목만
선택하여 출력할 수 있다.

| 조회 항목 | 의미 |
| --- | --- |
| Config.Entrypoint | 컨테이너 시작 시 실행할 기본 프로그램 |
| Config.Cmd | 기본 실행 명령 또는 인자 |
| State.Status | 현재 컨테이너 상태 |
| State.ExitCode | 종료 코드 |

### ENTRYPOINT와 CMD

이번 Nginx 컨테이너의 실행 정보를 확인한 결과,
ENTRYPOINT와 CMD가 각각 지정되어 있었다.

ENTRYPOINT:

```text
/docker-entrypoint.sh
```

CMD:

```text
nginx -g daemon off;
```

ENTRYPOINT는 컨테이너 시작 시 실행할 기본 프로그램이며,
CMD는 해당 프로그램에 전달할 기본 명령 또는 인자를
지정하는 데 사용된다.

이번 컨테이너에서는 초기화 스크립트가 실행된 후
Nginx가 실행되는 구조이다.

daemon off 설정은 Nginx가 백그라운드로 분리되지 않고
포그라운드에서 실행되도록 하는 설정이다.

컨테이너는 메인 프로세스의 실행 상태와 연결되어 있으므로
메인 프로세스가 종료되면 컨테이너도 종료된다.

### 5.3 장애 발생 흐름

```text
docker run
    |
    v
컨테이너 생성
    |
    v
ENTRYPOINT 초기화 스크립트 실행
    |
    v
Nginx 실행 및 설정 파일 확인
    |
    v
default.conf 문법 오류 발생
    |
    v
Nginx 프로세스 종료
    |
    v
컨테이너 종료 (Exited 1)
```

## 6. 장애 해결

### 6.1 설정 파일 수정

호스트에서 작성했던 설정 파일을 수정하였다.

```bash
vi 02-container-exit/config/default.conf
```

수정 전:

```nginx
return 200 "Nginx is running\n"
```

수정 후:

```nginx
return 200 "Nginx is running\n";
```

최종 설정 파일:

```nginx
server {
    listen 80;
    server_name localhost;

    location / {
        return 200 "Nginx is running\n";
    }
}
```

![Nginx 설정 파일 수정](images/05-nginx-config-fixed.webp)

Bind Mount를 사용하여 호스트의 설정 파일을 연결했기 때문에
컨테이너 내부에 직접 접근하거나 이미지를 다시 빌드할
필요 없이 호스트에서 파일을 수정하였다.

### 6.2 기존 컨테이너 재실행

```bash
docker start nginx-exit-lab
docker ps
```

기존 컨테이너를 삭제하지 않고 docker start 명령어를
사용하여 다시 실행하였다.

docker run은 새로운 컨테이너를 생성하고 실행하는 명령어이며,
docker start는 이미 생성된 컨테이너를 다시 실행하는 명령어이다.

기존 컨테이너에 설정되어 있던 Port Mapping과 Bind Mount가
유지되므로 해당 옵션을 다시 지정할 필요가 없었다.

## 7. 정상 동작 검증

```bash
curl -i http://localhost:8080
```

![컨테이너 정상 실행 및 HTTP 응답](images/06-container-running-success.webp)

실행 결과:

```text
HTTP/1.1 200 OK
Server: nginx/1.31.11

Nginx is running
```

docker ps를 통해 컨테이너가 Up 상태인 것을 확인하였으며,
curl 명령어를 통해 실제 HTTP 요청에 정상적으로
응답하는 것까지 확인하였다.

또한 장애 발생 전후의 컨테이너 ID가 동일한 것을 확인하였다.

| 확인 항목 | 장애 발생 시 | 복구 후 |
| --- | --- | --- |
| Container ID | 3a46575aea33 | 3a46575aea33 |
| 컨테이너 상태 | Exited (1) | Up |
| Nginx 실행 | 실패 | 정상 |
| HTTP 응답 | 미확인 | 200 OK |

이미지를 다시 빌드하거나 컨테이너를 재생성하지 않고
설정 파일 수정만으로 기존 컨테이너를 복구하였다.

## 8. 추가 학습 및 복습

### 8.1 Nginx 설정 파일의 위치

Ubuntu에서 Nginx를 직접 설치했을 때와
공식 Nginx Docker 이미지를 사용할 때의 기본 설정 파일
위치에 차이가 있다는 것을 확인하였다.

| 구분 | Ubuntu 패키지 설치 | Nginx Docker 이미지 |
| --- | --- | --- |
| 전체 설정 | /etc/nginx/nginx.conf | /etc/nginx/nginx.conf |
| 웹사이트 설정 | /etc/nginx/sites-available/default | /etc/nginx/conf.d/default.conf |
| 기본 웹 파일 | /var/www/html/ | /usr/share/nginx/html/ |

nginx.conf는 Nginx의 전체 설정을 관리하는 파일이며,
include 설정을 통해 다른 설정 파일을 불러올 수 있다.

이번 실습에서는 컨테이너의 default.conf를 사용하였다.

설정 파일의 위치와 관리 방식에는 차이가 있지만
Nginx의 기본 설정 문법은 동일하다.

### 8.2 Docker 로그의 생성과 수집

기존에는 로그를 단순히 오류 메시지로 이해하고 있었으나,
로그는 프로그램이 실행되면서 남기는 기록이라는 점을
추가로 학습하였다.

Docker가 직접 애플리케이션의 오류 원인을 분석하여
로그 메시지를 생성하는 것은 아니다.

일반적인 Docker 로깅 환경에서는 프로그램이 표준 출력과
표준 오류로 출력한 내용을 Docker가 수집한다.

```text
Application
    |
    +-- STDOUT (표준 출력)
    |
    +-- STDERR (표준 오류)
              |
              v
    Docker Logging Driver
              |
              v
         docker logs
```

프로그램 개발자가 어떤 정보를 출력할지 결정할 수 있으며,
Nginx처럼 이미 개발된 프로그램도 제공하는 설정을 통해
로그의 형식이나 출력 수준을 변경할 수 있다.

Nginx의 대표적인 로그는 다음과 같다.

| 로그 | 기록 내용 |
| --- | --- |
| Access Log | 요청 경로, 클라이언트 IP, HTTP 상태 코드 등 |
| Error Log | 설정 오류, 연결 실패, 실행 오류 등 |

추가로 로그 조회에 사용할 수 있는 옵션을 정리하였다.

```bash
docker logs -f nginx-exit-lab
docker logs --tail 20 nginx-exit-lab
docker logs -t nginx-exit-lab
docker logs --since 10m nginx-exit-lab
```

| 옵션 | 의미 |
| --- | --- |
| -f | 새로 발생하는 로그를 계속 출력 |
| --tail 20 | 마지막 20줄 조회 |
| -t | Docker 로그 기록 시간 포함 |
| --since 10m | 최근 10분간의 로그 조회 |

위 옵션들은 추가 학습을 위해 정리한 것으로,
이번 장애 분석에서는 기본 docker logs 명령어를 사용하였다.

### 8.3 Port Mapping 설정이 유지되는 이유

컨테이너를 다시 실행할 때 별도의 포트 매핑을 지정하지
않았음에도 localhost:8080으로 접근할 수 있었다.

최초 컨테이너 생성 시 다음 옵션을 사용했기 때문이다.

```bash
-p 127.0.0.1:8080:80
```

```text
macOS Host
127.0.0.1:8080
        |
        | Port Mapping
        v
Nginx Container
Port 80
```

Port Mapping은 컨테이너 생성 시 지정하는 설정으로,
컨테이너를 중지하거나 다시 실행하더라도 유지된다.

| 명령어 | 동작 |
| --- | --- |
| docker run | 새로운 컨테이너 생성 및 실행 |
| docker stop | 실행 중인 컨테이너 중지 |
| docker start | 기존 컨테이너 실행 |
| docker rm | 컨테이너 삭제 |

기존 컨테이너의 Port Mapping을 변경하려면 일반적으로
컨테이너를 중지하고 삭제한 뒤 새로운 설정으로 생성해야 한다.

단, 컨테이너 삭제 전에는 내부에 보존해야 할 데이터가
있는지 확인해야 한다.

### 8.4 호스트와 컨테이너의 포트 충돌

기본적인 Docker 네트워크 환경에서는 호스트와 컨테이너가
서로 독립적인 네트워크 공간을 사용한다.

따라서 호스트에서 80번 포트를 사용하고 있더라도
포트 매핑을 지정하지 않은 Nginx 컨테이너는 내부의
80번 포트를 사용할 수 있다.

| 상황 | 예상 결과 |
| --- | --- |
| 호스트 80 사용 중, 포트 매핑 없음 | 정상 실행 가능 |
| 호스트 80 사용 중, -p 80:80 | 호스트 포트 충돌 가능 |
| 호스트 80 사용 중, -p 8080:80 | 8080이 비어 있다면 정상 실행 가능 |
| 서로 다른 컨테이너에서 내부 80 사용 | 정상 실행 가능 |

호스트 포트 충돌과 애플리케이션 설정 오류는 서로 다른
원인으로 컨테이너 실행에 영향을 줄 수 있다.

포트 충돌 상황은 이번 실습에서 직접 재현하지 않았으며,
Port Mapping 관련 추가 학습 내용으로 정리하였다.

### 8.5 설정 파일 사전 검증

이번 실습에서는 컨테이너 실행 후 발생한 오류를 분석했지만,
Nginx에는 실행 전에 설정 파일의 문법을 확인할 수 있는
nginx -t 명령어가 존재한다.

운영 환경에서는 설정 변경 후 문법을 먼저 검증하면
잘못된 설정으로 인한 서비스 실행 실패를 예방할 수 있다.

이번 실습에서는 해당 명령어를 직접 사용하지 않았으므로
향후 설정 변경 및 장애 예방 실습에서 활용할 예정이다.

## 9. 실습을 통해 배운 점

- 컨테이너 생성 성공이 애플리케이션의 정상 실행을
  보장하는 것은 아니다.
- docker ps와 docker ps -a를 통해 실행 상태와
  종료 상태를 구분할 수 있다.
- 종료 코드만으로는 구체적인 장애 원인을 알 수 없으며
  로그를 함께 확인해야 한다.
- 로그에 출력된 모든 메시지가 직접적인 장애 원인은 아니다.
- Bind Mount를 활용하면 호스트에서 설정 파일을
  수정하여 컨테이너에 적용할 수 있다.
- 컨테이너의 메인 프로세스가 종료되면 컨테이너도 종료된다.
- docker start를 사용하면 기존 컨테이너 설정을
  유지하면서 다시 실행할 수 있다.
- 컨테이너의 Up 상태뿐만 아니라 실제 HTTP 응답까지
  확인해야 서비스의 정상 동작 여부를 판단할 수 있다.
