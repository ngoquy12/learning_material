---
title: NodeJS, Express 4 và MySQL 8 (CommonJS, mysql2, zod, bcryptjs, jsonwebtoken, Vitest, Supertest)
match: node, nodejs, express, mysql
---

- Phiên bản ghim: Express 4.21.2 (không dùng Express 5), mysql2 3.11.5, zod 3.24.1, bcryptjs 2.4.3, jsonwebtoken 9.0.2, Vitest 3.1.4, Supertest 7.0.0. Dự án dùng CommonJS (`require`, `module.exports`); không `class`, không `this`.
- `src/app.js` xuất `app` KHÔNG gọi `listen`; `src/server.js` mới gọi `listen`. Test dùng Supertest gọi thẳng `app`.
- Phân trang dùng `pool.query` với `LIMIT ? OFFSET ?`; `pool.execute` với `LIMIT ?` báo `ER_WRONG_ARGUMENTS` trên MySQL 8.0.45 và mysql2 3.11.5. `pool.execute` với `IN (?)` và mảng trả 0 dòng mà không báo lỗi: tránh.
- `SUM` và `AVG` trả DECIMAL (chuỗi); bật `decimalNumbers: true` trong `createPool` để nhận số. `TIMESTAMP` trả đối tượng `Date`.
- Truy vấn luôn tham số hóa bằng `?`; tên cột sắp xếp lấy từ danh sách trắng, không nối chuỗi.
- Route `async` trong Express 4 không tự bắt lỗi: dùng `try/catch` với `next(error)` hoặc `asyncHandler`. `express.json()` phải khai báo trước router, nếu không `req.body` là `undefined`.
- Giao dịch: `getConnection`, `beginTransaction`, `commit` hoặc `rollback`, và `release` trong `finally`; thiếu `release` làm pool cạn kết nối.
- JWT: `sub` là chuỗi (`String(id)`), đọc lại bằng `Number(payload.sub)`; không đưa thông tin bí mật vào payload; không trả `passwordHash`. `bcryptjs` dùng số vòng nhỏ trong test (`BCRYPT_ROUNDS=4`).
- Cơ sở dữ liệu thử có tên kết thúc bằng `_test` và `resetDatabase()` từ chối chạy nếu tên không đúng; `fileParallelism: false` trong Vitest vì các tệp test dùng chung một cơ sở dữ liệu.
- Bộ đếm `express-rate-limit` là riêng cho từng tệp test: test khác ký token trực tiếp thay vì gọi `/auth/login`.
