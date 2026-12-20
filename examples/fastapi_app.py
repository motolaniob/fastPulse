from fastapi import FastAPI

app = FastAPI()


@app.get("/users/{id}")
async def get_user(id: int):
    return {"user_id": id}


@app.get("/users/{id}/raise")
async def raise_error(id: int):
    raise RuntimeError("Intentional test exception")
