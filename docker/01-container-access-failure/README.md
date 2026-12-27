# Docker Port Mapping을 통한 컨테이너 접속 검증

## 1. 학습 목적

Docker 컨테이너 내부에서 실행 중인 웹 서버에 호스트에서 접근하기 위해 어떤 설정이 필요한지 확인함.

Port Mapping 설정 유무에 따른 접속 결과를 비교하고, 호스트와 컨테이너의 네트워크 환경 차이를 학습함.

## 2. 실습 환경

| 항목 | 환경 |
|---|---|
| Host OS | macOS |
| Docker 환경 | Docker Desktop |
| Image | nginx:latest |
| Container | nginx-lab |
| Host Port | 8080 |
| Container Port | 80 |

## 3. 실습 과정

### 3-1. Nginx 컨테이너 실행

```bash
docker run -d --name nginx-lab nginx:latest
docker ps
```

![Nginx 컨테이너 실행](./images/01-container-running.png)

Port Mapping을 설정하지 않은 상태로 Nginx 컨테이너를 생성하고 실행함.

docker ps 명령어를 통해 컨테이너가 정상적으로 실행 중인 것을 확인함.

#### 명령어 해석

- run: 이미지를 기반으로 컨테이너를 생성하고 실행
- -d: Detached, 백그라운드 실행
- --name: 생성할 컨테이너 이름 지정
- nginx:latest: 사용할 이미지 이름 및 태그
- ps: 실행 중인 컨테이너 목록 조회

### 3-2. 호스트에서 접속 확인

```bash
curl -i http://localhost:80
```

![호스트 접속 실패](./images/02-host-access-failed.png)

macOS 터미널에서 localhost의 80번 포트로 HTTP 요청을 보냈으나 접속하지 못함.

Nginx가 macOS에서 직접 실행되고 있는 것이 아니라 컨테이너 내부에서 실행되고 있기 때문임.

컨테이너가 정상적으로 실행 중이라는 것과 호스트에서 해당 서비스에 접근할 수 있다는 것은 서로 다른 상태임을 확인함.

### 3-3. 컨테이너 내부에서 접속 확인

```bash
docker exec nginx-lab curl -i http://localhost:80
```

![컨테이너 내부 접속 성공](./images/03-container-access-success.png)

docker exec 명령어를 통해 nginx-lab 컨테이너 내부에서 HTTP 요청을 실행함.

호스트에서 실행한 curl 명령어와 동일하게 localhost의 80번 포트로 요청했으나 이번에는 정상적으로 응답을 받음.

이를 통해 Nginx 자체의 실행에는 문제가 없으며, 호스트와 컨테이너의 네트워크 환경이 서로 다르다는 것을 확인함.

#### 명령어 해석

- exec: Execute, 실행 중인 컨테이너 내부에서 명령어 실행
- nginx-lab: 명령어를 실행할 대상 컨테이너
- curl: 서버에 요청하여 데이터를 주고받는 명령줄 도구
- -i: Include, HTTP 응답 헤더를 함께 출력

### 3-4. 기존 컨테이너 종료 및 삭제

```bash
docker stop nginx-lab
docker rm nginx-lab
```

![기존 컨테이너 삭제](./images/04-1-existing-container-removed.png)

기존 컨테이너에는 Port Mapping이 설정되어 있지 않아 포트 설정을 포함한 새로운 컨테이너를 생성하기 위해 기존 컨테이너를 종료하고 삭제함.

- stop: 실행 중인 컨테이너 종료
- rm: Remove, 컨테이너 삭제

컨테이너를 삭제하더라도 해당 컨테이너를 생성할 때 사용한 Nginx 이미지는 유지됨.

### 3-5. Port Mapping 설정 후 컨테이너 재생성

```bash
docker run -d --name nginx-lab -p 8080:80 nginx:latest
docker ps
```

![Port Mapping 설정](./images/04-2-port-mapping-configured.png)

-p 옵션을 사용하여 macOS 호스트의 8080번 포트와 컨테이너의 80번 포트를 연결함.

#### Port Mapping 옵션

```text
-p HOST_PORT:CONTAINER_PORT
```

- -p: Publish, 컨테이너 포트를 호스트에 공개
- 8080: 호스트에서 요청을 받을 포트
- 80: 컨테이너 내부에서 Nginx가 요청을 받을 포트

docker ps 명령어를 통해 이전에는 80/tcp만 표시되었으나, Port Mapping 설정 후에는 8080->80/tcp 형태의 포트 연결 정보가 표시되는 것을 확인함.

### 3-6. 호스트에서 정상 접속 확인

```bash
curl -i http://localhost:8080
```

![호스트 접속 성공](./images/05-host-access-success.png)

macOS 호스트의 8080번 포트로 HTTP 요청을 보낸 결과 정상적으로 응답을 받음.

호스트의 8080번 포트로 들어온 요청이 컨테이너의 80번 포트로 전달되어 Nginx에 접근할 수 있음을 확인함.

### 3-7. 실습 환경 정리

```bash
docker stop nginx-lab
docker rm nginx-lab
```

실습 완료 후 불필요한 컨테이너가 계속 실행되지 않도록 종료 및 삭제함.

이후 실습에서 재사용할 수 있도록 Nginx 이미지는 유지함.

## 4. 실습 결과

| Port Mapping | 접속 환경 | 요청 주소 | 결과 |
|---|---|---|---|
| 미설정 | macOS 호스트 | localhost:80 | 실패 |
| 미설정 | Nginx 컨테이너 내부 | localhost:80 | 성공 |
| 설정 | macOS 호스트 | localhost:8080 | 성공 |

Port Mapping 설정을 통해 호스트에서 컨테이너 내부의 웹 서버로 접근할 수 있음을 확인함.

## 5. 학습한 내용

### 5-1. 실행 환경에 따른 localhost의 차이

처음에는 macOS 터미널에서 localhost의 80번 포트로 요청하였으나 접근할 수 없었음.

Nginx가 macOS에서 직접 실행되고 있는 것이 아니라 컨테이너 내부에서 실행되기 때문임.

localhost는 요청을 실행하는 네트워크 환경 자기 자신을 의미함.

따라서 동일한 localhost:80으로 요청하더라도 어디에서 curl을 실행하느냐에 따라 접속 대상이 달라짐.

| curl 실행 위치 | localhost가 가리키는 대상 |
|---|---|
| macOS 터미널 | macOS 호스트 자신 |
| nginx-lab 컨테이너 내부 | 해당 컨테이너 자신 |
| 다른 컨테이너 내부 | 해당 컨테이너 자신 |

### 5-2. docker exec의 실행 위치

```bash
curl -i http://localhost:80
```

위 명령어는 macOS 터미널에서 실행되므로 macOS에 설치된 curl을 사용하여 요청함.

```bash
docker exec nginx-lab curl -i http://localhost:80
```

위 명령어도 macOS 터미널에서 입력하지만 실제 curl 프로그램은 nginx-lab 컨테이너 내부에서 실행됨.

명령어를 입력하는 위치와 실제 명령어가 실행되는 환경이 다를 수 있음을 학습함.

### 5-3. Network Namespace

컨테이너는 기본적으로 분리된 네트워크 환경을 가짐.

Linux에서는 Network Namespace를 통해 프로세스들의 네트워크 환경을 분리할 수 있음.

분리된 환경에서는 각자의 IP 주소, 네트워크 인터페이스 및 포트 공간을 사용할 수 있기 때문에 서로 다른 컨테이너에서 동일한 80번 포트를 사용하더라도 충돌하지 않음.

다만 여러 컨테이너의 포트를 동일한 호스트 IP 및 포트로 공개하는 경우 포트 충돌이 발생할 수 있음.

### 5-4. Port Mapping의 필요성

컨테이너 내부에서 웹 서버가 정상적으로 실행 중이더라도 호스트에서 해당 서비스에 접근하기 위한 설정이 필요함.

이번 실습에서는 호스트의 8080번 포트를 컨테이너의 80번 포트와 연결하여 접근 가능하도록 구성함.

```text
macOS Host
    |
    | HTTP Request
    v
localhost:8080
    |
    | Port Mapping
    v
nginx-lab Container
    |
    v
Nginx:80
```

8080번과 80번 포트는 서로 동일한 번호일 필요가 없으며, 호스트와 컨테이너에서 각각 사용할 포트를 지정할 수 있음.

### 5-5. docker ps의 PORTS 항목

| 출력 형태 | 의미 |
|---|---|
| 80/tcp | 컨테이너의 80번 TCP 포트가 이미지 등에 선언되어 있으나 호스트 포트에는 연결되지 않은 상태 |
| 0.0.0.0:8080->80/tcp | 호스트의 모든 IPv4 인터페이스에서 8080번 포트로 들어온 요청을 컨테이너의 80번 포트로 전달 |
| 127.0.0.1:8080->80/tcp | 호스트 자신에서 접근하는 요청만 받을 수 있도록 루프백 주소에 포트를 공개 |

80/tcp가 표시된다는 것만으로 호스트에서 해당 포트에 접근할 수 있거나 실제 애플리케이션이 정상적으로 요청을 처리하고 있다고 판단할 수 없음.

실제 접속 가능 여부는 curl 등을 통해 별도로 검증해야 함.

### 5-6. 컨테이너와 이미지의 삭제 범위

기존 컨테이너를 삭제한 뒤 Nginx 이미지를 사용하여 새로운 컨테이너를 생성하였음.

컨테이너를 삭제해도 해당 컨테이너의 기반이 되는 이미지는 삭제되지 않음.

따라서 동일한 이미지를 사용하여 기존 컨테이너와 다른 이름, 포트 및 실행 설정을 가진 새로운 컨테이너를 생성할 수 있음.
