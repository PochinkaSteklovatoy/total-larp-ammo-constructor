from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, Response
from starlette.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from typing import Annotated
from pathlib import Path
import asyncpg
from math import pi as PI

# Дико извиняюсь за программу-монолитник, я торопился

# Классы
# Я пытался импортировать библиотеку классов целиком, но программа по какой-то причине
# крашится, если не написать импортируемые классы напрямую
from program.data_classes import (Users,
                                  ThreadRead,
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
                                  AmmoBuildRead)

app = FastAPI()

templates = Jinja2Templates(directory="templates")

# А это пути к плейсхолдеру аватарки для профиля
PLACEHOLDER_PATH = Path("images/default_avatar.jpeg")
PLACEHOLDER_BYTES = PLACEHOLDER_PATH.read_bytes()

# Словарь для сопоставления типов комплектующих их изоражениям на фронте
build_images = {
    'case': {
        'пластик' : Path("images/plastic_shell.png").read_bytes(),
        'бумага' : Path("images/paper_shell.png").read_bytes(),
        'железо' : Path("images/metal_shell.png").read_bytes(),
        'латунь' : Path("images/metal_shell.png").read_bytes()
             },
    'projectile': {
        'дробь' : Path("images/birdshot.png").read_bytes(),
        'картечь' : Path("images/buckshot.png").read_bytes(),
        'подкалиберная пуля' : Path("images/sub_caliber_bullet.png").read_bytes(),
        'калиберная пуля' : Path("images/caliber_bullet.png").read_bytes()
    },
    'wad_n_cup': {
        "пыж-обтюратор" : Path("images/wad.png").read_bytes(),
        "пыж" : Path("images/wad.png").read_bytes(),
        "пыж-контейнер" : Path("images/wadcup.png").read_bytes(),
        "контейнер" : Path("images/cup.png").read_bytes()
    },
    'primer': {
        'primer' : Path("images/primer.png").read_bytes()
    },
    'powder': {
        'powder' : Path("images/powder.png").read_bytes()
    }
}

# Словарь для фильтров таблиц комплектующих при "сборке" патрона
build_filters = {
    "caliber" : [".410/65", ".410/70", ".410/76",
                 "10/70",
                 "12/65", "12/70", "12/76", "12/89",
                 "16/65",
                 "16/70",
                 "20/65", "20/70", "20/76",
                 "24/65",
                 "28/70",
                 "32/70"],
    "case" : ["пластик", "бумага", "железо", "латунь"],
    "projectile" : ["дробь", "картечь", "подкалиберная пуля", "калиберная пуля"],
    "primer_slot_type" : ["еврокапсюль", "жевело", "цбо"]
}

# Это путь к базе данных на PostgreSQL
DSN = "postgresql://postgres:admin@127.0.0.1:5432/db_course_ammo_constructor"

# Это ID тестового пользователя, от лица которого производятся все операции
# т.к. авторизацию с хешированием паролей через pwdlib и поддержание подключения через sessionMiddleware
# реализовать я хотел, но не успел :(
TEST_AUTHOR_ID = 51
TEST_AUTHOR_NICKNAME = 'TEST_USER'


@app.get('/profile/{username}', response_class=HTMLResponse)
async def profile_page(request: Request, username):
    conn = await asyncpg.connect(DSN)
    try:
        user_info_row = await conn.fetchrow(
            """
            SELECT
            user_id,
            user_nickname,
            user_status
            FROM users
            WHERE user_nickname = $1
            """,
            username
        )
        user_threads_row = await conn.fetch(
            """
            SELECT
            t.thrd_id,
            t.thrd_author_id,
            u.user_nickname AS thrd_author_nickname,
            t.thrd_build_id,
            t.thrd_text,
            t.thrd_date
            FROM thread t
            JOIN users u ON u.user_id = t.thrd_author_id
            WHERE u.user_nickname = $1
            """,
            username
        )
        user_builds_row = await conn.fetch(
            """
            SELECT *
            FROM ammo_build_view
            WHERE build_author_nickname = $1
            """,
            username
        )
    finally:
        await conn.close()

    user_info = Users.model_validate(dict(user_info_row))
    user_threads = [ThreadRead.model_validate(dict(row)) for row in user_threads_row]
    user_builds = [AmmoBuildRead.model_validate(dict(row)) for row in user_builds_row]
    return templates.TemplateResponse(
        request=request,
        name='profile.html',
        context={
            'user_info': user_info,
            'user_threads': user_threads,
            'user_builds': user_builds
        }
    )

@app.get('/avatar/{username}')
async def profile_avatar(username):
    return Response(
        content=PLACEHOLDER_BYTES,
        media_type="image/jpeg"
    )

@app.get('/constructor/images/{part}/{part_type}')
def get_constructor_image(part: str, part_type: str):
    # .get() возвращает None и если ключа нет, и если значение по ключу — None
    data = (build_images.get(part) or {}).get(part_type)

    if data is None:
        # вариант 1 — 404 (видно в DevTools → Network)
        raise HTTPException(status_code=404, detail=f"Изображение {part}/{part_type} не найдено")
        # вариант 2 — прозрачный PNG (никакого «битого» значка)

    return Response(content=data, media_type='image/png')

@app.get('/constructor/pool', response_class=HTMLResponse)
async def constructor_view_all(request: Request):
    conn = await asyncpg.connect(DSN)
    try:
        build_rows = await conn.fetch(
            "SELECT * FROM ammo_build_view"
        )
    finally:
        await conn.close()
    builds = [AmmoBuildRead.model_validate(dict(row)) for row in build_rows]
    return templates.TemplateResponse(request=request,
                                      name='constructor_pool.html',
                                      context={'builds': builds})


@app.get('/constructor/view/{build_id}', response_class=HTMLResponse)
async def constructor_view_page(request: Request, build_id: int):
    conn = await asyncpg.connect(DSN)
    try:
        build_row = await conn.fetchrow(
            """
            SELECT *
            FROM ammo_build_view
            WHERE build_id = $1
            """,
            build_id
        )
        p_mass_row = await conn.fetchrow(
            """
            SELECT
            ab.build_id,
            ab.build_powder_height,
            cc.case_width AS diameter,
            po.powd_density AS powder_density
            FROM ammo_build ab
            JOIN cartridge_case cc ON cc.cartridge_case_id = ab.build_cartridge_case_id
            JOIN powder po ON po.powder_id = ab.build_powder_id
            WHERE ab.build_id = $1
            """,
            build_id
        )
    finally:
        await conn.close()

    if build_row is None:
        raise HTTPException(status_code=404, detail="Сборка не найдена")
    if p_mass_row is None:
        raise HTTPException(status_code=404, detail="Данные для расчёта не найдены")

    build = AmmoBuildRead.model_validate(dict(build_row))

    # Физические вычисления навески (массы) пороха
    p_mass = dict(p_mass_row)
    powder_height = float(p_mass['build_powder_height'])
    diameter = float(p_mass['diameter']) / 10
    powder_density = float(p_mass['powder_density'])
    powder_mass = round(PI * (diameter ** 2) / 4 * powder_height * powder_density, 2)

    return templates.TemplateResponse(
        request=request,
        name='constructor_view.html',
        context={'build' : build, 'powder_mass' : powder_mass}
    )

# @app.get('/constructor/redactor/{build_id}', response_class=HTMLResponse)
# async def constructor_view_page(request: Request, build_id):
#     return templates.TemplateResponse(
#         request=request,
#         name='constructor_redactor.html',
#         context={'source_build_id' : build_id}
#     )

@app.get('/constructor/redactor/new_build', response_class=HTMLResponse)
#f_чётотам - это параметры фильтрации.
async def constructor_redactor_new_build(request: Request,
                                        f_caliber: str | None = None,
                                        f_case_material: str | None = None,
                                        f_primer_slot_type: str | None = None,
                                        f_projectile_type: str | None = None,
                                        ):
    # «пустая строка» из query → None, чтобы фильтр «Любой» работал
    f_caliber = f_caliber or None
    f_case_material = f_case_material or None
    f_primer_slot_type = f_primer_slot_type or None
    f_projectile_type = f_projectile_type or None
    conn = await asyncpg.connect(DSN)
    try:
        caliber_rows = await conn.fetch(
            """
            SELECT * 
            FROM caliber_view
            WHERE ($1::text IS NULL OR caliber_name = $1)
            """,
            f_caliber
        )
        case_rows = await conn.fetch(
            """
            SELECT * 
            FROM cartridge_case_view
            WHERE ($1::text IS NULL OR case_caliber = $1)
            AND ($2::text IS NULL OR case_material = $2)
            AND ($3::text IS NULL OR case_primer_slot = $3)
            """,
            f_caliber,
            f_case_material,
            f_primer_slot_type
        )
        projectile_rows = await conn.fetch(
            """
            SELECT *
            FROM projectile_view
            WHERE ($1::text IS NULL OR proj_caliber = $1) AND ($2::text IS NULL OR proj_type = $2)
            """,
            f_caliber,
            f_projectile_type
        )
        powder_rows = await conn.fetch("SELECT * FROM powder_view")
        primer_rows = await conn.fetch(
            """
            SELECT *
            FROM primer_view
            WHERE ($1::text IS NULL OR prim_slot_type = $1)
            """,
            f_primer_slot_type
        )
        wadcup_rows = await conn.fetch(
            """
            SELECT *
            FROM wad_n_cup_view
            WHERE wad_type IN ('пыж-обтюратор', 'пыж', 'пыж-контейнер')
            """
        )
        cup_rows = await conn.fetch(
            """
            SELECT *
            FROM wad_n_cup_view
            WHERE wad_type = 'контейнер'
            """
        )
    finally:
        await conn.close()
    caliber = [Caliber.model_validate(dict(row)) for row in caliber_rows]
    case = [CartridgeCase.model_validate(dict(row)) for row in case_rows]
    projectile = [Projectile.model_validate(dict(row)) for row in projectile_rows]
    powder = [Powder.model_validate(dict(row)) for row in powder_rows]
    primer = [Primer.model_validate(dict(row)) for row in primer_rows]
    wadcup = [Wad_n_cup.model_validate(dict(row)) for row in wadcup_rows]
    cup = [Wad_n_cup.model_validate(dict(row)) for row in cup_rows]
    return templates.TemplateResponse(
        request=request,
        name='constructor_redactor.html',
        context={
            'caliber': caliber,
            'case': case,
            'projectile': projectile,
            'powder': powder,
            'primer': primer,
            'wadcup': wadcup,
            'cup': cup,
            'filters': build_filters
        }
    )

def _num(row, key: str) -> float:
    """Безопасно достать число из asyncpg Record: None / отсутствие ключа → 0.0."""
    if row is None:
        return 0.0
    return float(row[key] or 0)


@app.post("/constructor/redactor/new_build")
async def constructor_redactor_new_build_submit(
    request: Request,
    build_name: str = Form(...),
    cartridge_case_id: int = Form(...),
    projectile_id: int = Form(...),
    powder_id: int = Form(...),
    primer_id: int = Form(...),
    wad_id: int = Form(...),
    cup_id: int | None = Form(None),
):
    build_name = build_name.strip()
    if not build_name:
        raise HTTPException(400, "Название сборки не может быть пустым")
    if len(build_name) > 100:
        raise HTTPException(400, "Название сборки слишком длинное (макс. 100 символов)")

    conn = await asyncpg.connect(DSN)
    try:
        # ---------- калибр берём из выбранной гильзы ----------
        build_caliber_id = await conn.fetchval(
            "SELECT case_caliber_id FROM Cartridge_case WHERE cartridge_case_id = $1",
            cartridge_case_id,
        )
        if build_caliber_id is None:
            raise HTTPException(400, "Гильза не найдена или у неё не указан калибр")

        # ---------- данные для расчётов ----------
        find_case_wcwd = await conn.fetchrow(
            "SELECT case_weight, case_cost, case_width "
            "FROM cartridge_case WHERE cartridge_case_id = $1",
            cartridge_case_id,
        )
        find_proj_wc = await conn.fetchrow(
            "SELECT proj_weight, proj_cost FROM projectile WHERE projectile_id = $1",
            projectile_id,
        )
        find_prim_wc = await conn.fetchrow(
            "SELECT prim_weight, prim_cost FROM primer WHERE primer_id = $1",
            primer_id,
        )
        find_wad_wc = await conn.fetchrow(
            "SELECT wad_weight, wad_cost FROM wad_n_cup WHERE wad_n_cup_id = $1",
            wad_id,
        )

        # контейнер опционален — не делаем запрос, если не выбран
        find_cup_wc = None
        if cup_id is not None:
            find_cup_wc = await conn.fetchrow(
                "SELECT wad_weight, wad_cost FROM wad_n_cup WHERE wad_n_cup_id = $1",
                cup_id,
            )

        powd_den_row = await conn.fetchrow(
            "SELECT powd_density, powd_cost FROM powder WHERE powder_id = $1",
            powder_id,
        )

        # ---------- распаковка чисел (None → 0.0) ----------
        s_case_w = _num(find_case_wcwd, 'case_weight')
        s_case_c = _num(find_case_wcwd, 'case_cost')
        s_proj_w = _num(find_proj_wc,   'proj_weight')
        s_proj_c = _num(find_proj_wc,   'proj_cost')
        s_prim_w = _num(find_prim_wc,   'prim_weight')
        s_prim_c = _num(find_prim_wc,   'prim_cost')
        s_wad_w  = _num(find_wad_wc,    'wad_weight')
        s_wad_c  = _num(find_wad_wc,    'wad_cost')
        s_cup_w  = _num(find_cup_wc,    'wad_weight')   # None → 0.0
        s_cup_c  = _num(find_cup_wc,    'wad_cost')     # None → 0.0

        # ---------- геометрия и порох ----------
        powder_height = 2.0                                    # заглушка

        diameter       = _num(find_case_wcwd, 'case_width') / 10   # мм → см
        powder_density = _num(powd_den_row,   'powd_density')      # г/см³
        powder_price_per_gram = _num(powd_den_row, 'powd_cost') / 1000  # руб/кг → руб/г

        powder_mass = round(PI * (diameter ** 2) / 4 * powder_height * powder_density, 2)
        powder_cost = round(powder_mass * powder_price_per_gram, 2)

        # ---------- итоги ----------
        total_weight = round(sum([s_case_w, s_proj_w, s_prim_w,
                                  s_wad_w, s_cup_w, powder_mass]), 3)
        total_cost   = round(sum([s_case_c, s_proj_c, s_prim_c,
                                  s_wad_c, s_cup_c, powder_cost]), 2)

        # ---------- INSERT ----------
        new_id = await conn.fetchval(
            """
            INSERT INTO Ammo_build
                (build_name, build_author_id, build_caliber_id,
                 build_cartridge_case_id, build_projectile_id,
                 build_powder_id, build_primer_id,
                 build_wad_or_wadcup_id, build_cup_id,
                 build_powder_height, build_weight, build_cost)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
            RETURNING build_id
            """,
            build_name,
            TEST_AUTHOR_ID,
            build_caliber_id,
            cartridge_case_id,
            projectile_id,
            powder_id,
            primer_id,
            wad_id,
            cup_id,
            powder_height,
            total_weight,
            total_cost,
        )
    finally:
        await conn.close()

    return RedirectResponse(url=f"/constructor/view/{new_id}", status_code=303)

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