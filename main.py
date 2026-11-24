# import한 Python 모듈
import os
import uuid
from typing import Annotated, Any, Literal

import boto3
import fastapi
from botocore.exceptions import ClientError
from fastapi import Depends, HTTPException
from pydantic import BaseModel

# 모듈 내부의 FastAPI 클래스 인스턴스를 생성


app = fastapi.FastAPI()


def get_table():
    session = boto3.Session()
    dynamodb = session.resource("dynamodb")
    table_name = os.environ["DYNAMODB_TABLE_NAME"]
    table = dynamodb.Table(table_name)

    return table


class IncidentCreate(BaseModel):
    title: str
    service: str
    severity: Literal["LOW", "MEDIUM", "HIGH"]


class IncidentStatusUpdate(BaseModel):
    status: Literal["OPEN", "IN_PROGRESS", "RESOLVED"]


# GET /health 요청을 healthCheck 함수에 연결
@app.get("/health")
def get_health():

    response = {"status": "ok"}

    return response


@app.post("/incidents", status_code=201)
def post_incident(incident: IncidentCreate, table=Depends(get_table)):  # noqa: B008
    # incident는 Pydantic 모델 객체이고, model_dump()는 모델의 필드와 값을 Python 딕셔너리로 변환
    # 변환 후 Python 딕셔너리 = { "title" : "Server Error", "service": "API", "severity": "HIGH"}

    # uuid를 통해 고유한 문자열 ID를 생성함 - ID 충돌할 가능성이 매우 낮아진다.
    incident_id = str(uuid.uuid4())
    incident_dict = incident.model_dump()

    incident_dict["incidentId"] = incident_id
    incident_dict["status"] = "OPEN"

    table.put_item(Item=incident_dict)

    return incident_dict


@app.get("/incidents")
def get_incidents(table: Annotated[Any, Depends(get_table)]):

    response = table.scan()

    return response.get("Items", [])


@app.get("/incidents/{incident_id}")
def get_incident(incident_id: str, table: Annotated[Any, Depends(get_table)]):

    response = table.get_item(Key={"incidentId": incident_id})

    incident = response.get("Item")

    if incident == None:
        raise HTTPException(status_code=404, detail="Incident not found")

    return incident


@app.patch("/incidents/{incident_id}")
def patch_incident(
    incident_id: str,
    update: IncidentStatusUpdate,
    table: Annotated[Any, Depends(get_table)],
):

    try:
        response = table.update_item(
            Key={
                "incidentId": incident_id,
            },
            UpdateExpression="SET #s = :new_status",
            ExpressionAttributeNames={"#s": "status"},
            ExpressionAttributeValues={":new_status": update.status},
            ReturnValues="ALL_NEW",
            ConditionExpression="attribute_exists(incidentId)",
        )
    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            raise HTTPException(status_code=404, detail="Incident not found")
        raise

    return response.get("Attributes")


@app.delete("/incidents/{incident_id}", status_code=204)
def delete_incident(incident_id: str, table: Annotated[Any, Depends(get_table)]):
    try:
        table.delete_item(
            Key={"incidentId": incident_id},
            ConditionExpression="attribute_exists(incidentId)",
        )
    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            raise HTTPException(status_code=404, detail="Incident not found")
        raise


# python -m uvicorn main:app --reload
# main - main.py 파일
# app - 파일 안에 정의된 FastAPI 객체
# --reload - 코드 변경 시 서버 자동 재시작``

# INFO:     Application startup complete.     => FastAPI 서버 시작 완료
# INFO:     127.0.0.1:54872 - "GET / HTTP/1.1" 404 Not Found => / 경로에 등록된 API 없음
# INFO:     127.0.0.1:49670 - "GET /health HTTP/1.1" 200 OK => /health 요청 처리 성공
