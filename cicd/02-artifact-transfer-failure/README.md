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
needs를 통해 실행 순서와 의존 관계를 지정해야 한다.

반면 Step은 위에서 아래로 순차적으로 실행되므로
Download package가 Verify package보다 먼저 실행되어야 한다.

Verify를 먼저 실행하면 필요한 파일이 존재하지 않아 실패하며,
기본적으로 이후 Step도 실행되지 않는다.

### 3. Artifact와 Runner의 생명주기

GitHub-hosted Runner는 Job이 종료되면 폐기되므로
다른 Job에서 사용할 빌드 결과물은 별도로 저장해야 한다.

Artifact를 사용하면 Runner가 종료된 이후에도
빌드 산출물을 일정 기간 보관하고 다른 Job에서 사용할 수 있다.

needs는 실행 순서 및 의존성을 지정하는 기능이며,
빌드 산출물을 전달하는 기능은 아니라는 것을 알게 되었다.

### 4. Action 버전 관리

GitHub Actions의 각 Action은 독립적으로 버전이 관리된다.

Upload Artifact와 Download Artifact의 버전 숫자가
반드시 동일할 필요는 없으며,
공식 문서와 Release Notes를 통해 호환성을 확인해야 한다.
