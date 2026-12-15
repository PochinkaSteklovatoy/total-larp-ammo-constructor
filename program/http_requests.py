from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, Response
from fastapi.templating import Jinja2Templates
from pathlib import Path

app = FastAPI()
# Указываем папку с шаблонами
templates = Jinja2Templates(directory="templates")
PLACEHOLDER_PATH = Path("images/default_avatar.jpeg")
PLACEHOLDER_BYTES = PLACEHOLDER_PATH.read_bytes()


@app.get('/profile/{username}', response_class=HTMLResponse)
def profile_page(request: Request, username):
    return templates.TemplateResponse(
        request=request,
        name='profile.html',
        context={'username': username})

@app.get('/avatar/{username}', response_class=HTMLResponse)
def profile_avatar(request: Request, username):
    return Response(
        content=PLACEHOLDER_BYTES,
        media_type="image/jpeg"
    )

@app.get('/constructor/view/{build_id}', response_class=HTMLResponse)
def constructor_view_page(request: Request, build_id):
    return templates.TemplateResponse(
        request=request,
        name='constructor_view.html',
        context={'build_id' : build_id}
    )

@app.get('/constructor/redactor/{source_build_id}', response_class=HTMLResponse)
def constructor_view_page(request: Request, build_id):
    return templates.TemplateResponse(
        request=request,
        name='constructor_redactor.html',
        context={'source_build_id' : build_id}
    )

@app.get('/login', response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name='login.html'
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8080)