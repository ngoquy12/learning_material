"""Lỗi dùng chung của pipeline sinh học liệu."""


class GenerationError(RuntimeError):
    """
    Creator không sinh được nội dung hợp lệ.

    Dùng thay cho việc ghi nội dung mẫu/placeholder rồi báo thành công: nội dung giả
    qua được reviewer (reviewer chỉ đọc cấu trúc) và đến tay học viên như bài thật.
    """


class PrerequisiteBlockedError(ValueError):
    """Buổi vi phạm tuần tự kiến thức nên bị dừng trước khi sinh; phải sửa PM, không phải lỗi của lượt chạy."""

    def __init__(self, message: str, reason: str):
        super().__init__(message)
        self.reason = reason  # một dòng, dùng trong báo cáo cuối và trang rà soát
