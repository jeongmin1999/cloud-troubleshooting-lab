### 3. Node Label 추가

```bash
kubectl label node node1 disk=ssd
kubectl describe node node1 | grep -i 'disk=ssd'
kubectl get pods
```

![Node Label 추가](images/04-node-label-added.webp)

노드에 disk=ssd 라벨을 추가하여 Pod의 배치 조건을
충족시켰으나 여전히 Pending 상태가 유지됨.

### 4. Pod 상세 정보 재확인

```bash
kubectl describe pod nginx-deployment-7c4b9dc968-m8d29
```

![Pod 상세 정보 재확인](images/05-insufficient-memory.webp)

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

![Node 메모리 확인](images/06-1-node-memory.webp)

- Capacity: 962296Ki
- Allocatable: 962296Ki (약 940Mi)

### 6. Node와 Pod의 메모리 비교

![Pod 메모리 요청량](images/06-2-pod-memory-request.webp)

| 항목 | 메모리 |
| --- | --- |
| Node Allocatable | 약 940Mi |
| Pod Memory Requests | 2000Mi |

Pod의 메모리 요청량이 Node의 할당 가능 메모리를 초과하여
스케줄링이 불가능한 상태임을 확인함.
