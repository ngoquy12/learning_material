---
title: Web Backend và ORM (FastAPI, SQLAlchemy, Pydantic)
match: fastapi, sqlalchemy, pydantic
---

- Khi bắt ngoại lệ cơ sở dữ liệu (ví dụ `IntegrityError`) trong API, luôn `db.rollback()` trước khi trả phản hồi lỗi.
- Tiêm phiên cơ sở dữ liệu bằng dependency hoặc context manager (`db: AsyncSession = Depends(get_db)`).
- Schema đầu vào dạng danh sách khai báo giới hạn (`Field(..., min_items=1)` cho các mục quiz); schema bài thực hành có sub-schema rõ cho `objectives`, `steps`, `checklist`.
