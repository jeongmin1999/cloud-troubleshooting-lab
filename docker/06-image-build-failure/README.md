# Docker 이미지 빌드 실패 — Build Context 경로 오류

## 1. 실습 개요

Dockerfile을 직접 작성하고 이미지를 빌드하는 과정에서
Build Context 설정으로 인해 발생하는 COPY 오류를 재현하였다.

Dockerfile의 위치와 Build Context의 차이를 이해하고,
빌드 오류를 분석하여 해결하는 것을 목적으로 진행하였다.

## 2. 실습 환경

- Host OS: macOS (ARM64)
- Docker Desktop
- Base Image: nginx:latest
- Custom Image: nginx-build-lab:1.0

## 3. Dockerfile 작성

```dockerfile
FROM nginx:latest

COPY html/index.html /usr/share/nginx/html/index.html
```

기존 Nginx 이미지를 기반으로 직접 작성한 HTML 파일을
이미지에 포함하도록 구성하였다.

- FROM: 기반 이미지 지정
- COPY: 빌드에 필요한 파일을 이미지 내부로 복사

Nginx 이미지에 기존 ENTRYPOINT와 CMD가 설정되어 있으므로
별도의 실행 명령어는 작성하지 않았다.

![Dockerfile 및 파일 구성](images/01-dockerfile-and-build-files.png)

## 4. 장애 재현

```bash
docker build -t nginx-build-lab:1.0 -f Dockerfile ./html
```

- -t (Tag): 이미지 이름 및 태그 지정
- -f (File): 사용할 Dockerfile 지정
- ./html: Build Context 경로 지정

Build Context를 ./html로 지정하여 의도적으로
빌드 실패 상황을 재현하였다.

다음과 같은 오류가 발생하였다.

```text
failed to compute cache key
failed to calculate checksum
"/html/index.html": not found
```

```bash
docker image ls nginx-build-lab
```

이미지 목록에서도 해당 이미지가 생성되지 않은 것을 확인하였다.

![이미지 빌드 실패](images/02-image-build-failed.png)

## 5. 원인 분석 및 해결

```bash
pwd
ls -l ./html/index.html
```

파일이 실제로 존재하는지 확인한 결과,
147바이트 크기의 index.html 파일이 정상적으로 존재하였다.

Build Context는 Docker가 이미지 빌드 과정에서
접근할 수 있는 파일의 범위를 의미한다.

COPY의 원본 경로는 Dockerfile의 위치가 아닌
Build Context를 기준으로 해석된다.

```text
실제 파일: html/index.html
잘못된 조회 경로: html/html/index.html
```

파일이나 Dockerfile 자체의 문제가 아닌
Build Context 경로 설정이 원인이었다.

따라서 Dockerfile을 수정하지 않고 빌드 명령어의
마지막 인자를 현재 디렉토리(.)로 변경하였다.

```bash
docker build -t nginx-build-lab:1.0 -f Dockerfile .
docker image ls nginx-build-lab
```

빌드가 정상적으로 완료되었으며 이미지가 생성되었다.

![Build Context 수정 및 빌드 성공](images/03-build-context-fixed.png)

## 6. 이미지 생성 이력 확인

```bash
docker history nginx-build-lab:1.0 | head -n 5
docker history nginx:latest | head -n 5
```

docker history를 사용하여 기존 이미지와 직접 생성한
이미지의 구성 이력을 비교하였다.

출력 내용이 많아 파이프(|)와 head -n 5를 사용하여
처음 5줄만 조회하였다.

| 항목 | 기반 이미지 | 직접 빌드한 이미지 |
| --- | --- | --- |
| Image ID | d7651a0bea49 | ddb51db1f32d |
| Disk Usage | 262MB | 259MB |
| Content Size | 65.2MB | 62.3MB |
| HTML COPY 이력 | 없음 | 존재 |

직접 빌드한 이미지에서 COPY 명령어와 관련된
24.6kB 크기의 계층이 추가된 것을 확인하였다.

기존 이미지보다 전체 표시 크기가 작게 나타났지만,
정확한 원인까지 분석하지는 않았다.

![이미지 계층 비교](images/04-image-layer-analysis.png)

## 7. 정상 동작 검증

```bash
docker run -d --name nginx-build-test \
  -p 127.0.0.1:8080:80 \
  nginx-build-lab:1.0
```

```bash
docker ps
curl -I http://localhost:8080
curl http://localhost:8080
```

curl -I를 통해 HTTP 응답 상태를 확인하고,
일반 curl을 사용하여 직접 작성한 HTML 내용이
실제로 반환되는지 확인하였다.

```text
HTTP/1.1 200 OK
Content-Length: 147
```

```html
<h1>Docker Image Build Success</h1>
```

빌드 성공뿐만 아니라 이미지에 포함시킨 파일이
정상적으로 제공되는 것까지 확인하였다.

![컨테이너 실행 및 HTTP 검증](images/05-custom-image-running-success.png)

## 8. 추가 실습 — Build Cache

동일한 이미지를 다시 빌드하여 빌드 캐시의
재사용 여부를 확인하였다.

```bash
docker build -t nginx-build-lab:1.0 .
docker build --no-cache -t nginx-build-lab:1.0 .
```

| 항목 | 일반 빌드 | --no-cache |
| --- | --- | --- |
| COPY 단계 | CACHED | 재실행 |
| 빌드 시간 | 0.1초 | 0.1초 |

HTML 파일 하나를 복사하는 단순한 빌드이므로
실제 소요 시간에는 차이가 없었다.

--no-cache를 사용했음에도 FROM 단계에는
CACHED가 표시되었다.

이를 통해 빌드 캐시를 사용하지 않는 것과
기반 이미지를 새로 다운로드하는 것은
서로 다른 개념이라는 것을 확인하였다.

![빌드 캐시 비교](images/06-build-cache-comparison.png)

## 9. 실습을 통해 배운 점

- Dockerfile의 위치와 Build Contextd의 개념 확인
- COPY 오류 발생 시 파일의 실제 존재 여부뿐만 아니라
  빌드 컨텍스트 경로도 확인해야 한다.
- 기존 이미지의 설정과 계층을 상속받아 새로운 이미지를
  구성
- 이미지 빌드 성공 이후 실제 컨테이너 실행과 서비스
  응답까지 확인


이번 실습을 통해COPY 오류가 발생했을 때
Dockerfile뿐만 아니라 빌드 명령어의 실행 경로와
Build Context 설정도 확인해야 한다는 것을 학습하였다.
