# macOS Chrome에서 Nginx 접속 불가

## 실습 환경
- Host: macOS (ARM64)
- VMware Fusion / NAT
- Ubuntu Server 24.04 LTS
- Nginx

## 문제 상황
Nginx 설치 후 Chrome에서 VM의 IP로 접속했으나
ERR_ADDRESS_UNREACHABLE 오류 발생.

## 원인 파악 과정
1. systemctl status nginx
   - Nginx 서비스가 정상 실행 중인 것을 확인.

2. sudo ss -lntp
   - 80번 포트가 LISTEN 상태인 것을 확인.

3. Ubuntu 내부에서 curl 요청
   - HTTP 200 OK 응답 확인.

4. Mac 터미널에서 curl 요청
   - HTTP 200 OK 응답 확인.
   - 서버와 VM 네트워크보다는 브라우저 문제로 판단.

5. macOS 로컬 네트워크 권한 확인
   - Chrome의 접근 권한이 비활성화되어 있었음.

## 해결
Chrome의 로컬 네트워크 접근 권한을 활성화.
이후 브라우저에서 Nginx 기본 페이지 접속 확인.

## 배운 점
브라우저에서 접속이 안 된다고 해서 반드시
서버나 방화벽에 문제가 있는 것은 아니다.

서버 상태, 포트, 클라이언트의 요청 결과를
비교하면서 장애 범위를 좁혀갈 수 있었다.

