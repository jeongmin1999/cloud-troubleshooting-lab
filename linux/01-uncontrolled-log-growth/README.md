# 비정상적인 로그 파일 증가

## 실습 환경

- SadServers - [Saint John](https://sadservers.com/scenario/saint-john)
- OS: Debian 11
- 난이도: Easy
- 실습일: 2026-12-24

## 문제 상황

불필요한 테스트 프로그램이 /var/log/bad.log 파일에
지속적으로 로그를 기록하면서 디스크 공간을 소모하고 있다.

로그 파일을 삭제하지 않고 해당 프로그램을 찾아
종료해야 한다.

## 원인 분석

### 1. 로그 실시간 확인

```bash
tail -f /var/log/bad.log
```

![로그 증가](images/01-log-growth.png)

### 2. 파일을 사용하는 프로세스 확인

```bash
sudo lsof /var/log/bad.log
```

- 프로세스: badlog.py
- PID: 591
- 실행 사용자: admin
- FD: 3w (쓰기 전용)

![파일 사용 프로세스 확인](images/02-lsof.png)

### 3. 프로세스 상세 정보 확인

```bash
ps -fp 591
```

Python으로 실행 중인 프로그램의 경로를 확인했다.

`/home/admin/badlog.py`

![프로세스 상세 정보](images/03-process-info.png)

### 4. 프로그램 내용 확인

```bash
cat /home/admin/badlog.py
```

while True 반복문을 통해 약 0.3초마다
로그를 기록하는 구조였다.

별도의 종료 조건이 없어 로그 파일의 크기가
계속 증가하는 것이 원인이었다.

![프로그램 코드 확인](images/04-source-code.png)

## 해결

- 종료 및 정상화 검증 후 작성 예정.

## 배운 점

특정 파일을 사용하고 있는 프로세스를 찾을 때
lsof 명령어를 활용할 수 있다는 것을 알게 됐다.

lsof로 PID를 확인하고 ps로 프로세스의 실행 정보를
조회하여 장애 원인을 추적할 수 있었다.
