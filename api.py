from typing import Annotated

from fastapi import FastAPI, HTTPException, Query

import db
import models
import schemas

app = FastAPI()


@app.get("/")
async def root():
    return {"message": "Hello World"}


@app.get("/init_db")
def app_init_db() -> bool:
    with db.get_connection() as conn:
        return db.init_db(conn)


@app.get("/endpoints", response_model=list[schemas.EndpointResponse])
def app_get_all_endpoints() -> list[models.Endpoint]:
    with db.get_connection() as conn:
        endpoints = db.get_all_endpoints(conn)
        return endpoints


@app.post("/endpoints", status_code=201, response_model=schemas.EndpointResponse)
def app_post_endpoint(endpoint: schemas.EndpointCreate) -> models.Endpoint:
    with db.get_connection() as conn:
        created = db.create_endpoint(
            conn=conn,
            url=str(endpoint.url),
            name=endpoint.name,
            is_active=endpoint.is_active,
            check_interval=endpoint.check_interval,
        )
        if created is None:
            raise HTTPException(status_code=409, detail="Endpoint URL already exists")
        return created


@app.delete("/endpoints/{endpoint_id}", status_code=204)
def app_delete_endpoint(endpoint_id: int) -> None:
    with db.get_connection() as conn:
        rows_deleted = db.delete_endpoint(conn, endpoint_id)
        if rows_deleted == 0:
            raise HTTPException(status_code=404, detail="Endpoint not found.")


@app.patch("/endpoints/{endpoint_id}", response_model=schemas.EndpointResponse)
def app_update_endpoint(
    endpoint_id: int, payload: schemas.EndpointUpdate
) -> models.Endpoint:
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=400, detail="Bad Request")
    with db.get_connection() as conn:
        updated_endpoint = db.update_endpoint(
            conn=conn, endpoint_id=endpoint_id, updates=updates
        )
        if updated_endpoint is None:
            raise HTTPException(status_code=404, detail="Endpoint not found")
        return updated_endpoint


@app.get("/endpoints/{endpoint_id}/results")
def app_get_endpoint_results(
    endpoint_id: int, limit: Annotated[int, Query(ge=1, le=500)] = 50
) -> schemas.EndpointResultsResponse:
    with db.get_connection() as conn:
        if not db.endpoint_exists(conn, endpoint_id):
            raise HTTPException(status_code=404, detail="Endpoint not found")
        results_list = db.get_last_results(conn, endpoint_id, limit)
        stats = db.get_endpoint_stats(conn, endpoint_id)

        return schemas.EndpointResultsResponse(
            endpoint_id=endpoint_id,
            total_checks=stats.total_checks,
            uptime_percentage=stats.uptime_percentage,
            avg_latency_ms=stats.avg_latency_ms,
            results=[
                schemas.CheckResultResponse.model_validate(r) for r in results_list
            ],
        )


@app.get(
    "/endpoints/{endpoint_id}/alerts",
    response_model=list[schemas.AlertResponse],
)
def app_get_endpoint_alerts(
    endpoint_id: int,
    limit: Annotated[int, Query(ge=1, le=500)] = 50,
) -> list[models.AlertRecord]:
    with db.get_connection() as conn:
        if not db.endpoint_exists(conn, endpoint_id):
            raise HTTPException(status_code=404, detail="Endpoint not found")
        return db.get_endpoint_alerts(conn, endpoint_id, limit)
