from fastpulse.middleware import FastPulseMiddleware
from fastapi_app import app as fastapi_app

app = FastPulseMiddleware(fastapi_app)