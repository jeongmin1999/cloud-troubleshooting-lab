# Docker 컨테이너 간 이름 해석 장애 분석 및 해결

## 1. 실습 개요

Docker 컨테이너 간 통신 과정에서 IP 주소를 통한 통신은
정상적으로 이루어지지만, 컨테이너 이름을 통한 통신은
실패하는 상황을 재현하였다.

네트워크 인터페이스, 라우팅 테이블, Docker 네트워크 설정,
DNS 설정 등을 확인하여 장애 원인을 분석하였다.

이후 사용자 정의 Bridge Network를 구성하고 기존 컨테이너를
연결하여 이름 기반 통신이 가능하도록 해결하였다.

이번 실습에서는 처음 접하는 네트워크 관련 명령어가 많았기
때문에 각 명령어의 역할, 사용 목적, 출력 결과를 해석하는
방법을 함께 정리하며 진행하였다.

## 2. 실습 환경

| 항목 | 환경 |
| --- | --- |
| Host OS | macOS (ARM64) |
| Docker 환경 | Docker Desktop |
| Server Image | nginx:latest |
| Nginx Version | 1.31.11 |
| Client Image | ubuntu:latest |
| Server Container | network-server |
| Client Container | network-client |
| 기존 네트워크 | bridge |
| 사용자 정의 네트워크 | lab-network |

### 디렉토리 구조

```text
05-container-network/
├── README.md
└── images/
    ├── 01-client-network-configuration.png
    ├── 02-bridge-network-inspection.png
    ├── 03-container-name-resolution-failed.png
    ├── 04-dns-configuration-check.png
    ├── 05-user-defined-network-connected.png
    ├── 06-network-and-dns-after-connect.png
    ├── 07-container-name-resolution-success.png
    └── 08-final-network-verification.png
```

## 3. 실습 환경 구성

### 3-1. Docker 네트워크 확인

실행 환경: macOS 터미널

```bash
docker network ls
```

network는 Docker 네트워크를 관리하기 위한 명령어이며,
ls는 List의 약자로 현재 존재하는 네트워크를 조회한다.

Docker에는 기본적으로 다음과 같은 네트워크가 존재한다.

| Network | 역할 |
| --- | --- |
| bridge | 컨테이너를 가상 네트워크로 연결 |
| host | 호스트의 네트워크를 사용하는 방식 |
| none | 외부 네트워크 연결 없이 컨테이너 실행 |

별도의 네트워크를 지정하지 않고 컨테이너를 생성하면
기본적으로 bridge 네트워크에 연결된다.

### 3-2. 서버 및 클라이언트 컨테이너 생성

서버 역할을 수행할 Nginx 컨테이너를 생성하였다.

```bash
docker run -d --name network-server nginx:latest
```

이번 실습에서는 호스트에서 Nginx에 접근하는 것이 아니라
컨테이너 간 통신을 확인하는 것이 목적이므로
-p 옵션을 사용하지 않았다.

-p 옵션은 호스트와 컨테이너의 포트를 연결하는 옵션이며,
동일한 Bridge Network에 연결된 컨테이너끼리는
별도의 포트 매핑 없이 내부 포트로 통신할 수 있다.

이후 통신을 요청할 Ubuntu 컨테이너를 생성하였다.

```bash
docker run -dit --name network-client ubuntu:latest bash
```

| 옵션 | 사용 이유 |
| --- | --- |
| -d | 컨테이너를 백그라운드에서 실행 |
| -i | 표준 입력을 열린 상태로 유지 |
| -t | 가상 터미널 할당 |
| --name | 컨테이너를 이름으로 관리하기 위해 사용 |
| bash | 컨테이너의 메인 프로세스로 Bash 셸 실행 |

Ubuntu 컨테이너에서 네트워크 관련 명령어를 실행하고
Nginx 컨테이너로 HTTP 요청을 보내기 위해 구성하였다.

```bash
docker ps
```

### 3-3. 네트워크 테스트 도구 설치

```bash
docker exec -it network-client bash
```

실행 환경: Ubuntu 컨테이너 내부

```bash
apt update
apt install -y curl iputils-ping iproute2
```

Ubuntu 컨테이너 이미지는 일반적인 Ubuntu 서버 환경과 달리
기본적인 도구만 포함하고 있을 수 있기 때문에,
네트워크 분석에 필요한 패키지를 설치하였다.

| 명령어 및 패키지 | 역할 |
| --- | --- |
| apt | 리눅스 패키지 관리 도구 |
| apt update | 설치 가능한 패키지 목록 갱신 |
| apt install | 지정한 패키지 설치 |
| -y | 설치 확인 질문에 자동 동의 |
| curl | HTTP 등의 프로토콜을 통한 통신 테스트 |
| iputils-ping | ping 명령어 사용 |
| iproute2 | 네트워크 인터페이스 및 라우팅 관리 도구 |

APT는 Advanced Package Tool의 약자이다.

apt update는 설치된 프로그램을 최신 버전으로
업그레이드하는 명령어가 아니라 패키지 목록을
갱신하는 명령어이다.

## 4. 네트워크 환경 확인

### 4-1. 클라이언트 IP 주소 확인

```bash
ip addr
```

ip는 Linux의 네트워크 설정 및 조회에 사용하는 명령어이며,
addr은 Address의 줄임말이다.

현재 컨테이너에 어떤 IP 주소가 할당되어 있는지,
어떤 네트워크 인터페이스를 사용하고 있는지 확인하기 위해
해당 명령어를 사용하였다.

실행 결과 중 주요 항목:

```text
lo:
    inet 127.0.0.1/8

eth0@if18:
    inet 172.17.0.3/16
    brd 172.17.255.255
    state UP
```

| 항목 | 의미 |
| --- | --- |
| lo | Loopback 인터페이스 |
| 127.0.0.1 | 자기 자신에게 접근하기 위한 루프백 주소 |
| eth0 | 네트워크 인터페이스 이름 |
| inet | IPv4 주소 |
| inet6 | IPv6 주소 |
| brd | Broadcast 주소 |
| /16 | 네트워크를 구분하는 CIDR Prefix |
| state UP | 인터페이스가 동작 가능한 상태 |
| MTU | 한 번에 전달할 수 있는 네트워크 패킷 크기 기준 |

MTU는 Maximum Transmission Unit의 약자이다.

출력 결과에서 eth0 인터페이스에 172.17.0.3/16이
할당되어 있는 것을 확인하였다.

여러 터널 관련 인터페이스도 DOWN 상태로 표시되었으나,
이번 실습에서 실제 사용하는 인터페이스는 eth0이므로
해당 인터페이스를 중심으로 확인하였다.

### 4-2. 라우팅 테이블 확인

```bash
ip route
```

route는 패킷을 목적지까지 전달하기 위한 경로를
의미한다.

IP 주소만 확인하는 것으로는 패킷이 어떤 인터페이스를
통해 전달되는지 알 수 없기 때문에 라우팅 테이블도
함께 확인하였다.

실행 결과:

```text
default via 172.17.0.1 dev eth0

172.17.0.0/16 dev eth0 proto kernel \
scope link src 172.17.0.3
```

| 항목 | 의미 |
| --- | --- |
| default | 다른 경로와 일치하지 않을 때 사용하는 기본 경로 |
| via | 패킷을 전달할 다음 게이트웨이 |
| dev | Device, 사용할 네트워크 인터페이스 |
| proto kernel | 커널이 생성한 경로 |
| scope link | 직접 연결된 네트워크 범위 |
| src | Source, 해당 경로에서 사용할 출발지 IP 주소 |

172.17.0.0/16에 속하는 목적지는 eth0을 통해
직접 통신할 수 있으며, 다른 경로가 없는 목적지는
172.17.0.1 게이트웨이로 전달하는 구조이다.

![클라이언트 네트워크 설정 확인](images/01-client-network-configuration.png)

### 4-3. Subnet과 CIDR

CIDR은 Classless Inter-Domain Routing의 약자이다.

이번 실습에서 확인한 네트워크는 다음과 같다.

```text
172.17.0.0/16
```

IPv4 주소는 총 32비트로 구성되어 있으며,
여기서 /16은 앞의 16비트가 네트워크 부분이라는 의미이다.

| 항목 | 값 |
| --- | --- |
| Network Address | 172.17.0.0 |
| Subnet Mask | 255.255.0.0 |
| Broadcast Address | 172.17.255.255 |
| Gateway | 172.17.0.1 |
| Client IP | 172.17.0.3 |

172.17.0.2와 172.17.0.3은 동일한 서브넷에
속하는 IP 주소이다.

동일한 서브넷의 목적지로 통신할 때는 일반적으로
기본 게이트웨이를 거치지 않고 같은 네트워크에서
직접 통신한다.

### 4-4. Docker Bridge Network 확인

Ubuntu 컨테이너에서 나온 뒤 Mac 터미널에서
Docker 네트워크의 상세 정보를 확인하였다.

```bash
exit
```

```bash
docker network inspect bridge
```

inspect는 상세 정보를 조회하는 명령어이다.

클라이언트 내부의 IP 주소를 확인했지만,
서버 컨테이너도 동일한 네트워크에 연결되어 있는지
확인할 필요가 있었기 때문에 사용하였다.

실제 확인 결과:

| 항목 | 값 |
| --- | --- |
| Name | bridge |
| Scope | local |
| Driver | bridge |
| Subnet | 172.17.0.0/16 |
| Gateway | 172.17.0.1 |
| Bridge Interface | docker0 |
| network-server | 172.17.0.2/16 |
| network-client | 172.17.0.3/16 |
| enable_icc | true |
| enable_ip_masquerade | true |

![기본 Bridge Network 상세 정보](images/02-bridge-network-inspection.png)

두 컨테이너가 동일한 Bridge Network에 연결되어 있으며,
각각 독립적인 IP 주소를 할당받은 것을 확인하였다.

### 4-5. Docker 네트워크 상세 정보 해석

| 용어 | 풀네임 및 의미 |
| --- | --- |
| IPAM | IP Address Management, IP 주소 할당 및 관리 |
| ICC | Inter-Container Communication, 컨테이너 간 통신 |
| Driver | 네트워크 동작 방식을 구현하는 구성 요소 |
| Scope | 네트워크가 관리되는 범위 |
| EndpointID | 컨테이너와 네트워크 사이의 연결 식별자 |
| MAC Address | Media Access Control Address, 인터페이스의 주소 |
| Masquerade | 출발지 IP를 변환하는 NAT 방식 |

enable_icc가 true이므로 동일한 기본 Bridge Network에
연결된 컨테이너 간 통신이 허용된 상태였다.

enable_ip_masquerade는 컨테이너가 외부 네트워크로
통신할 때 출발지 주소를 변환하는 기능과 관련된 설정이다.

이번 실습의 직접적인 장애 원인은 아니지만,
네트워크 정보를 조회할 때 확인한 항목이므로
추가로 의미를 학습하였다.

### 4-6. docker inspect의 특정 항목 조회 방법

전체 JSON 결과에서 필요한 항목만 조회할 수도 있다.

```bash
docker inspect --format \
  '{{.NetworkSettings.Networks.bridge.IPAddress}}' \
  network-server
```

이 명령어는 network-server 컨테이너의 IP 주소만
조회할 수 있는 명령어이다.

docker inspect의 출력은 계층적인 JSON 구조로
이루어져 있기 때문에 다음과 같이 접근한다.

```json
{
    "NetworkSettings": {
        "Networks": {
            "bridge": {
                "IPAddress": "172.17.0.2"
            }
        }
    }
}
```

```text
NetworkSettings
└── Networks
    └── bridge
        └── IPAddress
```

--format 옵션에서는 Go Template 문법을 사용하여
필요한 항목만 출력할 수 있다.

점(.)을 통해 원하는 객체의 하위 항목에 접근하는 방식이며,
중괄호 두 개를 사용하여 해당 값을 출력한다.

모든 조회 경로를 외우기보다는 전체 inspect 결과에서
필요한 항목을 확인한 뒤 사용할 수 있도록 정리하였다.

이번 실습에서는 docker network inspect 결과를
주요 장애 분석 근거로 사용하였다.

## 5. 장애 상황 재현 및 원인 범위 확인

### 5-1. IP 주소 기반 통신 테스트

클라이언트 컨테이너에 다시 접속하였다.

```bash
docker exec -it network-client bash
```

```bash
ping -c 3 172.17.0.2
```

ping은 목적지까지 네트워크 패킷이 전달되고
응답이 돌아오는지 확인하기 위한 명령어이다.

ICMP Echo Request를 보내고 Echo Reply를 받는
방식으로 네트워크 도달 가능 여부를 확인한다.

ICMP는 Internet Control Message Protocol의 약자이다.

| 항목 | 의미 |
| --- | --- |
| -c | Count, 요청 횟수 지정 |
| 3 | ICMP 요청을 3회 전송 |
| 172.17.0.2 | 테스트할 목적지 IP 주소 |

실행 결과:

```text
3 packets transmitted, 3 received, 0% packet loss
```

패킷 손실 없이 응답을 받은 것을 확인하였다.

이를 통해 두 컨테이너 간 IP 기반 네트워크 통신이
가능하다는 것을 확인하였다.

### 5-2. HTTP 통신 테스트

```bash
curl -I http://172.17.0.2
```

ping은 네트워크 도달 가능 여부를 확인할 수 있지만,
Nginx 웹 서버가 실제로 정상 동작하는지까지는
확인할 수 없다.

따라서 curl을 사용하여 실제 HTTP 요청을 보냈다.

-I 옵션은 HTTP HEAD 요청을 보내는 옵션이며,
응답 본문 없이 HTTP 헤더와 상태 코드를 확인할 수 있다.

실행 결과:

```text
HTTP/1.1 200 OK
Server: nginx/1.31.11
```

별도의 포트 매핑을 설정하지 않았음에도
Nginx의 내부 80번 포트로 접근할 수 있었다.

두 컨테이너가 동일한 Bridge Network에 있기 때문이다.

### 5-3. 컨테이너 이름 기반 통신 테스트

IP 주소 대신 컨테이너 이름을 사용하여
동일한 방식으로 통신을 테스트하였다.

```bash
ping -c 3 network-server
```

실행 결과:

```text
ping: network-server: Name or service not known
```

```bash
curl -I http://network-server
```

실행 결과:

```text
curl: (6) Could not resolve host: network-server
```

![IP 기반 통신 성공 및 이름 기반 통신 실패](images/03-container-name-resolution-failed.png)

### 5-4. 테스트 결과 비교

| 테스트 | 결과 |
| --- | --- |
| ping 172.17.0.2 | 성공 |
| curl -I http://172.17.0.2 | HTTP 200 OK |
| ping network-server | 이름 해석 실패 |
| curl -I http://network-server | 이름 해석 실패 |

IP 주소를 통한 네트워크 통신과 HTTP 통신은
모두 정상적으로 이루어졌다.

하지만 컨테이너 이름을 사용한 경우에는
ping과 curl 모두에서 오류가 발생하였다.

따라서 네트워크 연결 자체가 끊어진 상황이나
Nginx 서비스가 종료된 상황이 아니라,
이름을 IP 주소로 변환하는 과정에 문제가 있는 것으로
장애 원인의 범위를 좁힐 수 있었다.

### 5-5. Ping과 Curl의 역할 차이

| 구분 | Ping | Curl |
| --- | --- | --- |
| 확인 목적 | 네트워크 도달 가능 여부 | 애플리케이션 통신 |
| 이번 실습에서 사용한 프로토콜 | ICMP | HTTP |
| 포트 번호 | 사용하지 않음 | HTTP 기본 TCP 80 |
| 성공 시 확인 가능한 내용 | ICMP 요청에 대한 응답 | 실제 HTTP 서비스 응답 |

서버가 ICMP 요청에 응답한다고 해서
반드시 웹 서비스도 정상 동작하는 것은 아니다.

반대로 방화벽에서 ICMP를 차단한 경우 ping은
실패하더라도 HTTP 통신은 정상적으로 이루어질 수 있다.

따라서 두 명령어가 확인하는 범위를 구분할 필요가 있다.

## 6. DNS 및 이름 해석 설정 분석

### 6-1. DNS 설정 파일 확인

```bash
cat /etc/resolv.conf
```

cat은 Concatenate의 약자로 파일의 내용을
출력하거나 여러 파일을 연결할 때 사용하는 명령어이다.

파일을 수정할 필요 없이 현재 DNS 설정만 확인하면
되기 때문에 vi 대신 cat을 사용하였다.

resolv.conf는 이름 해석에 사용하는 DNS 서버와
관련 옵션을 설정하는 파일이다.

실행 결과:

```text
nameserver 192.168.65.7

# Based on host file: '/etc/resolv.conf' (legacy)
# Overrides: []
```

현재 Docker Desktop 환경에서 192.168.65.7을
DNS 서버로 사용하고 있는 것을 확인하였다.

DNS는 Domain Name System의 약자이며,
도메인이나 호스트 이름을 IP 주소 등으로 해석하는
기능을 제공한다.

### 6-2. 호스트 이름 매핑 확인

```bash
cat /etc/hosts
```

/etc/hosts는 IP 주소와 호스트 이름을
직접 매핑할 수 있는 파일이다.

실행 결과 중 주요 항목:

```text
127.0.0.1       localhost
172.17.0.3      c3ea0dd012c8
```

자기 자신의 IP 주소와 호스트 이름은 등록되어 있었지만,
network-server에 대한 매핑 정보는 존재하지 않았다.

![DNS 및 hosts 설정 확인](images/04-dns-configuration-check.png)

Linux에서는 시스템의 이름 해석 설정에 따라
/etc/hosts 또는 DNS 등의 이름 정보 출처를 사용한다.

일반적인 이름 해석 과정은 다음과 같이 이해할 수 있다.

```text
애플리케이션에서 호스트 이름 사용
                |
                v
시스템 이름 해석 기능
                |
                +---- /etc/hosts
                |
                +---- DNS 서버
                |
                v
          IP 주소 확인
                |
                v
      해당 IP로 실제 통신
```

정확한 조회 순서는 /etc/nsswitch.conf의
hosts 설정 등에 따라 달라질 수 있다.

### 6-3. /etc/hosts와 /etc/resolv.conf의 차이

| 파일 | 역할 |
| --- | --- |
| /etc/hosts | IP 주소와 호스트 이름의 직접 매핑 |
| /etc/resolv.conf | 이용할 DNS 서버 및 DNS 관련 옵션 설정 |
| /etc/nsswitch.conf | 이름 해석 등 시스템 정보 조회 순서 설정 |

이번 실습에서는 hosts와 resolv.conf를 직접 확인하였으며,
nsswitch.conf는 이름 해석 과정에 대한 추가 학습 내용으로
정리하였다.

### 6-4. 최종 장애 원인

Docker의 기본 Bridge Network에서는 컨테이너 간
IP 주소 기반 통신이 가능하지만, 별도의 설정 없이
컨테이너 이름을 자동으로 해석하는 기능은 제공되지 않는다.

현재 실습에서는 network-server 이름에 대한
별도의 hosts 매핑도 존재하지 않았다.

따라서 다음과 같은 흐름에서 장애가 발생하였다.

```text
network-client
      |
      v
http://network-server 요청
      |
      v
network-server 이름 해석 시도
      |
      X
IP 주소 확인 실패
      |
      v
HTTP 연결 시도 전 실패
```

Nginx 설정이나 포트 매핑에 문제가 발생한 것이 아니라,
기본 Bridge Network를 사용하면서 이름 기반
서비스 접근에 필요한 설정이 없었던 것이 원인이었다.

## 7. 장애 해결 방법 검토

### 7-1. IP 주소를 직접 사용하는 방법

현재 확인한 IP 주소인 172.17.0.2를 사용하면
정상적으로 Nginx에 접근할 수 있다.

하지만 컨테이너를 삭제하고 재생성하거나
네트워크 구성이 변경될 경우 IP 주소도 변경될 수 있다.

애플리케이션 설정에 IP 주소를 직접 작성할 경우
이러한 변경 사항을 지속적으로 관리해야 한다.

### 7-2. hosts 파일을 수정하는 방법

/etc/hosts에 다음과 같은 정보를 추가하는 방법도 있다.

```text
172.17.0.2 network-server
```

이 경우 이름을 사용하여 접근할 수 있지만,
IP 주소가 변경될 경우 수동으로 수정해야 한다.

컨테이너가 많아질수록 각각의 이름 매핑 정보를
관리하는 작업이 복잡해질 수 있다.

이번 실습에서는 이 방법을 직접 적용하지 않았다.

### 7-3. 사용자 정의 Bridge Network 사용

Docker는 사용자 정의 Bridge Network에 연결된
컨테이너에 대해 내장 DNS를 통한 이름 해석을 지원한다.

따라서 IP 주소를 직접 지정하거나 hosts 파일을
수동으로 관리하는 대신 사용자 정의 네트워크를
사용하기로 하였다.

| 해결 방법 | 장점 | 고려할 사항 |
| --- | --- | --- |
| IP 직접 사용 | 설정이 간단함 | IP 변경에 대응 필요 |
| hosts 파일 수정 | 이름 기반 접근 가능 | 수동 매핑 관리 필요 |
| 사용자 정의 네트워크 | 자동 이름 해석 지원 | 공유 네트워크 구성 필요 |

컨테이너는 재생성될 수 있는 환경이므로
이름 기반 통신을 사용하는 것이 관리에 유리하다고
판단하였다.

## 8. 사용자 정의 네트워크 구성

### 8-1. 네트워크 생성

실행 환경: macOS 터미널

```bash
docker network create --driver bridge lab-network
```

| 구성 | 의미 및 사용 이유 |
| --- | --- |
| network | Docker 네트워크 관리 |
| create | 새로운 네트워크 생성 |
| --driver bridge | Bridge 방식의 네트워크 사용 |
| lab-network | 새로 생성할 네트워크 이름 |

Bridge Network를 선택한 이유는
동일한 Docker 호스트에서 실행되는 컨테이너끼리
독립된 가상 네트워크를 통해 통신하기 위해서이다.

여러 Docker 호스트에 걸친 네트워크 구성이
필요하지 않으므로 Overlay Network는 사용하지 않았다.

```bash
docker network ls
```

네트워크를 생성하는 작업과 컨테이너를 해당 네트워크에
연결하는 작업은 별도로 이루어질 수 있다.

### 8-2. 기존 컨테이너를 새 네트워크에 연결

```bash
docker network connect lab-network network-server
docker network connect lab-network network-client
```

connect는 연결한다는 의미이다.

명령어의 기본 구조는 다음과 같다.

```text
docker network connect NETWORK CONTAINER
```

| 항목 | 의미 |
| --- | --- |
| NETWORK | 연결할 Docker 네트워크 |
| CONTAINER | 해당 네트워크에 연결할 컨테이너 |

이전 실습에서 포트 매핑이나 볼륨 설정을 변경할 때는
기존 컨테이너를 삭제하고 다시 생성하였다.

하지만 Docker 네트워크는 실행 중인 컨테이너에도
추가로 연결할 수 있으므로 컨테이너를 재생성하지 않고
네트워크만 변경하는 방식으로 진행하였다.

### 8-3. 사용자 정의 네트워크 상세 정보 확인

```bash
docker network inspect lab-network
```

실행 결과:

| 항목 | 값 |
| --- | --- |
| Name | lab-network |
| Driver | bridge |
| Subnet | 172.18.0.0/16 |
| Gateway | 172.18.0.1 |
| network-server | 172.18.0.2/16 |
| network-client | 172.18.0.3/16 |

![사용자 정의 네트워크 연결](images/05-user-defined-network-connected.png)

기존 네트워크와 다른 서브넷이 할당되었으며,
두 컨테이너는 각각 새로운 IP 주소를 할당받았다.

이 시점에서는 기존 bridge 네트워크 연결을
해제하지 않았으므로 두 컨테이너가 모두 두 개의
네트워크에 연결된 상태이다.

```text
Default Bridge: 172.17.0.0/16
              |
      +-------+-------+
      |               |
172.17.0.2       172.17.0.3
network-server   network-client
172.18.0.2       172.18.0.3
      |               |
      +-------+-------+
              |
lab-network: 172.18.0.0/16
```

네트워크를 추가한다고 기존 네트워크가
자동으로 제거되는 것은 아니라는 것을 확인하였다.

## 9. 네트워크 연결 이후 설정 변화 확인

### 9-1. 네트워크 인터페이스 확인

```bash
docker exec -it network-client bash
```

실행 환경: Ubuntu 컨테이너 내부

```bash
ip -br addr
```

-br은 Brief의 약자로 출력 결과를
간략하게 확인하기 위한 옵션이다.

기존 ip addr 명령어는 인터페이스의 상세 정보를
모두 출력하기 때문에 여러 인터페이스가 있는 경우
확인해야 할 IP 주소를 찾기 어려울 수 있다.

이번에는 인터페이스 이름과 IP 주소가
어떻게 변경되었는지 확인하는 것이 목적이므로
-br 옵션을 사용하였다.

실행 결과 중 주요 항목:

```text
eth0@if18   UP   172.17.0.3/16
eth1@if21   UP   172.18.0.3/16
```

| Interface | IP Address | 연결된 네트워크 |
| --- | --- | --- |
| eth0 | 172.17.0.3/16 | bridge |
| eth1 | 172.18.0.3/16 | lab-network |

기존 eth0 인터페이스는 유지되었으며,
eth1이라는 새로운 네트워크 인터페이스가 추가되었다.

따라서 하나의 컨테이너도 여러 네트워크 인터페이스와
IP 주소를 가질 수 있다는 것을 확인하였다.

### 9-2. 라우팅 테이블 변경 확인

```bash
ip route
```

실행 결과:

```text
default via 172.17.0.1 dev eth0

172.17.0.0/16 dev eth0 proto kernel scope link src 172.17.0.3

172.18.0.0/16 dev eth1 proto kernel scope link src 172.18.0.3
```

172.18.0.0/16에 대한 경로가 추가되었다.

기존 기본 게이트웨이는 172.17.0.1로 유지되고 있지만,
172.18.0.0/16 대역의 목적지로 통신할 때는
직접 연결된 eth1 경로를 사용한다.

라우팅 테이블은 목적지 IP 주소에 따라
어떤 인터페이스와 경로를 사용할지 결정하는 데 사용된다.

### 9-3. DNS 서버 변경 확인

```bash
cat /etc/resolv.conf
```

실행 결과 중 주요 항목:

```text
nameserver 127.0.0.11
options ndots:0

# Based on host file: '/etc/resolv.conf' (internal resolver)
# ExtServers: [host(192.168.65.7)]
```

![네트워크 인터페이스 및 DNS 변경 확인](images/06-network-and-dns-after-connect.png)

| 항목 | 연결 전 | 연결 후 |
| --- | --- | --- |
| DNS Server | 192.168.65.7 | 127.0.0.11 |
| eth0 | 172.17.0.3 | 172.17.0.3 |
| eth1 | 없음 | 172.18.0.3 |
| 기본 Gateway | 172.17.0.1 | 172.17.0.1 |

사용자 정의 네트워크에 연결한 이후 DNS 설정이
127.0.0.11로 변경된 것을 확인하였다.

이는 Docker Embedded DNS라는
Docker 내장 DNS 서버의 주소이다.

### 9-4. 127.0.0.11의 역할

기존 Linux 실습에서 127.0.0.1은 자기 자신에게
접근하는 Loopback 주소라는 것을 학습하였다.

127.0.0.11 역시 127.0.0.0/8 Loopback 주소 범위에
속하지만, Docker 환경에서는 내장 DNS에서 사용하는
특수한 주소이다.

Docker 내장 DNS는 사용자 정의 네트워크에 연결된
컨테이너의 이름을 해당 네트워크의 IP 주소로
해석해 주는 역할을 수행한다.

외부 도메인에 대한 DNS 요청은 기존에 설정된
외부 DNS 서버로 전달할 수 있다.

이번 실습에서는 기존 DNS 서버 주소인 192.168.65.7이
ExtServers 항목에 남아 있는 것도 확인하였다.

단, 외부 도메인에 대한 DNS 요청 전달 과정까지
직접 테스트한 것은 아니다.

### 9-5. ndots 옵션

resolv.conf에서 다음 옵션이 추가된 것도 확인하였다.

```text
options ndots:0
```

ndots는 DNS 이름에 포함된 점(.)의 개수를 기준으로
검색 도메인을 적용하기 전에 입력한 이름을 그대로
조회할지 결정하는 옵션이다.

ndots:0은 점이 없는 짧은 이름도 먼저
그 이름 자체로 조회하도록 하는 설정이다.

이번 실습에서는 Docker가 자동으로 설정한 값을
확인하였으며 직접 수정하지는 않았다.

## 10. 이름 기반 통신 정상화 확인

### 10-1. 이름 해석 검증

```bash
getent hosts network-server
```

getent는 Get Entries의 줄임말로,
Linux 시스템에서 관리하는 정보의 항목을
조회할 수 있는 명령어이다.

| 구성 | 의미 |
| --- | --- |
| getent | 시스템 데이터베이스 항목 조회 |
| hosts | 호스트 이름과 IP 주소 정보 조회 |
| network-server | 조회할 이름 |

이 명령어를 사용한 이유는 ping이나 curl을 실행하기 전에
이름을 IP 주소로 해석할 수 있는지 별도로 확인하기 위해서이다.

실행 결과:

```text
172.18.0.2    network-server
```

network-server라는 이름이 사용자 정의 네트워크에
할당된 IP 주소로 정상적으로 해석되었다.

getent hosts는 시스템의 이름 해석 설정에 따라
결과를 조회하므로 DNS뿐만 아니라 hosts 파일 등의
정보도 사용할 수 있다.

따라서 getent 결과만으로 DNS 서버에 직접 요청했다는
사실을 단정할 수는 없지만, 이번 실습에서는
네트워크 변경과 resolv.conf의 변경 결과를 함께
확인하여 이름 해석이 가능해진 원인을 분석하였다.

### 10-2. 이름 기반 Ping 테스트

```bash
ping -c 3 network-server
```

실행 결과:

```text
PING network-server (172.18.0.2)

3 packets transmitted, 3 received, 0% packet loss
```

기존에는 이름 해석 오류가 발생하였지만,
사용자 정의 네트워크 연결 이후에는 이름이
172.18.0.2로 해석되며 ICMP 통신도 정상적으로 이루어졌다.

응답 결과에서 network-server.lab-network라는
이름도 확인할 수 있었다.

### 10-3. 이름 기반 HTTP 통신 테스트

```bash
curl -I http://network-server
```

실행 결과:

```text
HTTP/1.1 200 OK
Server: nginx/1.31.11
```

![컨테이너 이름 기반 통신 정상화](images/07-container-name-resolution-success.png)

IP 주소뿐만 아니라 컨테이너 이름을 통해서도
Nginx 서비스에 정상적으로 접근할 수 있게 되었다.

### 10-4. 이름 기반 통신 동작 흐름

```text
network-client
      |
      v
http://network-server 요청
      |
      v
시스템 이름 해석 기능
      |
      v
Docker Embedded DNS
127.0.0.11
      |
      v
network-server -> 172.18.0.2
      |
      v
lab-network를 통한 TCP 통신
      |
      v
Nginx :80
      |
      v
HTTP 200 OK
```

### 10-5. 통신 검증 명령어 비교

| 명령어 | 확인 목적 | 확인할 수 없는 내용 |
| --- | --- | --- |
| getent hosts | 이름 해석 결과 | 대상 서비스의 정상 동작 여부 |
| ping | ICMP 통신 및 도달 가능 여부 | HTTP 서비스 정상 동작 여부 |
| curl | 실제 HTTP 통신 | 시스템 전체 네트워크의 정상 여부 |

이전에는 네트워크 통신을 확인할 때 ping과 curl을
사용하는 정도로 학습하였다.

이번 실습에서는 이름 해석 자체를 별도로 확인할 수 있는
getent 명령어를 추가로 사용하였다.

이를 통해 이름 해석, 네트워크 연결, 애플리케이션 응답을
각각 구분하여 확인할 수 있게 되었다.

## 11. 기존 네트워크 연결 해제 및 최종 검증

### 11-1. 기존 Bridge Network 연결 해제

lab-network에 연결된 이후 정상적으로 통신할 수 있었으나,
기존 bridge 네트워크에도 연결된 상태였다.

사용자 정의 네트워크만으로도 통신할 수 있는지
검증하기 위해 기존 네트워크 연결을 해제하였다.

```bash
exit
```

실행 환경: macOS 터미널

```bash
docker network disconnect bridge network-server
docker network disconnect bridge network-client
```

disconnect는 연결을 해제한다는 의미이다.

명령어 구조:

```text
docker network disconnect NETWORK CONTAINER
```

컨테이너 또는 네트워크 자체를 삭제하는 것이 아니라
해당 컨테이너와 네트워크의 연결 관계를 제거하는
명령어이다.

### 11-2. 기존 컨테이너 실행 상태 확인

```bash
docker ps
```

| Container | Container ID | Status |
| --- | --- | --- |
| network-client | c3ea0dd012c8 | Up 22 minutes |
| network-server | 5f31139df967 | Up 22 minutes |

두 컨테이너 모두 최초 생성했을 때의 ID를
유지하고 있었으며 실행 상태도 유지되었다.

이를 통해 이번 환경에서는 컨테이너를 재생성하거나
재시작하지 않고 네트워크 연결을 변경할 수 있다는
것을 확인하였다.

다만 변경 과정에서 모든 기존 연결이 중단 없이
유지되는지까지 지속적으로 측정한 것은 아니다.

### 11-3. 최종 네트워크 인터페이스 확인

```bash
docker exec -it network-client bash
```

```bash
ip -br addr
```

실행 결과 중 주요 항목:

```text
eth1@if21    UP    172.18.0.3/16
```

기존 eth0 인터페이스와 172.17.0.3 IP 주소가
제거된 것을 확인하였다.

사용자 정의 lab-network에 연결된
eth1 인터페이스만 남아 있었다.

### 11-4. 기본 라우팅 경로 변경 확인

```bash
ip route
```

실행 결과:

```text
default via 172.18.0.1 dev eth1

172.18.0.0/16 dev eth1 proto kernel scope link src 172.18.0.3
```

기존 bridge 네트워크 연결을 해제한 이후
기본 게이트웨이도 lab-network의 게이트웨이인
172.18.0.1로 변경되었다.

### 11-5. 최종 이름 해석 및 HTTP 통신 확인

```bash
getent hosts network-server
```

실행 결과:

```text
172.18.0.2    network-server
```

```bash
curl -I http://network-server
```

실행 결과:

```text
HTTP/1.1 200 OK
Server: nginx/1.31.11
```

![사용자 정의 네트워크 최종 통신 검증](images/08-final-network-verification.png)

기존 기본 Bridge Network 연결을 해제한 이후에도
사용자 정의 네트워크를 통한 이름 해석과
HTTP 통신이 정상적으로 이루어졌다.

### 11-6. 최종 실습 결과

| 항목 | 변경 전 | 최종 변경 후 |
| --- | --- | --- |
| Network | bridge | lab-network |
| Network CIDR | 172.17.0.0/16 | 172.18.0.0/16 |
| Server IP | 172.17.0.2 | 172.18.0.2 |
| Client IP | 172.17.0.3 | 172.18.0.3 |
| Client Interface | eth0 | eth1 |
| Gateway | 172.17.0.1 | 172.18.0.1 |
| DNS Server | 192.168.65.7 | 127.0.0.11 |
| 이름 기반 통신 | 실패 | 성공 |
| 이름 기반 HTTP 응답 | 이름 해석 실패 | 200 OK |
| 컨테이너 ID | 최초 ID | 유지 |

## 12. 추가 학습 및 개념 정리

### 12-1. Docker Bridge Network

Bridge는 여러 네트워크 인터페이스를 연결하여
같은 네트워크에서 통신할 수 있도록 하는 기능이다.

Docker에서는 소프트웨어 기반의 가상 Bridge를
사용하여 컨테이너를 연결한다.

Linux의 기본 Docker Bridge는 일반적으로
docker0이라는 인터페이스를 사용한다.

```text
Docker Host
┌─────────────────────────────┐
│ docker0 (Virtual Bridge)    │
│           │                 │
│     +-----+-----+           │
│     │           │           │
│ Container A  Container B    │
└─────────────────────────────┘
```

각 컨테이너는 가상 네트워크 인터페이스를 통해
Bridge에 연결된다.

같은 Docker Bridge에 연결된 컨테이너는
설정에 따라 서로 통신할 수 있다.

### 12-2. Network Namespace와 veth

Network Namespace는 Linux에서 네트워크 자원을
논리적으로 분리하기 위한 기능이다.

각 컨테이너는 일반적인 Bridge Network 환경에서
독립적인 Network Namespace를 사용한다.

따라서 각 컨테이너가 독립적인 IP 주소,
네트워크 인터페이스, 라우팅 테이블, 포트 등을
사용할 수 있다.

veth는 Virtual Ethernet의 줄임말로,
서로 연결된 가상 네트워크 인터페이스 쌍을 의미한다.

일반적으로 한쪽은 컨테이너의 Network Namespace에,
다른 한쪽은 호스트의 Bridge에 연결되어
네트워크 통신을 가능하게 한다.

```text
Docker Host
    |
Virtual Bridge
    |
veth (Host side)
    |
veth (Container side)
    |
Container Network Namespace
    |
eth0
```

이번 실습에서 확인한 eth0@if18과 eth1@if21의
표시는 가상 인터페이스와 연결된 상대 인터페이스의
인덱스와 관련된 정보이다.

veth 쌍을 호스트에서 직접 조회한 것은 아니며,
컨테이너 인터페이스가 구성되는 방식을 이해하기 위한
추가 학습 내용이다.

### 12-3. 기본 Bridge와 사용자 정의 Bridge 비교

| 구분 | Default Bridge | User-defined Bridge |
| --- | --- | --- |
| 생성 방식 | Docker의 기본 네트워크 | 사용자가 생성 |
| 동일 네트워크 IP 통신 | 가능 | 가능 |
| 자동 이름 해석 | 기본 미지원 | 지원 |
| 네트워크 분리 | 기본 네트워크 공유 | 목적별 네트워크 구성 가능 |
| 네트워크 설정 관리 | 기본 설정 사용 | 네트워크별 설정 가능 |

두 네트워크 모두 동일한 bridge 드라이버를 사용하지만,
사용자 정의 Bridge에서는 자동 이름 해석과
네트워크별 구성이 가능하다는 차이가 있다.

컨테이너를 생성할 때부터 네트워크를 지정할 수도 있다.

```bash
docker run -d --name example-server \
  --network lab-network \
  nginx:latest
```

이번 실습에서는 기존 장애 상황을 먼저 재현한 뒤
실행 중인 컨테이너를 연결하기 위해
docker network connect 명령어를 사용하였다.

### 12-4. NAT와 IP Masquerade

NAT는 Network Address Translation의 약자로,
네트워크 통신 과정에서 IP 주소를 변환하는 기능이다.

Docker Bridge Network에서는 컨테이너가 외부로
통신할 때 IP Masquerade를 사용할 수 있다.

```text
Container Private IP
        |
        v
Docker Host
Source IP 변환
        |
        v
External Network
```

같은 Bridge Network 내부에서 컨테이너끼리 통신하는 것과
컨테이너가 외부 네트워크로 통신하는 것은
서로 다른 상황이다.

이번 실습에서는 컨테이너 간 통신을 분석하였으며,
NAT 동작이나 외부 네트워크 패킷을 직접 추적하지는 않았다.

### 12-5. 포트 매핑과 컨테이너 간 통신

이전 실습에서는 호스트에서 Nginx에 접근하기 위해
다음과 같은 포트 매핑을 사용하였다.

```bash
-p 8080:80
```

이번 실습에서는 포트 매핑을 설정하지 않았음에도
Nginx에 접근할 수 있었다.

두 컨테이너가 동일한 Bridge Network에
연결되어 있기 때문이다.

```text
호스트에서 컨테이너로 접근하는 기존 실습

Host :8080
    |
Port Mapping
    |
Nginx :80
```

```text
동일 Docker Network 내부 통신

network-client
    |
Docker Bridge Network
    |
network-server :80
```

docker ps에서 Nginx 컨테이너의 PORTS에
80/tcp만 표시되어 있었다.

이는 이미지에서 컨테이너의 포트가 노출 대상으로
정의되어 있다는 의미이며, 호스트의 80번 포트로
매핑되었다는 의미는 아니다.

호스트 포트 매핑이 없어도 Nginx가 해당 포트에서
실제로 요청을 수신하고 있다면 동일한 네트워크의
다른 컨테이너에서 접근할 수 있다.

### 12-6. AWS 네트워크와 연관 지어 이해

Docker 네트워크를 학습하면서 이전에 공부한
AWS 네트워크 개념과 연결하여 정리하였다.

| Docker 및 Linux 개념 | AWS 관련 개념 |
| --- | --- |
| Bridge Network의 주소 범위 | VPC 및 Subnet의 CIDR |
| 컨테이너 Network Interface | ENI |
| 라우팅 테이블 | VPC Route Table |
| DNS 이름 해석 | Route 53 및 VPC Resolver |
| IP Masquerade | NAT를 통한 주소 변환 |

ENI는 Elastic Network Interface의 약자이다.

이번 실습에서 컨테이너에 네트워크를 추가하였을 때
새로운 인터페이스와 IP 주소가 생기는 것을 확인하였다.

이를 EC2에 여러 네트워크 인터페이스를 연결하는
개념과 연관 지어 이해할 수 있었다.

다만 Docker Bridge Network와 AWS VPC의
구현 방식, 관리 범위 및 보안 구조는 서로 다르다.

동일한 기술이라는 의미가 아니라 IP 주소 할당,
네트워크 연결, 라우팅, 이름 해석이라는 공통적인
네트워크 원리를 중심으로 비교하였다.

### 12-7. Kubernetes와 연관 지어 이해

Kubernetes 환경에서도 Pod의 IP 주소는
Pod가 삭제되거나 재생성되면서 변경될 수 있다.

따라서 애플리케이션에서 특정 Pod의 IP 주소를
직접 사용하는 것보다 Service를 통해 통신하는
방식이 관리에 유리하다.

일반적인 ClusterIP Service는 안정적인 서비스 IP를
제공하며, CoreDNS를 통해 서비스 이름을 해석할 수 있다.

```text
Docker 사용자 정의 네트워크

Client Container
        |
Docker Embedded DNS
        |
Server Container IP
```

```text
Kubernetes 환경

Client Pod
        |
CoreDNS
        |
Service 이름 및 ClusterIP 확인
        |
Service 트래픽 전달
        |
Backend Pod
```

Docker 내장 DNS는 같은 네트워크의 컨테이너 이름을
해당 컨테이너의 IP 주소로 해석한다.

Kubernetes의 일반적인 Service는 DNS 이름과
안정적인 접근 지점을 제공하며 여러 Backend Pod로
트래픽을 전달할 수도 있다는 차이가 있다.

이번 실습을 통해 이전에 학습했던 Kubernetes Service와
CoreDNS의 필요성을 네트워크 및 이름 해석 관점에서
다시 이해할 수 있었다.

## 13. 장애 분석 명령어 복습

| 확인하고자 하는 내용 | 사용할 명령어 |
| --- | --- |
| 컨테이너가 실행 중인가? | docker ps |
| Docker 네트워크 목록은? | docker network ls |
| 어떤 컨테이너가 네트워크에 연결되어 있는가? | docker network inspect |
| 내 IP 주소는 무엇인가? | ip addr |
| IP 주소만 간략하게 확인하려면? | ip -br addr |
| 패킷은 어떤 경로로 전달되는가? | ip route |
| 상대방에게 ICMP 통신이 가능한가? | ping |
| 실제 HTTP 서비스가 동작하는가? | curl -I |
| 어떤 DNS 서버를 사용하는가? | cat /etc/resolv.conf |
| 이름이 직접 매핑되어 있는가? | cat /etc/hosts |
| 특정 이름이 어떤 IP로 해석되는가? | getent hosts |
| 실행 중인 컨테이너를 네트워크에 연결하려면? | docker network connect |
| 특정 네트워크 연결을 해제하려면? | docker network disconnect |

### 명령어 선택 기준

네트워크 장애가 발생했다고 해서 모든 명령어를
정해진 순서대로 실행하는 것이 아니라
현재 확인해야 하는 정보에 맞춰 명령어를
선택하는 것이 중요하다.

이번 실습에서는 다음과 같은 방식으로
장애 원인의 범위를 좁혔다.

```text
컨테이너 실행 상태 확인
        |
        v
네트워크 연결 및 IP 주소 확인
        |
        v
IP 기반 통신 테스트
        |
        v
HTTP 서비스 응답 확인
        |
        v
이름 기반 통신 결과와 비교
        |
        v
DNS 및 이름 해석 설정 확인
        |
        v
원인에 맞는 네트워크 설정 변경
        |
        v
동일한 테스트를 통해 정상화 검증
```

## 14. 면접 대비 복습

### Q1. IP 주소로는 통신이 되는데 이름으로 통신할 수 없다면?

IP 주소를 통한 통신 결과를 확인하여
네트워크 연결 자체에 문제가 있는지 구분한다.

IP 주소로 정상적인 HTTP 응답을 받을 수 있지만
이름으로 접근할 수 없다면 DNS 및 이름 해석 문제를
우선적으로 확인할 수 있다.

getent hosts, /etc/resolv.conf, /etc/hosts 등을
사용하여 이름 해석 관련 정보를 확인한다.

### Q2. 기본 Bridge와 사용자 정의 Bridge의 차이는?

두 네트워크 모두 같은 Docker 호스트에서
컨테이너 간 통신을 지원한다.

다만 기본 Bridge는 별도의 설정 없이
컨테이너 이름을 자동으로 해석할 수 없으며,
사용자 정의 Bridge는 Docker의 내장 DNS를 통해
컨테이너 이름으로 통신할 수 있다.

### Q3. Docker의 127.0.0.11은 무엇인가?

Docker 사용자 정의 네트워크에서 사용하는
내장 DNS 서버의 주소이다.

같은 네트워크에 연결된 컨테이너 이름을
해당 IP 주소로 해석하며, 외부 DNS 요청의 전달도
지원한다.

### Q4. 컨테이너 사이에서 통신하려면 반드시 포트 매핑이 필요한가?

필요하지 않다.

같은 Bridge Network에 연결된 컨테이너끼리는
내부 IP 주소 또는 해석 가능한 컨테이너 이름을 사용하여
상대 컨테이너가 수신 중인 포트로 직접 접근할 수 있다.

포트 매핑은 주로 호스트 측에서 컨테이너의 포트에
접근할 수 있도록 연결하는 경우에 사용한다.

### Q5. Ping이 성공하면 서비스가 정상이라고 판단할 수 있는가?

그렇지 않다.

ping은 ICMP 통신 여부를 확인하는 명령어이며,
웹 서버의 HTTP 응답이나 특정 TCP 포트의 동작 여부까지
보장하지 않는다.

웹 서비스가 정상적으로 동작하는지 확인하려면
curl 등을 통해 실제 HTTP 요청을 보내야 한다.

### Q6. getent hosts와 ping은 어떤 차이가 있는가?

getent hosts는 시스템의 이름 해석 기능을 통해
호스트 이름과 IP 주소 정보를 조회하는 명령어이다.

ping은 이름 해석이 필요한 경우 해석을 수행한 후
실제로 ICMP 요청을 전송하고 응답 여부를 확인한다.

따라서 이름 해석 문제만 별도로 확인하기 위해서는
getent hosts를 사용할 수 있다.

### Q7. 컨테이너를 실행 중인 상태에서 네트워크를 변경할 수 있는가?

Docker는 network connect와 network disconnect를
통해 실행 중인 컨테이너의 네트워크 연결을
변경할 수 있다.

이번 실습에서도 컨테이너 ID와 실행 상태를 유지하면서
새로운 네트워크에 연결하고 기존 네트워크 연결을
해제하였다.

다만 기존 연결에 영향을 줄 수 있으므로 운영 환경에서는
트래픽과 서비스 의존성을 확인한 뒤 변경해야 한다.

### Q8. IP 주소 대신 이름으로 통신하는 이유는 무엇인가?

컨테이너가 재생성되거나 네트워크 구성이 변경되면
IP 주소도 변경될 수 있기 때문이다.

이름 해석 기능을 이용하면 애플리케이션에서
특정 IP 주소를 직접 관리하는 부담을 줄일 수 있다.

### Q9. /etc/hosts와 DNS 서버의 차이는 무엇인가?

/etc/hosts는 이름과 IP 주소의 매핑을
로컬 파일에서 직접 관리하는 방식이다.

DNS는 이름에 대한 정보를 DNS 서버에 요청하여
해석하는 방식이다.

hosts 파일은 단순하지만 IP 변경 시 수동으로
수정해야 하며, DNS를 이용하면 이름 정보를
별도로 관리할 수 있다.

### Q10. 이번 장애의 원인은 무엇이었는가?

두 컨테이너는 동일한 기본 Bridge Network에
연결되어 있었고 IP 기반의 HTTP 통신은 정상이었다.

그러나 기본 Bridge Network에서는 컨테이너 이름을
자동으로 해석할 수 없었기 때문에 이름 기반 요청이
실패하였다.

사용자 정의 Bridge Network를 생성하고 기존 컨테이너를
연결하여 Docker 내장 DNS를 통한 이름 해석이
가능하도록 해결하였다.

## 15. 실습을 통해 배운 점

- 컨테이너는 독립적인 네트워크 인터페이스와
  IP 주소 및 라우팅 테이블을 가질 수 있다.
- 동일한 Bridge Network 내부에서는 별도의
  호스트 포트 매핑 없이 컨테이너 간 통신이 가능하다.
- 네트워크 통신 성공과 애플리케이션의 정상 동작은
  서로 구분해서 확인해야 한다.
- IP 주소를 통한 통신은 정상이어도
  DNS 이름 해석에 문제가 발생할 수 있다.
- 사용자 정의 Bridge Network에서는 Docker 내장 DNS를
  통해 컨테이너 이름을 해석할 수 있다.
- 실행 중인 컨테이너에 네트워크를 추가할 수 있으며,
  인터페이스와 IP 주소가 함께 추가되는 것을 확인하였다.
- 기존 네트워크 연결을 해제했을 때 인터페이스가
  제거되고 기본 게이트웨이도 변경되는 것을 확인하였다.

이번 실습에서는 단순히 통신 실패를 해결하는 것보다,
통신이 실패한 지점을 구분하는 방법을 공부하는 데
중점을 두었다.

이름 해석, 네트워크 연결, 애플리케이션 응답은
서로 다른 검증 대상이라는 것을 확인했다

처음 접하는 명령어를 사용하면서 각 명령어가
어떤 정보를 확인하기 위한 것인지 함께 정리함
