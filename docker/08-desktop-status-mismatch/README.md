# Docker Desktop Status Mismatch

## 1. 장애 상황

Kubernetes 실습 환경을 구성하기 위해 Docker Desktop을
실행하려 했으나 앱 화면이 나타나지 않았다.

macOS 상단 메뉴 막대에도 Docker 아이콘이 표시되지 않았으며,
터미널에서 앱 실행을 시도했지만 동일한 문제가 발생했다.

```bash
open -a Docker
docker desktop status
```

![Desktop Stopped](images/01-desktop-stopped.png)

Docker Desktop의 상태는 stopped로 표시되었다.

## 2. 이상 현상 확인

Docker Desktop이 종료된 상태라면 Docker Engine에도
연결할 수 없을 것이라고 생각했다.

하지만 아래 명령어는 정상적으로 실행되었다.

```bash
docker images
```

![Engine Responsive](images/02-engine-responsive.png)

Desktop은 stopped 상태인데 이미지 조회가 가능한 이유를
확인하기 위해 연결 대상과 Engine 상태를 확인했다.

## 3. 장애 분석

### Docker Context 확인

Docker Desktop이 아닌 다른 Docker Engine에 연결되어
있을 가능성을 확인했다.

```bash
docker context ls
```

![Docker Context](images/03-docker-context.png)

현재 선택된 Context는 desktop-linux였으며,
Docker Desktop의 Unix Domain Socket에 연결되어 있었다.

Docker Context는 Docker CLI가 어떤 Engine에
연결할지 관리하는 설정이다.

### Docker Engine 응답 확인

```bash
docker info --format 'Name={{.Name}} OS={{.OperatingSystem}}'
docker desktop status
```

![Status Mismatch](images/04-status-mismatch.png)

확인 결과:

- Engine Name: docker-desktop
- OperatingSystem: Docker Desktop
- Desktop Status: stopped

Docker Desktop의 Engine은 정상적으로 응답했지만
Desktop의 관리 상태는 stopped로 표시되고 있었다.

이를 통해 Engine 전체가 종료된 상황이 아니라
Desktop의 실행 또는 상태 관리에 문제가 발생한 것으로 판단했다.

정확한 내부 장애 원인까지는 로그 분석을 진행하지 않아
확인하지 못했다.

## 4. 장애 해결

이미지 조회가 가능하고 Engine이 응답하는 상태였으므로
재설치나 초기화 대신 재시작을 시도했다.

```bash
docker desktop restart
docker desktop status
```

![Desktop Restarted](images/05-desktop-restarted.png)

재시작 후 Desktop의 상태가 running으로 변경되었다.

![Dashboard Recovered](images/06-dashboard-recovered.png)

Docker Desktop GUI와 상단 메뉴 막대 아이콘도
정상적으로 복구되었다.

## 5. 학습 내용

Docker Desktop이 stopped로 표시되는데도 Docker 명령어가
실행되는 이유에 대해 알아보았다.

Docker는 Client-Server 구조로 동작하며,
Docker CLI는 GUI가 아닌 Docker Engine과 통신한다.

| 구성 요소 | 역할 |
|---|---|
| Docker CLI | 사용자 명령어 전달 |
| Docker Context | 연결할 Engine 지정 |
| Docker Socket | CLI와 Engine 간 통신 |
| Docker Engine | 이미지 및 컨테이너 관리 |
| Docker Desktop | Docker 실행 환경 및 관리 기능 제공 |

관리 화면에 표시되는 상태와 실제 서비스의 동작 상태가
일치하지 않을 수 있다는 것을 확인했다.

따라서 장애 발생 시 상태 정보만으로 서비스가
종료되었다고 판단하지 않고 실제 응답 여부와 연결 대상을
함께 확인해야 한다.

또한 재시작 후 복구된 Dashboard에서 지원이 종료된
Docker Desktop 버전이라는 경고를 확인했다.

버전 문제가 이번 장애의 직접적인 원인인지는 확인하지 못했지만,
안정적인 실습 환경을 위해 업데이트할 필요가 있다고 판단했다.

Docker Desktop 4.57.0에서 발생한 장애이며,
복구 이후 지원 종료 경고를 확인했다.
