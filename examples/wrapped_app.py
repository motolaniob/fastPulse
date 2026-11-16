from fastpulse.middleware import FastPulseMiddleware
from raw_app import application

app = FastPulseMiddleware(application)