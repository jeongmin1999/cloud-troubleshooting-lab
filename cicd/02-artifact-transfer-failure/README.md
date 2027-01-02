# GitHub Actions Job 간 Artifact 전달 실패.

- 실습일: 2026.12.27
- 출처: Self-Lab
- 실습 환경: GitHub Actions, Ubuntu Runner
- 실습 저장소: [cicd-playground](https://github.com/jeongmin1999/cicd-playground)

## 실습 구성

Build Job에서 압축 파일을 생성하고
Verify Job에서 해당 파일을 검증하도록 Workflow를 구성함.

실제 애플리케이션 빌드 대신 셸 스크립트를 압축하여
빌드 산출물이 생성되는 상황을 재현함.

### 기존 Workflow

```yaml
name: Artifact CI

on:
  push:
    branches:
      - main

jobs:
  build:
    runs-on: ubuntu-latest

    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Build package
        run: |
          mkdir -p dist
          tar -czf dist/app.tar.gz scripts/healthcheck.sh
          ls -l dist

  verify:
    needs: build
    runs-on: ubuntu-latest

    steps:
      - name: Verify package
        run: tar -tzf dist/app.tar.gz
```

## 문제 상황

Build Job은 정상적으로 완료되었으나
Verify Job에서 압축 파일을 찾지 못하여 Workflow 실패.

![Workflow 실패](images/01-workflow-failed.png)

## 원인 파악 과정

### 1. Build Job 실행 로그 확인

```bash
mkdir -p dist
tar -czf dist/app.tar.gz scripts/healthcheck.sh
ls -l dist
```

![Build 성공](images/02-build-package-success.png)

Build package 단계에서 app.tar.gz 파일이
정상적으로 생성된 것을 확인함.

- 파일명: app.tar.gz
- 파일 크기: 174 Bytes
- 소유자: runner
- 파일 권한: 644

빌드 산출물 생성 자체에는 문제가 없는 것으로 판단.

### 2. Verify Job 오류 확인

```bash
tar -tzf dist/app.tar.gz
```

![Verify 실패](images/03-verify-package-failed.png)

```text
tar (child): dist/app.tar.gz: Cannot open: No such file or directory
Error: Process completed with exit code 2.
```

Build Job에서는 해당 파일이 존재했지만
Verify Job에서는 파일을 찾을 수 없는 상태였음.

### 3. Job 실행 환경 확인

GitHub-hosted Runner는 각 Job마다 별도의 실행 환경을 생성함.

같은 Job 내부의 Step은 파일 시스템을 공유하지만
서로 다른 Job은 파일 시스템을 공유하지 않음.

기존 Workflow에는 needs: build가 설정되어 있었으나,
이는 Job 간 실행 순서와 의존성을 지정하는 설정이며
빌드 산출물을 전달하는 기능은 아님.

## 장애 원인

- Build Job과 Verify Job의 Runner 실행 환경 분리
- Job 간 빌드 산출물 전달 설정 누락

## 해결

GitHub Actions의 Artifact 기능을 이용하여
Build Job에서 생성한 압축 파일을 Verify Job으로 전달하도록 구성함.

### 1. Build Job에 Artifact 업로드 추가

```yaml
      - name: Upload package
        uses: actions/upload-artifact@v4
        with:
          name: app-package
          path: dist/app.tar.gz
```

Build Runner에서 생성한 압축 파일을
GitHub의 Artifact 저장소에 업로드하도록 설정함.

### 2. Verify Job에 Artifact 다운로드 추가

```yaml
      - name: Download package
        uses: actions/download-artifact@v5
        with:
          name: app-package
          path: dist
```

Verify Runner에서 동일한 이름의 Artifact를 다운로드하고
dist 디렉토리에 저장하도록 설정함.

다운로드가 완료된 후 압축 파일을 검증할 수 있도록
Download package를 Verify package보다 앞에 배치함.

![Workflow 설정 수정](images/04-workflow-config-fixed.png)

### 변경 후 실행 구조

```text
Build Job (Runner A)
    |
    | app.tar.gz 생성
    |
    v
Upload Artifact
    |
    v
GitHub Artifact Storage
    |
    v
Download Artifact
    |
    v
Verify Job (Runner B)
    |
    v
app.tar.gz 검증
```

## 해결 결과

### 1. Artifact 업로드 확인

![Artifact 업로드 성공](images/05-upload-package-success.png)

Build Job에서 app-package Artifact가
정상적으로 업로드된 것을 확인함.

DeprecationWarning이 출력되었으나
Artifact 업로드와 Job 실행은 성공함.

### 2. Artifact 다운로드 확인

![Artifact 다운로드 성공](images/06-download-package-success.png)

Verify Job의 Download package 단계가
정상적으로 완료된 것을 확인함.

### 3. 압축 파일 검증

```bash
tar -tzf dist/app.tar.gz
```

![압축 파일 검증 성공](images/07-verify-package-success.png)

```text
scripts/healthcheck.sh
```

Verify Runner에서도 압축 파일에 접근할 수 있으며
아카이브 내부의 파일 목록을 정상적으로 조회함.

### 4. 최종 Workflow 상태 확인

![Workflow 실행 성공](images/08-workflow-success.png)

- Build Job: Success
- Verify Job: Success

Job을 하나로 합치지 않고 기존 실행 구조를 유지하면서
Artifact 전달 기능을 추가하여 장애를 해결함.

## 배운 점

### 1. Job과 Step의 실행 환경

같은 Workflow에 정의된 Job이라도 서로 다른 Runner에서
실행되기 때문에 파일 시스템을 자동으로 공유하지 않는다.

반면 같은 Job 내부의 Step은 실행 환경과 파일 시스템을 공유한다.

### 2. Job과 Step의 실행 순서

| 구분 | 기본 실행 방식 | 순서 지정 방법 |
| --- | --- | --- |
| Job | 병렬 실행 가능 | needs |
| Step | 순차 실행 | 작성 순서 |
| run 내부 명령어 | 순차 실행 | 작성 순서 |

Job은 YAML에 작성된 순서대로 실행되는 것이 아니므로
실행 순서를 보장하려면 needs를 통해 의존 관계를 지정해야 한다.

반면 Step은 위에서 아래로 순차적으로 실행되므로
Download package가 Verify package보다 먼저 실행되어야 한다.

이번 구성에서 Verify를 먼저 실행하면 필요한 파일이
존재하지 않아 실패하며, 기본적으로 이후 Step도 실행되지 않는다.

### 3. Runner와 Artifact의 생명주기

GitHub-hosted Runner는 Job이 종료되면 폐기되므로
다른 Job에서 사용할 빌드 결과물은 별도로 저장해야 한다.

Artifact는 Runner의 로컬 파일 시스템과 별개의
GitHub 관리 저장 공간에 보관된다.

| 저장 공간 | 생명주기 |
| --- | --- |
| Build Runner | Build Job 종료 후 폐기 |
| Verify Runner | Verify Job 종료 후 폐기 |
| Artifact | 보관 기간 만료 또는 직접 삭제 |

Artifact의 기본 보관 기간은 90일이며,
저장소 설정이나 retention-days 옵션을 통해 변경할 수 있다.

### 4. Artifact 다운로드 경로

download-artifact의 path를 상대 경로로 지정하면
Runner의 기본 작업 디렉토리를 기준으로 파일이 저장된다.

기본 작업 디렉토리는 GITHUB_WORKSPACE 환경변수로 관리된다.

이번 실습에서는 path를 dist로 지정했으므로
Verify Runner의 dist/app.tar.gz 경로에서 파일을 조회할 수 있었다.

### 5. Action 버전 관리

GitHub Actions의 각 Action은 독립적으로 버전이 관리된다.

Upload Artifact와 Download Artifact의 버전 숫자가
반드시 동일할 필요는 없으며,
공식 문서와 Release Notes를 통해 호환성을 확인해야 한다.

## 참고 자료

- [GitHub Actions - Workflow Artifacts](https://docs.github.com/en/actions/concepts/workflows-and-actions/workflow-artifacts)
- [actions/upload-artifact](https://github.com/actions/upload-artifact)
- [actions/download-artifact](https://github.com/actions/download-artifact)
