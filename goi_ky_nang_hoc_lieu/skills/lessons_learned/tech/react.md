---
title: React 18 (Vite, Vitest, React Testing Library, React Router 6)
match: react, reactjs, vite, vitest
---

- Phiên bản ghim: React 18.3.1, React Router 6.30.1, axios 1.7.9, Vitest 3.1.4. Không tạo dự án bằng `npm create vite@latest` (sinh React bản mới hơn); dùng `package.json` đã ghim.
- Bài chỉ dùng function component, `useState`, `useEffect`, `useReducer`, `useContext`, custom hook. Không dùng `useRef`, `useMemo`, `useCallback`, `React.memo`, class component trong phạm vi chưa dạy.
- Không truyền `async` trực tiếp cho `useEffect` (React cảnh báo và có thể ném lỗi khi unmount): định nghĩa hàm async bên trong rồi gọi.
- `StrictMode` ở `npm run dev` chạy effect hai lần lúc mount: đây là kiểm tra có chủ đích, không phải lỗi.
- Test dùng timer giả với `userEvent` dễ treo: dùng `fireEvent` khi có fake timers. Trả `vi.useRealTimers()` cuối test.
- API giả (`tests/mock-api.js`) chỉ chạy trong Vitest, không nạp được vào `npm run dev`; mã của sinh viên luôn gọi URL thật. Mock không tái hiện vòng lặp vô hạn khi thiếu mảng phụ thuộc: không dùng khẳng định đó trong quiz.
- Cảnh báo "React Router Future Flag" bị lọc trong `tests/setup.js` vì chỉ nói về nâng cấp lên bản 7.
