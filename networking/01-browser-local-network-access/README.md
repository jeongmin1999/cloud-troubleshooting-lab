# macOS Chrome에서 Nginx 접속 불가

## 실습 환경

- Host: macOS (ARM64)
- VMware Fusion (NAT)
- Ubuntu Server 24.04 LTS
- Nginx

## 문제 상황

Nginx 설치 후 Chrome에서 VM의 IP로 접속했으나
ERR_ADDRESS_UNREACHABLE 오류 발생.

![Nginx 접속 오류](images/01.%20ERR_ADDRESS_UNREACHABLE_nginx.png)

## 원인 파악 과정

### 1. Nginx 실행 상태 확인

```bash
systemctl status nginx
```

- active (running) 상태로 정상 실행 중인 것을 확인.

### 2. 포트 상태 확인

```bash
sudo ss -lntp
```

- Nginx의 80번 포트가 LISTEN 상태인 것을 확인.

### 3. Ubuntu 내부에서 접속 확인

```bash
curl -I http://127.0.0.1
```

- HTTP 200 OK 응답 확인.

### 4. Mac 터미널에서 접속 확인

```bash
curl -I http://172.16.184.128
```

- HTTP 200 OK 응답 확인.
- 서버와 VM 네트워크보다는 브라우저 문제일 가능성이 높다고 판단.

### 5. macOS 로컬 네트워크 권한 확인

시스템 설정 → 개인정보 보호 및 보안 → 로컬 네트워크

- Chrome의 로컬 네트워크 접근 권한이 비활성화되어 있었음.

![로컬 네트워크 접근 비활성화](images/02-1.%20Local_network_deny.png)

## 해결

Chrome의 로컬 네트워크 접근 권한을 활성화.

![로컬 네트워크 접근 활성화](images/02-2.%20Local_network_access.png)

권한을 활성화한 직후에도 접속되지 않았으나,
이후 브라우저에서 Nginx 기본 페이지 정상 접속 확인.

![Nginx 정상 접속](images/03.%20Welcome%20to%20nginx%21.png)

## 배운 점

브라우저에서 접속이 안 된다고 해서 반드시
서버나 방화벽에 문제가 있는 것은 아니다.

서버 상태, 포트, 서버 내부 요청과 클라이언트 요청 결과를
비교하면서 장애 범위를 좁혀갈 수 있었다.
