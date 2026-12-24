# Kubernetes Pod 스케줄링 실패

- 실습일: 2026.12.24
- 출처: [SadServers - Bilbao](https://sadservers.com/scenario/bilbao)
- 실습 환경: Kubernetes(K3s), Nginx

## 문제 상황

Nginx Deployment가 생성되어 있지만 Pod가 Pending 상태로
유지되어 웹서버에 접근할 수 없는 상황.

```bash
kubectl get pods
```

![Pod Pending](images/01-pod-pending.png)

## 원인 파악 과정

### 1. Pod 상세 정보 확인

```bash
kubectl describe pod nginx-deployment-7c4b9dc968-m8d29
```

![Pod 상세 정보](images/02-failed-scheduling.png)

- Node가 할당되지 않음
- PodScheduled: False
- Events에서 FailedScheduling 확인
- nodeSelector: disk=ssd

Events를 통해 Pod의 배치 조건을 만족하는 노드가
존재하지 않는 것을 확인함.

### 2. Node Label 확인

```bash
kubectl describe node node1
```

![Node Label 확인](images/03-node-label-mismatch.png)

Pod의 nodeSelector에는 disk=ssd가 설정되어 있지만
node1의 Labels에는 해당 라벨이 존재하지 않았음.

### 3. Node Label 추가

```bash
kubectl label node node1 disk=ssd
kubectl describe node node1 | grep -i 'disk=ssd'
kubectl get pods
```

![Node Label 추가](images/04-node-label-added.png)

노드에 disk=ssd 라벨을 추가하고 정상적으로 적용된 것을 확인함.

하지만 Pod는 여전히 Pending 상태였음.

### 4. Pod 상세 정보 재확인

```bash
kubectl describe pod nginx-deployment-7c4b9dc968-m8d29
```

![Pod 상세 정보 재확인](images/05-insufficient-memory.png)

추가적인 장애 원인을 찾기 위해 Pod의 상세 정보를 다시 확인함.

Events에는 기존 FailedScheduling 메시지가 남아 있었으며,
Containers 항목에서 메모리 requests와 limits가
2000Mi로 설정되어 있는 것을 확인함.

기본 Nginx 컨테이너의 메모리 요청량으로는 과도하다고 판단하여
Node의 할당 가능 메모리를 확인함.

### 5. Node 메모리 확인

```bash
kubectl describe node node1
```

![Node 메모리 확인](images/06-1-node-memory.png)

- Capacity: 962296Ki
- Allocatable: 962296Ki (약 940Mi)

### 6. Node와 Pod의 메모리 비교

![Pod 메모리 요청량](images/06-2-pod-memory-request.png)

| 항목 | 메모리 |
| --- | --- |
| Node Capacity | 약 940Mi |
| Node Allocatable | 약 940Mi |
| Pod Memory Requests | 2000Mi |
| Pod Memory Limits | 2000Mi |

Pod의 메모리 요청량이 Node의 할당 가능 메모리보다
크게 설정되어 있어 스케줄링이 불가능한 상태임을 확인함.

## 장애 원인

- Pod의 nodeSelector와 Node Label 불일치
- Node의 할당 가능 메모리를 초과하는 Pod 메모리 요청량

두 가지 배치 조건을 모두 충족해야 Pod가 노드에 배치될 수 있음.

## 해결

Node에 disk=ssd 라벨을 추가한 후
Deployment의 메모리 설정을 수정함.

```bash
kubectl edit deployment nginx-deployment
```

### 변경 전

```yaml
resources:
  limits:
    cpu: 100m
    memory: 2000Mi
  requests:
    cpu: 100m
    memory: 2000Mi
```

### 변경 후

```yaml
resources:
  limits:
    cpu: 100m
    memory: 200Mi
  requests:
    cpu: 100m
    memory: 200Mi
```

![Deployment 메모리 수정](images/07-memory-config-fixed.png)

개별 Pod가 아닌 Deployment의 Pod 템플릿을 수정하여
변경된 설정으로 새로운 Pod가 생성되도록 함.

## 해결 결과

### 1. Pod 상태 확인

```bash
kubectl get pods -o wide
```

![Pod Running](images/08-pod-running.png)

- READY: 1/1
- STATUS: Running
- RESTARTS: 0
- IP: 10.42.0.13
- NODE: node1

Pod가 정상적으로 노드에 배치되어 실행 중인 것을 확인함.

### 2. Service 확인

```bash
kubectl get svc
```

![Service 상태 확인](images/09-1-service-status.png)

nginx-service의 정보를 확인함.

- Type: LoadBalancer
- Cluster IP: 10.43.216.196
- External IP: 10.1.13.178
- Port: 80/TCP
- NodePort: 30422/TCP

### 3. HTTP 요청 테스트

```bash
curl -i http://10.43.216.196
```

![HTTP 응답 확인](images/09-2-nginx-http-success.png)

HTTP 200 OK 응답을 확인하여 Service를 통한
Nginx 접근이 정상적으로 이루어지는 것을 확인함.

## 배운 점

Pod가 Pending 상태일 때 Events를 확인하면
스케줄링 실패 원인을 파악할 수 있다.

처음에는 Node Label 불일치가 문제라고 생각했지만,
라벨을 추가한 이후에도 Pending 상태가 유지되었다.

Pod의 상세 정보와 Node의 할당 가능 자원을 비교하면서
메모리 요청량에도 문제가 있다는 것을 확인할 수 있었다.

하나의 장애에 여러 원인이 존재할 수 있으므로
설정을 수정한 후 상태를 다시 확인하는 과정이 필요하다.

또한 Pod의 Running 상태만으로 서비스가 정상이라고
판단하지 않고 실제 HTTP 요청을 통해 접근 여부를 확인해야 한다.
