# Docker 컨테이너 데이터 유실 및 영속성 확보

## 1. 실습 개요

Docker 컨테이너 내부에 저장된 데이터가 컨테이너 삭제 및
재생성 과정에서 유실되는 상황을 재현

컨테이너의 중지와 삭제에 따른 데이터 유지 여부를 비교하고,
Named Volume을 사용하여 컨테이너가 재생성되더라도
기존 데이터를 사용할 수 있도록 구성하였다.

이번 실습에서는 Docker의 데이터 저장 방식과
컨테이너 및 Volume의 생명주기를 이해하는 것이 목표

## 2. 실습 환경

| 항목 | 환경 |
| --- | --- |
| Host OS | macOS (ARM64) |
| Docker 환경 | Docker Desktop |
| Container Image | ubuntu:latest |
| Container Name | data-loss-lab |
| Volume Name | lab-data |
| Volume Driver | local |
| Mount Path | /data |

### 디렉토리 구조

```text
04-container-data-loss/
├── README.md
└── images/
    ├── 01-container-data-created.png
    ├── 02-data-retained-after-restart.png
    ├── 03-data-lost-after-recreation.png
    ├── 04-mount-configuration-check.png
    ├── 05-named-volume-created.png
    ├── 06-volume-mounted-data-created.png
    └── 07-data-persisted-after-recreation.png
```

## 3. 실습 환경 구성

### 3-1. Ubuntu 컨테이너 생성

```bash
docker run -dit --name data-loss-lab ubuntu:latest bash
```

이번 실습에서는 웹 서버와 같은 별도의 애플리케이션이
필요하지 않으므로 Ubuntu 이미지를 사용하였다.

파일 생성과 데이터 저장 방식에 집중하기 위해
Bash 셸을 컨테이너의 메인 프로세스로 실행하였다.

| 명령어 및 옵션 | 의미 및 사용 이유 |
| --- | --- |
| run | 새로운 컨테이너 생성 및 실행 |
| -d | Detach, 백그라운드에서 실행 |
| -i | Interactive, 표준 입력을 열린 상태로 유지 |
| -t | TTY, 가상 터미널 할당 |
| --name | 컨테이너 이름 지정 |
| ubuntu:latest | 사용할 Ubuntu 이미지 |
| bash | 컨테이너 시작 시 실행할 명령어 |

-d 옵션을 통해 호스트 터미널을 계속 사용할 수 있도록 하였고,
-it 옵션을 통해 Bash 셸이 실행 상태를 유지할 수 있도록 하였다.

### 3-2. 컨테이너 내부 접속 및 데이터 생성

```bash
docker exec -it data-loss-lab bash
```

exec - 실행 중인 컨테이너 내부에서
새로운 명령어나 프로세스를 실행

-it 옵션을 사용하여 컨테이너 내부의 Bash 셸과
상호작용할 수 있도록 하였다.

컨테이너 내부에서 테스트 파일을 생성하였다.

```bash
mkdir -p /data
echo "Important application data" > /data/test.txt
cat /data/test.txt
```

| 명령어 | 의미 |
| --- | --- |
| mkdir | Make Directory, 디렉토리 생성 |
| -p | 필요한 상위 디렉토리까지 생성 |
| echo | 문자열 출력 |
| > | 출력 결과를 파일에 저장하거나 덮어쓰기 |
| cat | Concatenate, 파일 내용 출력 등에 사용 |

실행 결과:

```text
Important application data
```

![컨테이너 내부 데이터 생성](images/01-container-data-created.png)

별도의 Volume을 연결하지 않았기 때문에 해당 파일은
컨테이너의 Writable Layer에 저장되었다.

## 4. 컨테이너 중지 및 재실행 시 데이터 확인

컨테이너 중지와 삭제에 따른 데이터 유지 여부를
비교하기 위해 기존 컨테이너를 중지한 뒤 다시 실행하였다.

```bash
exit
```

docker exec로 실행한 Bash 셸에서 나오더라도
컨테이너 시작 시 실행된 메인 프로세스는 계속 동작한다.

```bash
docker stop data-loss-lab
docker ps -a
```

컨테이너 상태 확인 결과:

```text
Container ID: 3c77436d2cf6
Status: Exited (137)
```

이후 기존 컨테이너를 다시 실행하였다.

```bash
docker start data-loss-lab
docker ps
```

```bash
docker exec data-loss-lab cat /data/test.txt
```

실행 결과:

```text
Important application data
```

![컨테이너 재실행 후 데이터 유지 확인](images/02-data-retained-after-restart.png)

컨테이너 ID가 기존과 동일하게 유지되었으며,
컨테이너 내부에 생성했던 파일도 남아 있었다.

docker stop은
컨테이너의 파일시스템 자체를 삭제하지 않는다.

따라서 동일한 컨테이너를 다시 실행하면
기존 Writable Layer의 데이터를 사용할 수 있다.

### ExitCode 137

컨테이너 중지 후 Exited (137) 상태가 확인되었다.


이번 실습에서는 docker stop을 직접 실행한 이후
해당 상태가 확인되었다.

docker stop은 기본적으로 종료 시그널을 전달하고,
지정된 시간 내에 프로세스가 종료되지 않으면
SIGKILL을 통해 강제로 종료할 수 있다.

다만 종료 코드 137만으로 OOM(Out Of Memory)이
발생했다고 판단할 수는 없다.

이번 실습에서는 구체적인 종료 시그널 발생 과정까지
추가로 분석하지 않았다.

## 5. 컨테이너 삭제 및 데이터 유실 재현

### 5-1. 기존 컨테이너 삭제

```bash
docker stop data-loss-lab
docker rm data-loss-lab
```


컨테이너가 삭제될 때 해당 컨테이너의 Writable Layer도
함께 삭제된다.

### 5-2. 동일한 이름과 이미지로 컨테이너 재생성

```bash
docker run -dit --name data-loss-lab ubuntu:latest bash
```

동일한 이름과 이미지를 사용하여 컨테이너를 생성하였다.

```bash
docker exec data-loss-lab cat /data/test.txt
```

실행 결과:

```text
cat: /data/test.txt: No such file or directory
```

```bash
docker ps
```

컨테이너 ID를 비교한 결과는 다음과 같다.

| 항목 | 기존 컨테이너 | 재생성 컨테이너 |
| --- | --- | --- |
| Container Name | data-loss-lab | data-loss-lab |
| Container ID | 3c77436d2cf6 | f3a388a0c13e |
| Image | ubuntu:latest | ubuntu:latest |
| test.txt | 존재 | 존재하지 않음 |

![컨테이너 재생성 후 데이터 유실](images/03-data-lost-after-recreation.png)

동일한 이름과 이미지를 사용하더라도 docker run은
새로운 컨테이너를 생성하는 명령어이므로
기존 컨테이너의 데이터는 유지되지 않았다.

## 6. 데이터 유실 원인 분석

### 6-1. 컨테이너 마운트 설정 확인

```bash
docker inspect --format '{{json .Mounts}}' data-loss-lab
```

| 구성 | 의미 |
| --- | --- |
| inspect | 컨테이너 상세 정보 조회 |
| --format | 필요한 정보만 지정하여 출력 |
| json | 조회 결과를 JSON 형식으로 출력 |
| .Mounts | 컨테이너에 연결된 마운트 정보 |

실행 결과:

```json
[]
```

![마운트 설정 확인](images/04-mount-configuration-check.png)

마운트 정보가 빈 배열로 반환되었다.

컨테이너 생성 명령어에도 별도의 마운트 옵션이 없었으므로
데이터를 컨테이너 외부에 저장하는 구조가 아니었다.

기존 컨테이너가 삭제되었을 때
내부에 저장했던 데이터도 함께 유실된 것으로 판단하였다.

### 6-2. Docker 이미지와 Writable Layer

Docker 이미지는 여러 파일시스템 계층으로 구성되어 있으며,
컨테이너를 생성할 때 이미지 계층 위에 해당 컨테이너의
Writable Layer가 추가된다.

Writable Layer는 컨테이너가 파일을 생성하거나
수정할 때 사용하는 쓰기 가능 계층이다.

```text
Container
┌───────────────────────┐
│ Writable Layer        │
│ /data/test.txt        │
├───────────────────────┤
│ Read-only Image Layer │
│ Ubuntu Image          │
└───────────────────────┘
```

컨테이너 내부에서 생성하거나 수정한 파일이
원본 Docker 이미지에 직접 반영되는 것은 아니다.

따라서 동일한 이미지로 새로운 컨테이너를 생성하더라도
기존 컨테이너의 Writable Layer는 사용하지 않는다.

### 6-3. 데이터 유실 흐름

```text
Ubuntu 이미지
    |
    v
컨테이너 A 생성
    |
    v
Writable Layer에 데이터 저장
    |
    v
컨테이너 A 삭제
    |
    v
Writable Layer 및 내부 데이터 삭제
    |
    v
동일 이미지로 컨테이너 B 생성
    |
    v
새로운 Writable Layer 생성
    |
    v
기존 데이터 유실 확인
```

## 7. 장애 해결

### 7-1. Named Volume 생성

컨테이너와 데이터 저장 공간의 생명주기를 분리하기 위해
Named Volume을 사용하기로 하였다.

```bash
docker volume create lab-data
docker volume ls
docker volume inspect lab-data
```

| 명령어 | 의미 |
| --- | --- |
| volume | Docker 저장 공간 관리 |
| create | Volume 생성 |
| ls | List, Volume 목록 조회 |
| inspect | Volume 상세 정보 조회 |

Volume 상세 정보에서 다음 항목을 확인하였다.

```json
{
    "Driver": "local",
    "Labels": null,
    "Mountpoint": "/var/lib/docker/volumes/lab-data/_data",
    "Name": "lab-data",
    "Options": null,
    "Scope": "local"
}
```

![Named Volume 생성 및 정보 확인](images/05-named-volume-created.png)

| 항목 | 의미 |
| --- | --- |
| Driver | Volume을 관리하는 저장소 드라이버 |
| Labels | Volume 관리용 메타데이터 |
| Mountpoint | Volume의 실제 저장 위치 |
| Name | Volume 이름 |
| Options | 드라이버에 전달된 추가 옵션 |
| Scope | Volume의 관리 범위 |

별도의 드라이버를 지정하지 않았으므로
기본 local 드라이버가 사용되었다.

macOS의 Docker Desktop은 Linux VM을 기반으로
Linux 컨테이너를 실행한다.

확인한 /var/lib/docker/volumes 경로도
Mac의 일반적인 로컬 디렉토리가 아닌
Docker Desktop의 Linux VM 내부 경로이다.

### 7-2. Named Volume을 연결한 컨테이너 생성

Volume을 연결하지 않고 생성했던 컨테이너를 정리한 뒤
다음 명령어를 사용하여 다시 생성하였다.

```bash
docker run -dit --name data-loss-lab \
  -v lab-data:/data \
  ubuntu:latest bash
```

명령어의 구조는 다음과 같다.

```text
docker run [OPTIONS] IMAGE [COMMAND] [ARG...]
```

| 구성 | 사용 이유 |
| --- | --- |
| -d | 호스트 터미널을 계속 사용하기 위해 백그라운드 실행 |
| -i | Bash의 표준 입력을 열린 상태로 유지 |
| -t | 가상 터미널 할당 |
| --name | 이후 stop, start, exec 등의 명령어에서 컨테이너 이름으로 접근 |
| -v | Docker가 관리하는 외부 저장 공간을 컨테이너에 연결 |
| lab-data | 앞서 생성한 Named Volume 지정 |
| /data | 컨테이너 내부에서 Volume을 사용할 경로 |
| ubuntu:latest | 파일 저장 및 조회 실습에 사용할 이미지 |
| bash | 컨테이너의 메인 프로세스로 Bash 실행 |

-v 옵션의 구조는 다음과 같다.

```text
-v VOLUME_NAME:CONTAINER_PATH
```

Docker가 관리하는 lab-data Volume을
컨테이너 내부의 /data 경로에 마운트하였다.

컨테이너 입장에서는 /data라는 일반적인 디렉토리에
파일을 저장하는 것처럼 보이지만,
실제로 해당 경로의 데이터는 Volume에 저장된다.

```text
Docker Host (Linux VM)

┌─────────────────────────┐
│ Ubuntu Container        │
│                         │
│ /data                   │
└───────────┬─────────────┘
            │
            │ Volume Mount
            v
┌─────────────────────────┐
│ Named Volume: lab-data  │
│                         │
│ test.txt                │
└─────────────────────────┘
```

별도의 저장 공간을 컨테이너에서 가져다 사용하는 구조이므로
컨테이너가 삭제되더라도 Volume은 독립적으로 유지된다.

이번 실습에서 Volume을 먼저 생성한 이유는
저장 공간 생성과 컨테이너 마운트가 서로 독립적인
작업이라는 것을 확인하기 위해서이다.

### 7-3. 마운트 설정 및 데이터 저장 확인

```bash
docker inspect --format '{{json .Mounts}}' data-loss-lab
```

실행 결과 중 주요 항목:

```json
[
    {
        "Type": "volume",
        "Name": "lab-data",
        "Source": "/var/lib/docker/volumes/lab-data/_data",
        "Destination": "/data",
        "Driver": "local",
        "RW": true
    }
]
```

| 항목 | 의미 |
| --- | --- |
| Type | 마운트 유형 |
| Name | 연결된 Volume 이름 |
| Source | 저장 공간의 원본 경로 |
| Destination | 컨테이너 내부 마운트 경로 |
| Driver | 사용 중인 Volume 드라이버 |
| RW | Read/Write, 읽기 및 쓰기 가능 여부 |

기존에는 Mounts가 빈 배열이었지만,
Volume을 연결한 이후에는 마운트 정보가 확인되었다.

이후 컨테이너 내부에서 테스트 데이터를 생성하였다.

```bash
docker exec -it data-loss-lab bash
```

```bash
echo "Persistent application data" > /data/test.txt
cat /data/test.txt
exit
```

실행 결과:

```text
Persistent application data
```

![Volume 연결 및 데이터 저장](images/06-volume-mounted-data-created.png)

이번에는 별도로 mkdir 명령어를 사용하지 않고
/data 경로에 파일을 생성하였다.

컨테이너 생성 시 Docker가 Volume을 해당 경로에
마운트하기 때문이다.

## 8. 정상 동작 및 데이터 영속성 검증

### 8-1. 기존 컨테이너 삭제

```bash
docker stop data-loss-lab
docker rm data-loss-lab
```

```bash
docker volume ls
```

실행 결과:

```text
DRIVER    VOLUME NAME
local     lab-data
```

컨테이너를 삭제했지만 기존 Volume은 유지되었다.

### 8-2. 동일한 Volume을 연결하여 컨테이너 재생성

```bash
docker run -dit --name data-loss-lab \
  -v lab-data:/data \
  ubuntu:latest bash
```

```bash
docker ps
docker exec data-loss-lab cat /data/test.txt
```

실행 결과:

```text
Persistent application data
```

![컨테이너 재생성 이후 데이터 유지](images/07-data-persisted-after-recreation.png)

| 구분 | 삭제 전 컨테이너 | 재생성 컨테이너 |
| --- | --- | --- |
| Container ID | be0dfcbb6443 | 35ecf6002627 |
| Container Name | data-loss-lab | data-loss-lab |
| Volume | lab-data | lab-data |
| Mount Path | /data | /data |
| test.txt | 존재 | 존재 |

컨테이너 ID가 변경되었으므로 기존 컨테이너가 아닌
새롭게 생성된 컨테이너라는 것을 확인하였다.

새로운 컨테이너에서 별도로 파일을 생성하지 않았지만
기존 데이터가 정상적으로 조회되었다.

이를 통해 동일한 Named Volume을 다시 연결하면
컨테이너가 재생성되더라도 기존 데이터를 사용할 수
있다는 것을 확인하였다.

### 8-3. 최종 실습 결과 비교

| 구분 | Volume 미사용 | Named Volume 사용 |
| --- | --- | --- |
| 데이터 저장 위치 | Writable Layer | Docker Volume |
| 컨테이너 중지 | 데이터 유지 | 데이터 유지 |
| 동일 컨테이너 재실행 | 데이터 유지 | 데이터 유지 |
| 컨테이너 삭제 | 데이터 유실 | 데이터 유지 |
| 컨테이너 재생성 | 기존 데이터 접근 불가 | 동일 Volume 연결 시 접근 가능 |
| 데이터 생명주기 | 컨테이너에 종속 | 컨테이너와 분리 |

## 9. 추가 학습 및 복습

### 9-1. Docker run 명령어에서 Bash의 역할

컨테이너 생성 명령어에서 이미지 이름 뒤에
bash를 지정하는 이유를 추가로 학습하였다.

```bash
docker run -dit --name data-loss-lab ubuntu:latest bash
```

Bash는 Bourne Again Shell의 약자로,
사용자가 입력한 명령어를 해석하고 실행하는 셸이다.

docker run에서 이미지 이름 뒤에 작성한 명령어는
이미지의 기본 CMD를 대체한다.

ENTRYPOINT가 설정된 경우에는 해당 ENTRYPOINT에
전달되는 명령어나 인자로 사용될 수 있다.

이미지 내부에 해당 프로그램이 존재한다면
Bash 이외의 다른 명령어도 지정할 수 있다.

| 명령어 | 동작 |
| --- | --- |
| bash | Bash 셸 실행 |
| sh | Shell 실행 |
| sleep 3600 | 3600초 동안 대기 |
| sleep infinity | 무기한 대기 |
| echo hello | 문자열 출력 후 종료 |
| python app.py | Python 애플리케이션 실행 |
| nginx -g 'daemon off;' | Nginx 포그라운드 실행 |

컨테이너는 메인 프로세스의 실행 상태에 따라
컨테이너 자체의 실행 상태가 결정된다.

예를 들어 다음 명령어는 문자열을 출력한 뒤 종료된다.

```bash
docker run ubuntu:latest echo hello
```

echo가 실행을 완료하고 종료되면
컨테이너의 메인 프로세스도 종료되므로
컨테이너 역시 종료된다.

### 9-2. CMD와 ENTRYPOINT

앞선 Nginx 실습에서는 컨테이너 실행 시
별도의 실행 명령어를 작성하지 않았다.

```bash
docker run -d --name nginx-test nginx:latest
```

이미지 자체에 기본 실행 명령어가
설정되어 있기 때문이다.

| 항목 | 역할 |
| --- | --- |
| ENTRYPOINT | 컨테이너 시작 시 실행할 기본 프로그램 |
| CMD | 기본 실행 명령어 또는 ENTRYPOINT에 전달할 기본 인자 |

Ubuntu 공식 이미지의 기본 CMD는 일반적으로 /bin/bash이다.

이번 실습에서 bash를 생략하더라도
동일한 기본 CMD가 실행될 수 있다.

이번에는 컨테이너가 어떤 프로세스를 실행하는지
명확하게 확인하기 위해 bash를 직접 지정하였다.

이미지의 CMD와 ENTRYPOINT는 다음 명령어를 통해
추가로 확인할 수 있다.

```bash
docker image inspect ubuntu:latest \
  --format 'CMD: {{.Config.Cmd}}
ENTRYPOINT: {{.Config.Entrypoint}}'
```

### 9-3. Docker run과 Docker exec의 차이

```bash
docker run -dit --name data-loss-lab ubuntu:latest bash
```

위 명령어는 새로운 컨테이너를 생성하면서
Bash를 메인 프로세스로 실행한다.

```bash
docker exec -it data-loss-lab bash
```

위 명령어는 이미 실행 중인 컨테이너 내부에서
새로운 Bash 프로세스를 실행한다.

두 명령어 모두 Bash를 실행하지만,
Bash가 실행되는 시점과 역할에 차이가 있다.

docker exec로 실행한 Bash에서 exit를 입력하더라도
기존 컨테이너의 메인 프로세스가 실행 중이라면
컨테이너는 종료되지 않는다.

또한 컨테이너 내부에서 파일 내용만 확인할 경우
반드시 셸에 직접 접속할 필요는 없다.

```bash
docker exec data-loss-lab cat /data/test.txt
```

이번 명령어에서는 상호작용하는 셸이 필요하지 않으므로
-it 옵션을 사용하지 않았다.

### 9-4. Named Volume과 Bind Mount

Docker에서 컨테이너 외부에 데이터를 저장하는 방법으로
Named Volume과 Bind Mount를 사용할 수 있다.

Named Volume:

```bash
-v lab-data:/data
```

Bind Mount:

```bash
-v "$HOME/docker-data:/data"
```

| 구분 | Named Volume | Bind Mount |
| --- | --- | --- |
| 저장 공간 관리 | Docker | 호스트 파일시스템 |
| 원본 지정 | Volume 이름 | 호스트 경로 |
| 저장 경로 관리 | 기본적으로 Docker가 관리 | 사용자가 직접 지정 |
| 주요 용도 | 애플리케이션 및 DB 데이터 | 설정 파일, 소스 코드 등 |
| 데이터 영속성 | 지원 | 지원 |

Named Volume은 Docker가 관리하는 저장 공간을
컨테이너에 연결하는 방식이다.

Bind Mount는 호스트에 이미 존재하거나 직접 지정한
파일 및 디렉토리를 컨테이너에 연결하는 방식이다.

앞선 Nginx 설정 오류 실습에서는 호스트의 설정 파일을
컨테이너에 연결하기 위해 Bind Mount를 사용하였다.

이번 실습에서는 애플리케이션 데이터를
컨테이너와 독립적으로 관리하기 위해 Named Volume을 사용하였다.

### 9-5. Volume 생성 시 옵션 지정

이번 실습에서는 별도의 옵션 없이 Volume을 생성하였다.

```bash
docker volume create lab-data
```

Volume 생성 시 드라이버와 추가 옵션을 지정할 수도 있다.

| 옵션 | 의미 |
| --- | --- |
| -d, --driver | Volume 관리에 사용할 드라이버 |
| -o, --opt | Option, 드라이버별 추가 설정 |
| --label | Volume 관리용 메타데이터 지정 |

예시:

```bash
docker volume create \
  --driver local \
  --label purpose=troubleshooting \
  example-data
```

호스트의 특정 디렉토리를 직접 사용하려는 경우에는
일반적으로 Bind Mount를 사용하는 것이 간단하다.

또한 Named Volume은 반드시 사전에 생성해야 하는 것은 아니다.

```bash
docker run -dit --name data-test \
  -v new-volume:/data \
  ubuntu:latest bash
```

지정한 Named Volume이 존재하지 않는 경우
Docker가 해당 Volume을 자동으로 생성할 수 있다.

### 9-6. Docker Volume과 NFS의 관계

이전에 Linux에서 학습한 NFS와 Docker Volume은
실행 환경과 데이터 저장 공간을 분리한다는 관점에서
유사한 부분이 있다.

다만 Docker Volume 자체가 NFS인 것은 아니다.

NFS는 Network File System의 약자로,
네트워크를 통해 원격 파일시스템에 접근할 수 있도록
지원하는 방식이다.

| 구분 | 기본 Local Volume | NFS |
| --- | --- | --- |
| 저장 위치 | Docker 호스트 | NFS 서버 |
| 접근 방식 | 로컬 마운트 | 네트워크 마운트 |
| 데이터 영속성 | 지원 | 지원 |
| 여러 컨테이너 사용 | 가능 | 가능 |
| 여러 호스트 공유 | 기본적으로 불가 | 가능 |

Docker Volume은 컨테이너에서 사용할 저장 공간을
관리하고 연결하는 개념이며,
NFS는 네트워크를 통해 파일시스템을 공유하는 방식이다.

따라서 Docker Volume의 실제 저장소로
NFS 서버를 사용하는 것도 가능하다.

NFS 기반 Volume 생성 예시:

```bash
docker volume create \
  --driver local \
  --opt type=nfs \
  --opt o=addr=192.168.0.100,rw \
  --opt device=:/share/data \
  nfs-data
```

| 옵션 | 의미 |
| --- | --- |
| type=nfs | NFS 파일시스템 사용 |
| addr | NFS 서버 IP 주소 |
| rw | Read/Write, 읽기 및 쓰기 |
| device | 원격 저장소의 공유 경로 |

위 명령어는 NFS 서버와 공유 경로가 구축되어 있다는
가정하에 작성한 학습용 예시이며,
이번 실습에서 직접 실행하지는 않았다.

AWS 환경에서 학습했던 EFS도 NFS 기반의 공유
파일시스템이라는 점에서 연관 지어 이해할 수 있었다.

### 9-7. 마운트와 데이터 이중화의 차이

Bind Mount를 사용할 경우 호스트와 컨테이너 양쪽에서
동일한 파일을 확인할 수 있다.

```text
Host
~/docker-data
       |
       | Bind Mount
       v
Container
/data
```

하지만 파일이 양쪽에 각각 복제되는 것은 아니다.

하나의 저장 공간을 서로 다른 환경에서
접근할 수 있도록 연결하는 구조이다.

따라서 호스트에서 파일을 삭제하면
컨테이너에서도 해당 파일에 접근할 수 없게 된다.

| 구분 | Mount | Replication |
| --- | --- | --- |
| 의미 | 저장 공간 연결 | 데이터 복제 |
| 데이터 | 동일한 원본 사용 | 별도의 복제본 존재 |
| 목적 | 데이터 접근 및 공유 | 가용성 및 장애 대응 |

Docker Volume을 사용하면 컨테이너 삭제에 따른
데이터 유실은 방지할 수 있지만,
Volume 자체의 장애까지 방지하는 것은 아니다.

데이터 영속성과 이중화, 백업은 서로 다른 개념이며,
운영 환경에서는 별도의 백업 및 복구 정책이 필요하다.

### 9-8. Docker 명령어와 데이터 생명주기

| 명령어 | 동작 | Writable Layer |
| --- | --- | --- |
| docker run | 새로운 컨테이너 생성 및 실행 | 새로 생성 |
| docker stop | 컨테이너 중지 | 유지 |
| docker start | 기존 컨테이너 실행 | 유지 |
| docker restart | 기존 컨테이너 재시작 | 유지 |
| docker rm | 컨테이너 삭제 | 삭제 |
| docker volume rm | Volume 삭제 | 별도 관리 |

Named Volume을 사용하더라도 Volume 자체를 삭제하면
해당 Volume에 저장된 데이터가 유실될 수 있다.

따라서 컨테이너와 Volume의 삭제 여부를
구분하여 관리해야 한다.

## 10. 실습을 통해 배운 점

- Docker 이미지와 컨테이너의 Writable Layer 차이를 이해하였다.
- 컨테이너 중지와 삭제에 따른 데이터 유지 여부를 확인하였다.
- docker inspect를 활용하여 마운트 정보를 확인하였다.
- Named Volume을 사용하여 데이터 영속성을 확보하였다.
- 기존 데이터가 유지되는 상태에서 컨테이너를 재생성하였다.
- Bash, CMD, ENTRYPOINT의 역할을 추가로 학습하였다.
- Named Volume과 Bind Mount의 차이를 이해하였다.
- Docker Volume과 NFS의 관계를 기존 Linux 학습 내용과 연결하였다.
- 데이터 영속성, 마운트, 이중화 및 백업의 차이를 이해하였다.

이번 실습을 통해 컨테이너와 데이터 저장 공간의 생명주기를
분리하는 것이 중요한 이유를 직접 확인하였다.

컨테이너 기반 환경에서는 장애 대응이나 애플리케이션 배포 과정에서
컨테이너가 삭제되거나 새로운 컨테이너로 교체될 수 있다.

이러한 상황에서 유지해야 할 설정 및 데이터를
컨테이너 내부에만 저장할 경우 데이터 유실로 이어질 수 있다.

따라서 데이터의 특성과 사용 목적에 따라 적절한
저장 방식을 선택하고 관리해야 한다는 것을 학습하였다.
