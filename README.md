# ECS Fargate 기반 CloudOps Incident Tracker

> ECS Fargate, Application Load Balancer, IAM Task Role, Route 53, DynamoDB를 이용해 컨테이너 애플리케이션을 배포하고 운영하는 AWS Cloud Engineer 포트폴리오 프로젝트입니다.

## 프로젝트 상태

- [ ] FastAPI 애플리케이션 구현
- [ ] Docker 이미지 생성 및 로컬 테스트
- [ ] DynamoDB 연동
- [ ] ECR 이미지 업로드
- [ ] ECS Fargate 배포
- [ ] ALB 및 상태 검사 구성
- [ ] Route 53 및 HTTPS 구성
- [ ] 장애·권한 실험
- [ ] 운영 결과와 회고 작성

현재 이 저장소는 **구현 전 설계 단계**입니다. 구현이 끝난 항목부터 체크하고, 실제 구성값과 검증 결과를 문서에 추가할 예정입니다.

## 1. 프로젝트 개요

CloudOps Incident Tracker는 서비스 운영 중 발생한 장애를 등록하고 상태를 관리하는 간단한 REST API입니다.

애플리케이션 기능 자체보다는 다음과 같은 클라우드 인프라 경험을 얻는 것이 목적입니다.

- 컨테이너 이미지를 ECR에 저장하고 ECS Fargate로 실행
- ECS Service를 통한 태스크 유지 및 장애 복구
- ALB의 리스너, 규칙, 대상 그룹 및 Health Check 구성
- Route 53과 ACM을 이용한 사용자 도메인 및 HTTPS 적용
- IAM Task Role을 이용한 AWS 서비스 접근
- CloudWatch Logs를 이용한 컨테이너 로그 확인
- 장애 상황을 재현하고 원인을 분석하는 과정 기록

## 2. 핵심 목표

이 프로젝트의 핵심은 단순한 CRUD 웹 서비스를 만드는 것이 아니라 다음 질문에 답할 수 있는 인프라를 직접 구성하는 것입니다.

> 사용자의 HTTPS 요청은 컨테이너까지 어떻게 전달되고, 컨테이너는 어떤 권한으로 데이터베이스에 접근하며, 장애가 발생했을 때 AWS는 어떻게 감지하고 복구하는가?

## 3. 아키텍처

```mermaid
flowchart TD
    User[User] --> R53[Route 53]
    R53 --> ALB[Application Load Balancer]
    ALB --> TG[Target Group]
    TG --> ECS[ECS Service / Fargate Task]
    ECR[ECR] --> ECS
    IAM[IAM Roles] --> ECS
    ECS --> DDB[DynamoDB]
    ECS --> CW[CloudWatch Logs]
```

### 요청 처리 흐름

1. 사용자가 `https://incident.example.com`으로 요청합니다.
2. Route 53 Alias 레코드가 요청을 ALB로 전달합니다.
3. ALB의 HTTPS 리스너가 요청을 수신합니다.
4. 리스너 규칙이 요청을 ECS 대상 그룹으로 전달합니다.
5. 대상 그룹은 Health Check를 통과한 Fargate 태스크로 요청을 전달합니다.
6. 애플리케이션은 IAM Task Role의 임시 자격 증명으로 DynamoDB에 접근합니다.
7. 애플리케이션 로그는 CloudWatch Logs에 저장됩니다.

## 4. 기술 스택

| 구분 | 기술 | 사용 목적 |
|---|---|---|
| Application | Python, FastAPI | 장애 관리 REST API |
| Container | Docker | 애플리케이션 실행 환경 표준화 |
| Image Registry | Amazon ECR | Docker 이미지 저장 |
| Compute | Amazon ECS, AWS Fargate | 서버 관리 없는 컨테이너 실행 |
| Load Balancing | Application Load Balancer | HTTP/HTTPS 트래픽 분산과 상태 검사 |
| DNS | Amazon Route 53 | 도메인을 ALB에 연결 |
| Certificate | AWS Certificate Manager | HTTPS 인증서 발급과 관리 |
| Database | Amazon DynamoDB | 장애 데이터 저장 |
| Security | AWS IAM, Security Group | 최소 권한과 네트워크 접근 제어 |
| Monitoring | Amazon CloudWatch Logs | 애플리케이션 로그 확인 |

## 5. 주요 AWS 리소스

### ECS Fargate

EC2 인스턴스를 직접 프로비저닝하거나 운영하지 않고 컨테이너를 실행하기 위해 사용합니다.

- Task Definition: 이미지, CPU, 메모리, 포트, IAM 역할 및 로그 설정
- Task: Task Definition을 바탕으로 실행되는 컨테이너 단위
- Service: 원하는 수의 태스크를 유지하고 ALB와 연결
- Cluster: 서비스와 태스크를 관리하는 논리적 그룹

초기 설정은 `0.25 vCPU`, 메모리 `0.5GB`, Desired count `1`로 시작합니다. 고가용성 실험 단계에서 Desired count를 `2`로 변경할 예정입니다.

### Application Load Balancer

ALB는 사용자 요청을 정상 상태의 Fargate 태스크에 전달합니다.

- HTTP `80`: HTTPS `443`으로 리디렉션
- HTTPS `443`: ECS 대상 그룹으로 전달
- Target type: `IP`
- Health Check path: `/health`
- Application port: `8000`

Fargate 태스크는 `awsvpc` 네트워크 모드를 사용하므로 대상 그룹의 Target type을 `instance`가 아닌 `IP`로 설정합니다.

### DynamoDB

초기 프로젝트의 범위와 운영비를 줄이고, IAM Task Role 사용을 명확하게 보여주기 위해 RDS 대신 DynamoDB를 선택했습니다.

- Table name: `cloudops-incidents`
- Partition key: `incidentId`
- Capacity mode: On-demand

예상 속성은 다음과 같습니다.

| 속성 | 예시 | 설명 |
|---|---|---|
| `incidentId` | `INC-20260918-001` | 장애 식별자 및 파티션 키 |
| `title` | `API response delay` | 장애 제목 |
| `service` | `payment-api` | 영향받은 서비스 |
| `severity` | `HIGH` | 장애 심각도 |
| `status` | `OPEN` | 처리 상태 |
| `description` | `Response time exceeded 3s` | 장애 설명 |
| `createdAt` | ISO 8601 문자열 | 생성 시각 |
| `updatedAt` | ISO 8601 문자열 | 수정 시각 |

## 6. IAM 역할 설계

### Task Execution Role

ECS 인프라가 태스크를 실행하기 위해 사용하는 역할입니다.

- ECR에서 컨테이너 이미지 가져오기
- CloudWatch Logs로 로그 전송

기본적으로 `AmazonECSTaskExecutionRolePolicy`를 사용합니다.

### Task Role

컨테이너 내부의 애플리케이션 코드가 DynamoDB에 접근할 때 사용하는 역할입니다.

```text
dynamodb:PutItem
dynamodb:GetItem
dynamodb:Scan
dynamodb:UpdateItem
dynamodb:DeleteItem
```

권한의 Resource는 `*`가 아니라 `cloudops-incidents` 테이블 ARN 하나로 제한합니다. 애플리케이션 코드나 환경 변수에는 AWS Access Key를 저장하지 않습니다.

## 7. 네트워크 및 보안

첫 번째 버전에서는 비용과 구현 난이도를 고려해 ALB와 Fargate 태스크를 퍼블릭 서브넷에 배치합니다. Fargate 태스크에 퍼블릭 IP가 있더라도 외부에서 애플리케이션 포트로 직접 접근할 수 없도록 보안 그룹을 제한합니다.

### ALB Security Group

| 방향 | 프로토콜/포트 | 소스 또는 대상 | 목적 |
|---|---|---|---|
| Inbound | TCP `80` | `0.0.0.0/0` | HTTPS 리디렉션 |
| Inbound | TCP `443` | `0.0.0.0/0` | HTTPS 요청 수신 |
| Outbound | TCP `8000` | ECS Security Group | 애플리케이션 요청 전달 |

### ECS Security Group

| 방향 | 프로토콜/포트 | 소스 또는 대상 | 목적 |
|---|---|---|---|
| Inbound | TCP `8000` | ALB Security Group | ALB 요청만 허용 |
| Outbound | HTTPS `443` | 필요한 AWS 서비스 | DynamoDB, ECR, CloudWatch 접근 |

운영 환경의 개선안으로는 Fargate 태스크를 프라이빗 서브넷으로 이동하고 NAT Gateway 또는 VPC Endpoint를 구성할 수 있습니다. 이 변경은 비용과 복잡도가 증가하므로 첫 번째 버전에서는 제외합니다.

## 8. API 명세

| Method | Path | 기능 |
|---|---|---|
| `GET` | `/health` | 애플리케이션 상태 확인 |
| `POST` | `/incidents` | 장애 등록 |
| `GET` | `/incidents` | 장애 목록 조회 |
| `GET` | `/incidents/{id}` | 특정 장애 조회 |
| `PATCH` | `/incidents/{id}` | 장애 상태 수정 |
| `DELETE` | `/incidents/{id}` | 장애 삭제 |

구체적인 요청 및 응답 예시는 애플리케이션 구현 후 추가할 예정입니다.

## 9. 구현 순서

### Phase 1. 애플리케이션

- [ ] FastAPI 프로젝트 생성
- [ ] `/health` 엔드포인트 구현
- [ ] 장애 CRUD API 구현
- [ ] 로컬 테스트 작성

### Phase 2. 컨테이너

- [ ] Dockerfile 작성
- [ ] 로컬 이미지 빌드
- [ ] 컨테이너 포트 `8000` 확인
- [ ] 로컬 컨테이너에서 Health Check 성공 확인

### Phase 3. 데이터 저장소

- [ ] DynamoDB 테이블 생성
- [ ] `boto3`를 이용한 CRUD 연동
- [ ] Access Key 하드코딩 여부 점검

### Phase 4. AWS 배포

- [ ] ECR Repository 생성 및 이미지 Push
- [ ] Execution Role과 Task Role 생성
- [ ] ECS Cluster와 Task Definition 생성
- [ ] Fargate 태스크 단독 실행
- [ ] CloudWatch 로그 확인

### Phase 5. 트래픽과 도메인

- [ ] ALB와 대상 그룹 생성
- [ ] ECS Service와 대상 그룹 연결
- [ ] `/health` 상태 검사 통과 확인
- [ ] ACM 인증서 발급
- [ ] Route 53 Alias 레코드 생성
- [ ] HTTP에서 HTTPS로의 리디렉션 확인

### Phase 6. 운영 실험

- [ ] 실행 중인 태스크 강제 종료
- [ ] ECS Service의 태스크 재생성 확인
- [ ] Health Check 실패 상황 재현
- [ ] IAM 권한 부족 상황 재현
- [ ] CloudWatch Logs를 이용한 원인 분석

## 10. 검증 계획

| 실험 | 확인할 내용 | 실제 결과 |
|---|---|---|
| 태스크 강제 종료 | ECS Service가 새 태스크를 생성하는가? | 구현 후 작성 |
| `/health` 실패 | ALB가 비정상 태스크로 판단하는가? | 구현 후 작성 |
| `PutItem` 권한 제거 | API 요청이 거부되고 로그에 원인이 남는가? | 구현 후 작성 |
| HTTP 접속 | HTTPS로 리디렉션되는가? | 구현 후 작성 |
| ECS 포트 직접 접근 | 외부에서 직접 접근이 차단되는가? | 구현 후 작성 |

## 11. 예상 비용

서울 리전에서 Fargate 태스크 1개와 ALB를 한 달 동안 24시간 운영하면 약 `$39~43`가 예상됩니다. 주요 비용은 DynamoDB가 아니라 ALB, Fargate 및 퍼블릭 IPv4에서 발생합니다.

실습 기간에만 운영하고 검증이 끝난 뒤 ALB와 ECS Service를 삭제하여 전체 프로젝트 비용을 약 2만~3만 원 이내로 관리하는 것을 목표로 합니다.

> 실제 비용은 실행 시간, 트래픽, 환율, 세금 및 AWS 요금 변경에 따라 달라질 수 있습니다.

## 12. 트러블슈팅 기록

구현 과정에서 발생한 문제는 결과만 수정하지 않고 다음 형식으로 기록합니다.

### 문제 제목

- **증상:** 어떤 요청 또는 리소스가 실패했는가?
- **관찰:** ECS Events, Target Health, CloudWatch Logs에서 무엇을 확인했는가?
- **원인:** 설정이나 권한 중 무엇이 잘못되었는가?
- **해결:** 어떤 값을 어떻게 변경했는가?
- **재발 방지:** 다음 배포에서는 무엇을 점검할 것인가?

## 13. 현재 구조의 한계

- Fargate 태스크가 퍼블릭 서브넷에 배치됨
- Desired count가 `1`이면 애플리케이션 고가용성이 보장되지 않음
- 콘솔로 생성한 리소스이므로 동일 환경을 자동으로 재현하기 어려움
- CI/CD가 없어 새 이미지 배포를 수동으로 수행해야 함
- DynamoDB의 조회 패턴이 단순하며 인덱스 설계가 포함되지 않음

## 14. 개선 계획

1. Desired count를 `2`로 늘리고 다중 태스크 장애 실험
2. CloudWatch Alarm 추가
3. DynamoDB PITR 및 복구 실습
4. ECS Service Auto Scaling 적용
5. Fargate 태스크를 프라이빗 서브넷으로 이동
6. RDS PostgreSQL 버전과 비용·운영 차이 비교
7. Terraform으로 인프라 코드화
8. GitHub Actions를 이용한 ECR 빌드 및 ECS 배포 자동화

## 15. 프로젝트를 통해 설명할 수 있어야 하는 내용

- Task Definition, Task, Service, Cluster의 차이
- Fargate를 선택한 이유와 EC2 Launch Type과의 차이
- ALB 리스너, 규칙, 대상 그룹의 요청 처리 과정
- Fargate 대상 그룹에서 Target type이 `IP`인 이유
- Task Execution Role과 Task Role의 차이
- 애플리케이션에 Access Key를 저장하지 않아도 되는 이유
- 보안 그룹 참조를 이용해 ALB 요청만 허용한 방법
- Health Check와 ECS Service가 장애를 감지하고 복구하는 과정
- DynamoDB를 선택한 이유와 RDS로 변경했을 때의 차이
- 현재 구조의 보안·가용성·비용상 한계와 개선 방향

## Screenshots

구현 후 다음 자료를 추가할 예정입니다.

- 전체 아키텍처 다이어그램
- 정상 상태의 ECS Service와 실행 중 태스크
- ALB Target Group의 Healthy 상태
- Route 53 Alias 레코드와 HTTPS 접속 화면
- IAM Task Role의 최소 권한 정책
- DynamoDB에 저장된 샘플 데이터
- CloudWatch 로그와 장애 실험 결과

## References

- [Amazon ECS on AWS Fargate](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/AWS_Fargate.html)
- [Amazon ECS Task IAM Role](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task-iam-roles.html)
- [Amazon ECS Task Execution IAM Role](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_execution_IAM_role.html)
- [Route 53에서 ELB로 트래픽 라우팅](https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/routing-to-elb-load-balancer.html)
- [Amazon DynamoDB 요금](https://aws.amazon.com/dynamodb/pricing/)
- [AWS Fargate 요금](https://aws.amazon.com/fargate/pricing/)
