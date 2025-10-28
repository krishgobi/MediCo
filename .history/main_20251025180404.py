from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
import os

app = FastAPI()

# Serve the "static" folder
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/", response_class=HTMLResponse)
def serve_homepage():
    """Serve the welcome HTML page."""
    with open(os.path.join("static", "index.html"), "r", encoding="utf-8") as f:
        html_content = f.read()
    return html_content

@app.get("/api/hello")
def say_hello():
    """Example backend route."""
    return {"message": "Hello from FastAPI backend!"}
