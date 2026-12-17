from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, Response
from starlette.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from typing import Annotated
from pathlib import Path
import asyncpg

# Классы
# Я пытался импортировать библиотеку классов целиком, но программа по какой-то причине
# крашится, если не написать импортируемые классы напрямую
from program.data_classes import (ThreadRead,
                                  ThreadCreate,
                                  CommentThreadRead,
                                  CommentThreadCreate,
                                  Manufacturer,
                                  Caliber,
                                  CartridgeCase,
                                  Primer,
                                  Wad_n_cup,
                                  Projectile,
                                  Powder,
                                  AmmoBuild)

app = FastAPI()

templates = Jinja2Templates(directory="templates")

# А это пути к плейсхолдеру аватарки для профиля
PLACEHOLDER_PATH = Path("images/default_avatar.jpeg")
PLACEHOLDER_BYTES = PLACEHOLDER_PATH.read_bytes()

# Это путь к базе данных на PostgreSQL
DSN = "postgresql://postgres:admin@127.0.0.1:5432/db_course_ammo_constructor"

# Это ID тестового пользователя, от лица которого производятся все операции
# т.к. авторизацию с хешированием паролей через pwdlib и поддержание подключения через sessionMiddleware
# реализовать я хотел, но не успел :(
TEST_AUTHOR_ID = 51


@app.get('/profile/{username}', response_class=HTMLResponse)
async def profile_page(request: Request, username):
    conn = await asyncpg.connect(DSN)
    return templates.TemplateResponse(
        request=request,
        name='profile.html',
        context={'username': username})

@app.get('/avatar/{username}')
async def profile_avatar(username):
    return Response(
        content=PLACEHOLDER_BYTES,
        media_type="image/jpeg"
    )

@app.get('/constructor/view/{build_id}', response_class=HTMLResponse)
async def constructor_view_page(request: Request, build_id):
    return templates.TemplateResponse(
        request=request,
        name='constructor_view.html',
        context={'build_id' : build_id}
    )

@app.get('/constructor/redactor/{build_id}', response_class=HTMLResponse)
async def constructor_view_page(request: Request, build_id):
    return templates.TemplateResponse(
        request=request,
        name='constructor_redactor.html',
        context={'source_build_id' : build_id}
    )

@app.get('/constructor/redactor/new_build', response_class=HTMLResponse)
async def constructor_view_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name='constructor_redactor.html'
    )

@app.get('/thread', response_class=HTMLResponse)
async def threads_page(request: Request):
    conn = await asyncpg.connect(DSN)
    try:
        thread_rows = await conn.fetch(
            """
            SELECT
            t.thrd_id,
            t.thrd_author_id,
            u.user_nickname AS thrd_author_nickname,
            t.thrd_build_id,
            t.thrd_text,
            t.thrd_date,
            (SELECT COUNT(*) FROM Comment_thread c WHERE c.comment_thrd_id = t.thrd_id) AS comment_count
            FROM Thread t
            JOIN Users u ON u.user_id = t.thrd_author_id
            ORDER BY comment_count DESC, t.thrd_date DESC
            """
        )
    finally:
        await conn.close()

    threads = [ThreadRead.model_validate(dict(row)) for row in thread_rows]
    return templates.TemplateResponse(
        request=request,
        name='thread.html',
        context={'threads' : threads}
    )

@app.get('/thread/create', response_class=HTMLResponse)
async def create_thread_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name='thread_create.html'
    )

@app.post("/thread/create")
async def thread_create_submit(
    request: Request,
    data: Annotated[ThreadCreate, Form()],
):
    # Для дружелюбных HTML-ошибок — ручная проверка на пустоту после strip
    thrd_text = data.thrd_text.strip()
    if not thrd_text:
        return templates.TemplateResponse(
            request=request,
            name="thread_create.html",
            context={
                "error": "Текст треда не может быть пустым",
                "form_text": data.thrd_text,
                "form_build_id": data.thrd_build_id,
            },
            status_code=400,
        )

    conn = await asyncpg.connect(DSN)
    try:
        try:
            new_id = await conn.fetchval(
                """
                INSERT INTO Thread (thrd_author_id, thrd_build_id, thrd_text)
                VALUES ($1, $2, $3)
                RETURNING thrd_id
                """,
                TEST_AUTHOR_ID, data.thrd_build_id, thrd_text,
            )
        except asyncpg.ForeignKeyViolationError:
            return templates.TemplateResponse(
                request=request,
                name="thread_create.html",
                context={
                    "error": f"Сборка с ID {data.thrd_build_id} не найдена в базе",
                    "form_text": data.thrd_text,
                    "form_build_id": data.thrd_build_id,
                },
                status_code=400,
            )
    finally:
        await conn.close()

    return RedirectResponse(url=f"/thread/{new_id}", status_code=303)

@app.get("/thread/{thrd_id}", response_class=HTMLResponse)
async def thread_page(request: Request, thrd_id: int):
    conn = await asyncpg.connect(DSN)
    try:
        thread_row = await conn.fetchrow(
            """
            SELECT
            t.thrd_id,
            t.thrd_author_id,
            u.user_nickname AS thrd_author_nickname,
            t.thrd_build_id,
            t.thrd_text,
            t.thrd_date
            FROM Thread t
            JOIN Users u ON u.user_id = t.thrd_author_id
            WHERE t.thrd_id = $1
            """,
            thrd_id,
        )
        comment_rows = await conn.fetch(
            """
            SELECT
            cmm.comment_id,
            cmm.comment_parent_id,
            cmm.comment_thrd_id,
            cmm.comment_author_id,
            u.user_nickname AS comment_author_nickname,
            cmm.comment_build_id,
            cmm.comment_text,
            cmm.comment_date
            FROM Comment_thread cmm
            JOIN Users u ON u.user_id = cmm.comment_author_id
            WHERE cmm.comment_thrd_id = $1
            ORDER BY cmm.comment_date ASC
            """,
            thrd_id
        )
    finally:
        await conn.close()

    if thread_row is None:
        raise HTTPException(status_code=404, detail="Тред не найден")

    thread = ThreadRead.model_validate(dict(thread_row))
    comments = [CommentThreadRead.model_validate(dict(row)) for row in comment_rows]

    return templates.TemplateResponse(
        request=request,
        name="thread_specific.html",
        context={"thread": thread, "comments": comments},
    )

# ---------- хелпер: загрузка треда + комментариев ----------
async def _get_thread_and_comments(conn, thrd_id: int):
    """Возвращает (ThreadRead, list[CommentThreadRead]) или (None, None)."""
    thread_row = await conn.fetchrow(
        """
        SELECT
            t.thrd_id,
            t.thrd_author_id,
            u.user_nickname AS thrd_author_nickname,
            t.thrd_build_id,
            t.thrd_text,
            t.thrd_date
        FROM Thread t
        JOIN Users u ON u.user_id = t.thrd_author_id
        WHERE t.thrd_id = $1
        """,
        thrd_id,
    )
    if thread_row is None:
        return None, None

    comment_rows = await conn.fetch(
        """
        SELECT
            cmm.comment_id,
            cmm.comment_parent_id,
            cmm.comment_thrd_id,
            cmm.comment_author_id,
            u.user_nickname AS comment_author_nickname,
            cmm.comment_build_id,
            cmm.comment_text,
            cmm.comment_date
        FROM Comment_thread cmm
        JOIN Users u ON u.user_id = cmm.comment_author_id
        WHERE cmm.comment_thrd_id = $1
        ORDER BY cmm.comment_date ASC
        """,
        thrd_id,
    )

    thread = ThreadRead.model_validate(dict(thread_row))
    comments = [CommentThreadRead.model_validate(dict(r)) for r in comment_rows]
    return thread, comments


# ---------- POST: создать комментарий ----------
@app.post("/thread/{thrd_id}/comment")
async def create_comment(
    request: Request,
    thrd_id: int,
    comment_text: str = Form(...),
    comment_parent_id: int | None = Form(None),
    comment_build_id: int | None = Form(None),
):
    # собираем модель — thrd_id из URL, остальное из формы
    data = CommentThreadCreate(
        comment_thrd_id=thrd_id,
        comment_parent_id=comment_parent_id,
        comment_text=comment_text,
        comment_build_id=comment_build_id,
    )

    text = data.comment_text.strip()

    async def render_with_error(message: str):
        conn = await asyncpg.connect(DSN)
        try:
            thread, comments = await _get_thread_and_comments(conn, thrd_id)
        finally:
            await conn.close()
        if thread is None:
            raise HTTPException(status_code=404, detail="Тред не найден")
        return templates.TemplateResponse(
            request=request,
            name="thread_specific.html",
            context={
                "thread": thread,
                "comments": comments,
                "error": message,
                "form_text": data.comment_text,
                "form_parent_id": data.comment_parent_id,
                "form_build_id": data.comment_build_id,
            },
            status_code=400,
        )

    # ---- валидация текста ----
    if not text:
        return await render_with_error("Комментарий не может быть пустым")
    if len(text) > 5000:
        return await render_with_error("Комментарий слишком длинный (максимум 5000 символов)")

    conn = await asyncpg.connect(DSN)
    try:
        # ---- проверка: родитель принадлежит этому же треду ----
        if data.comment_parent_id is not None:
            parent = await conn.fetchrow(
                "SELECT comment_thrd_id FROM Comment_thread WHERE comment_id = $1",
                data.comment_parent_id,
            )
            if parent is None or parent["comment_thrd_id"] != thrd_id:
                await conn.close()
                return await render_with_error(
                    "Родительский комментарий не найден в этом треде"
                )

        # ---- INSERT ----
        try:
            new_id = await conn.fetchval(
                """
                INSERT INTO Comment_thread
                    (comment_parent_id, comment_thrd_id, comment_author_id,
                     comment_build_id, comment_text)
                VALUES ($1, $2, $3, $4, $5)
                RETURNING comment_id
                """,
                data.comment_parent_id,
                data.comment_thrd_id,
                TEST_AUTHOR_ID,
                data.comment_build_id,
                text,
            )
        except asyncpg.ForeignKeyViolationError:
            await conn.close()
            return await render_with_error(
                f"Сборка с ID {data.comment_build_id} не найдена в базе"
                if data.comment_build_id is not None
                else "Ошибка привязки к внешнему ключу"
            )
    finally:
        try:
            await conn.close()
        except Exception:
            pass

    # редиректим на тред с якорем на новый комментарий
    return RedirectResponse(url=f"/thread/{thrd_id}#comment-{new_id}", status_code=303)

@app.get('/hub', response_class=HTMLResponse)
def hub_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name='hub.html'
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8080)