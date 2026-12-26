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
