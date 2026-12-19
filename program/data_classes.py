from pydantic import BaseModel, Field
from datetime import datetime


class Users(BaseModel):
    user_id : int
    user_nickname : str
    user_status : str | None = None

class ThreadRead(BaseModel):
    thrd_id : int
    thrd_author_id : int
    thrd_author_nickname : str
    thrd_build_id : int | None = None
    thrd_text : str
    thrd_date : datetime

class ThreadCreate(BaseModel):
    thrd_build_id: int | None = None
    thrd_text: str = Field(min_length=1, max_length=5000)

class CommentThreadRead(BaseModel):
    comment_id : int
    comment_parent_id : int | None = None
    comment_thrd_id : int
    comment_author_id : int
    comment_author_nickname : str
    comment_build_id : int | None = None
    comment_text : str
    comment_date : datetime

class CommentThreadCreate(BaseModel):
    comment_parent_id : int | None = None
    comment_thrd_id: int
    comment_build_id: int | None = None
    comment_text: str

class Manufacturer(BaseModel):
    manufacturer_id : int
    manufacturer_name : str
    manufacturer_link : str | None = None

class Caliber(BaseModel):
    caliber_id : int
    caliber_wid : str
    caliber_len : int
    caliber_name : str

class CartridgeCase(BaseModel):
    cartridge_case_id : int
    case_manufacturer : str
    case_manufacturer_link : str | None = None
    case_caliber : str
    case_primer_slot : str
    case_model : str
    case_length : float
    case_width : float
    case_material : str
    case_weight : float
    case_cost : float | None = None

class Primer(BaseModel):
    primer_id : int
    prim_manufacturer : str
    prim_manufacturer_link: str | None = None
    prim_slot_type : str
    prim_model : str
    prim_power : str
    prim_weight : float
    prim_cost : float | None = None

class Wad_n_cup(BaseModel):
    wad_n_cup_id : int
    wad_manufacturer : str
    wad_manufacturer_link : str | None = None
    wad_caliber : str
    wad_model : str
    wad_type : str
    wad_weight : float
    wad_cost : float | None = None

class Projectile(BaseModel):
    projectile_id : int
    proj_manufacturer: str
    proj_manufacturer_link : str | None = None
    proj_caliber : str
    proj_model : str
    proj_type : str
    proj_weight : float
    proj_cost : float | None = None

class Powder(BaseModel):
    powder_id : int
    powd_manufacturer : str
    powd_manufacturer_link : str | None = None
    powd_model : str
    powd_density : float
    powd_cost : float | None = None

class AmmoBuildRead(BaseModel):
    build_id : int
    build_name : str
    build_author_id : int
    build_author_nickname : str
    build_caliber : str
    build_cartridge_case_id : int | None = None
    build_case_model : str | None = None
    build_case_type : str | None = None
    build_projectile_id : int | None = None
    build_proj_model : str | None = None
    build_proj_type : str | None = None
    build_powder_id : int | None = None
    build_powd_model : str | None = None
    build_primer_id : int | None = None
    build_prim_model : str | None = None
    build_prim_type : str | None = None
    build_wad_or_wadcup_id : int | None = None
    build_wad_or_wadcup_model : str | None = None
    build_wad_or_wadcup_type : str | None = None
    build_cup_id : int | None = None
    build_cup_model : str | None = None
    build_cup_type : str | None = None
    build_powder_height : float | None = None
    build_weight : float | None = None
    build_cost : float | None = None

