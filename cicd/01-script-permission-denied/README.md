# GitHub Actions 스크립트 실행 권한 오류

- 실습일: 2026.12.26
- 출처: Self-Lab
- 실습 환경: macOS, GitHub Actions, Ubuntu Runner, Bash
- 실습 저장소: [cicd-playground](https://github.com/jeongmin1999/cicd-playground)

## 실습 구성

main 브랜치에 Push가 발생하면 GitHub Actions에서
저장소의 소스코드를 가져온 후 셸 스크립트를 실행하도록 구성함.

### ci.yml

```yaml
name: CI Test

on:
  push:
    branches:
      - main

jobs:
  health-check:
    runs-on: ubuntu-latest

    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Run health check
        run: ./scripts/healthcheck.sh
```

### healthcheck.sh

```bash
#!/bin/bash

echo "Health check started"
echo "Health check passed"
```

실제 서비스 상태를 검사하는 것이 아닌
CI에서 셸 스크립트의 실행 여부를 확인하기 위한 구성.

## 문제 상황

GitHub Actions에서 Checkout은 정상적으로 완료되었으나
셸 스크립트 실행 단계에서 오류 발생.

![Workflow 실행 실패](images/01-workflow-failed.png)

```text
Permission denied
Process completed with exit code 126.
```

Exit Code 126은 명령어를 찾았지만 실행할 수 없음을 의미함.

## 원인 파악 과정

### 1. 파일 권한 확인

```bash
ls -l scripts/healthcheck.sh
git ls-files -s scripts/healthcheck.sh
```

![파일 권한 확인](images/02-script-permission-check.png)

로컬 파일 권한이 644(-rw-r--r--)로 설정되어 있으며
Git에도 실행 권한이 없는 100644 모드로 기록되어 있었음.

| 대상 | 읽기 | 쓰기 | 실행 |
| --- | --- | --- | --- |
| 소유자 | O | O | X |
| 그룹 | O | X | X |
| 기타 사용자 | O | X | X |

Git은 로컬 파일의 소유자와 그룹 정보를 저장하지 않지만
일반 파일의 실행 가능 여부는 파일 모드에 기록함.

따라서 Runner에서도 실행 권한이 없는 파일을 가져오게 됨.

### 2. 장애 원인

Workflow에서는 스크립트를 직접 실행하도록 설정되어 있으나
해당 파일에 실행 권한이 없어 Permission denied 오류가 발생함.

```yaml
run: ./scripts/healthcheck.sh
```

GitHub 저장소 접근 권한이 아닌 운영체제의 파일 실행 권한 문제.

## 해결

### 1. 소유자 실행 권한 추가

```bash
chmod u+x scripts/healthcheck.sh
ls -l scripts/healthcheck.sh
```

![실행 권한 추가](images/03.1-execute-permission-add.png)

- 변경 전: 644 (-rw-r--r--)
- 변경 후: 744 (-rwxr--r--)

### 2. Git 변경 사항 확인

```bash
git diff
```

![Git 파일 모드 변경](images/03.2-execute-permission-added.png)

```text
old mode 100644
new mode 100755
```

파일 내용은 변경하지 않았지만 실행 권한 변경을
Git에서 변경 사항으로 감지한 것을 확인함.

### 3. 권한 변경 사항 업로드

```bash
git add scripts/healthcheck.sh
git commit -m "fix: healthcheck 스크립트 실행 권한 추가"
git push
```

로컬에서 변경한 실행 권한을 원격 저장소에도 반영함.

## 해결 결과

Push 이벤트에 의해 새로운 Workflow가 실행되었으며
스크립트 실행 단계가 정상적으로 완료됨.

![Workflow 실행 성공](images/04-workflow-success.png)

스크립트 내용이나 Workflow 설정을 변경하지 않고
파일 실행 권한만 수정하여 장애를 해결함.

## 배운 점

Git은 일반 파일의 소유자나 그룹 정보를 저장하지 않지만
소유자의 실행 권한을 기준으로 실행 가능 여부를 기록한다.

파일 내용이 변경되지 않더라도 실행 권한이 변경되면
Git으로 변경 사항을 관리할 수 있다.

또한 GitHub Actions의 Re-run은 최초 실행 당시의 커밋을
사용하기 때문에 수정 사항을 검증하려면 새로운 커밋으로
실행된 Workflow를 확인해야 한다.

이번 실습을 통해 CI 장애 발생 시 실패한 Step과 종료 코드를
먼저 확인하고 원인을 좁혀가는 과정을 익혔다.
