"""Excel 导入导出 API：教师/班级/教室/课程 批量导入与模板下载"""
import io

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
from openpyxl import Workbook, load_workbook
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import (
    Class, Classroom, Course, CourseClass, CourseTeacher, Semester, Teacher,
)

router = APIRouter(prefix="/api/io", tags=["io"])

# 模板列定义：{列名: (目标字段, 必填)}
TEMPLATES = {
    "teachers": {
        "姓名": ("name", True), "工号": ("emp_no", False), "教研室": ("department", False),
        "职称": ("title", False), "邮箱": ("email", False),
    },
    "classes": {
        "班级名称": ("name", True), "专业": ("major", False),
        "年级": ("grade", False), "人数": ("student_count", False),
    },
    "classrooms": {
        "教室名称": ("name", True), "楼栋": ("building", False), "容量": ("capacity", True),
        "类型": ("room_type", False), "校区": ("campus", False),
    },
    "courses": {
        "课程号": ("course_no", True), "课程名称": ("name", True), "学分": ("credit", False),
        "总学时": ("total_hours", True), "周学时": ("weekly_hours", True),
        "连排节数": ("block_len", False), "周模式": ("week_mode", False),
        "起始周": ("week_start", False), "结束周": ("week_end", False),
        "教室类型": ("room_type_req", False), "班级ID(逗号分隔)": ("class_ids", True),
        "教师ID(逗号分隔)": ("teacher_ids", True),
    },
}

TEMPLATE_SAMPLES = {
    "teachers": [
        ["张三", "T1001", "计算机系", "副教授", "zhangsan@univ.edu.cn"],
        ["李四", "T1002", "软件工程系", "讲师", "lisi@univ.edu.cn"],
    ],
    "classes": [
        ["计科2301", "计算机科学与技术", "2023", 45],
        ["软工2301", "软件工程", "2023", 40],
    ],
    "classrooms": [
        ["主楼 101", "主教学楼", 60, "多媒体教室", "本校区"],
        ["实验楼 302", "信息实验楼", 45, "机房", "本校区"],
    ],
    "courses": [
        ["CS101", "数据结构与算法", 3.5, 48, 4, 2, "全部", 1, 16, "机房", "1,2", "1"],
        ["CS102", "操作系统原理", 3.0, 48, 3, 3, "起止周", 1, 16, "多媒体", "1", "2"],
    ],
}

ROOM_TYPE_MAP = {
    "普通": "NORMAL", "普通教室": "NORMAL", "多媒体": "MULTIMEDIA",
    "多媒体教室": "MULTIMEDIA", "机房": "COMPUTER", "实验室": "LAB",
    "体育馆": "GYM", "操场": "GYM",
}
WEEK_MODE_MAP = {"全部": "ALL", "起止周": "RANGE", "单周": "ODD", "双周": "EVEN", "自定义": "LIST"}


@router.get("/template/{kind}")
def download_template(kind: str):
    """下载指定类型的 Excel 导入模板"""
    if kind not in TEMPLATES:
        raise HTTPException(400, f"不支持的模板类型: {kind}")
    
    wb = Workbook()
    ws = wb.active
    ws.title = "导入模板"
    
    headers = list(TEMPLATES[kind].keys())
    ws.append(headers)
    
    # 填充示例数据
    samples = TEMPLATE_SAMPLES.get(kind, [])
    for row in samples:
        ws.append(row)
        
    out = io.BytesIO()
    wb.save(out)
    out.seek(0)
    
    return Response(
        content=out.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="template_{kind}.xlsx"'},
    )


@router.post("/import/{kind}")
async def import_excel(kind: str, semester_id: int | None = None,
                       file: UploadFile = File(...),
                       db: Session = Depends(get_db), _=Depends(get_current_user)):
    if kind not in TEMPLATES:
        raise HTTPException(400, f"不支持的导入类型: {kind}，可选 {list(TEMPLATES.keys())}")
    content = await file.read()
    try:
        wb = load_workbook(io.BytesIO(content), data_only=True)
    except Exception:
        raise HTTPException(400, "无法解析 Excel 文件")
    ws = wb.active
    headers = [c.value for c in ws[1]]
    col_map = TEMPLATES[kind]

    rows, errors = [], []
    for r_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        if not any(row):
            continue  # 跳过全空行
        record = {}
        ok = True
        for col_idx, h in enumerate(headers):
            if h in col_map:
                field, required = col_map[h]
                val = row[col_idx] if col_idx < len(row) else None
                if required and val in (None, ""):
                    errors.append(f"第{r_idx}行：{h} 不能为空")
                    ok = False
                record[field] = val
        if ok:
            rows.append(record)

    if errors:
        return {"success": 0, "errors": errors[:50]}

    created = 0
    try:
        if kind == "teachers":
            for r in rows:
                db.add(Teacher(name=str(r["name"]).strip(),
                               emp_no=str(r.get("emp_no") or "").strip() or None,
                               department=r.get("department"),
                               title=r.get("title"),
                               email=r.get("email")))
                created += 1
        elif kind == "classes":
            for r in rows:
                db.add(Class(name=str(r["name"]).strip(), major=r.get("major"),
                             grade=str(r.get("grade") or "").strip() or None,
                             student_count=int(r.get("student_count") or 0)))
                created += 1
        elif kind == "classrooms":
            for r in rows:
                rtype = ROOM_TYPE_MAP.get(str(r.get("room_type") or "").strip(), "NORMAL")
                db.add(Classroom(name=str(r["name"]).strip(), building=r.get("building"),
                                 capacity=int(r["capacity"]), room_type=rtype,
                                 campus=r.get("campus")))
                created += 1
        elif kind == "courses":
            if not semester_id:
                raise HTTPException(400, "导入课程需要 semester_id 参数")
            for r in rows:
                wm = WEEK_MODE_MAP.get(str(r.get("week_mode") or "").strip(), "ALL")
                class_ids = [int(str(x).strip()) for x in str(r.get("class_ids") or "").split(",") if str(x).strip().isdigit()]
                teacher_ids = [int(str(x).strip()) for x in str(r.get("teacher_ids") or "").split(",") if str(x).strip().isdigit()]
                bl = int(r.get("block_len") or 2)
                wh = int(r["weekly_hours"])
                c = Course(
                    semester_id=semester_id, course_no=str(r["course_no"]).strip(),
                    name=str(r["name"]).strip(),
                    credit=float(r.get("credit") or 0),
                    total_hours=int(r["total_hours"]), weekly_hours=wh,
                    class_count=max(1, round(wh / bl)), class_size=0,
                    room_type_req=r.get("room_type_req") or None, block_len=bl,
                    week_mode=wm,
                    week_start=int(r["week_start"]) if r.get("week_start") not in (None, "") else None,
                    week_end=int(r["week_end"]) if r.get("week_end") not in (None, "") else None,
                )
                db.add(c)
                db.flush()
                total_size = 0
                for cid in class_ids:
                    db.add(CourseClass(course_id=c.id, class_id=cid))
                    cl = db.get(Class, cid)
                    if cl:
                        total_size += cl.student_count or 0
                for tid in teacher_ids:
                    db.add(CourseTeacher(course_id=c.id, teacher_id=tid))
                c.class_size = total_size
                created += 1
        db.commit()
        return {"success": created, "errors": []}
    except Exception as e:
        db.rollback()
        return {"success": 0, "errors": [f"导入失败：{e}"]}
