from fastapi import FastAPI, HTTPException
import db
import schemas

app = FastAPI()


@app.get("/")
async def root():
    return {"message": "Hello World"}

@app.get("/endpoints")
def app_get_all_endpoints() -> list[schemas.EndpointResponse]:
    with db.get_connection() as conn:
        endpoints = db.get_all_endpoints(conn)
        return endpoints
        
        
@app.post("/endpoints", status_code=201)
def app_post_endpoint(endpoint: schemas.EndpointCreate) -> schemas.EndpointResponse:
    with db.get_connection() as conn:
        created = db.create_endpoint(conn=conn, url=str(endpoint.url), name=endpoint.name,
                                     is_active=endpoint.is_active,
                                     check_interval=endpoint.check_interval)
        if created is None:
            raise HTTPException(status_code=409, detail="Endpoint URL already exists")
        return created

@app.delete("/endpoints/{endpoint_id}", status_code=204)
def app_delete_endpoint(endpoint_id: int) -> None:
    with db.get_connection() as conn:
        rows_deleted = db.delete_endpoint(conn, endpoint_id)
        if rows_deleted == 0:
            raise HTTPException(status_code=404, detail='Endpoint not found.')

@app.patch("/endpoints/{endpoint_id}")
def app_update_endpoint(endpoint_id: int, payload: schemas.EndpointUpdate) -> schemas.EndpointResponse:
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=400, detail='Bad Request')
    with db.get_connection() as conn:
        updated_endpoint = db.update_endpoint(conn=conn, endpoint_id=endpoint_id,
                                              updates=updates)
        if updated_endpoint is None:
            raise HTTPException(status_code=404, detail="Endpoint not found")
        return updated_endpoint

