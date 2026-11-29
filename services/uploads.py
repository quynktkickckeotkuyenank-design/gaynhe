"""Lưu ảnh upload (admin + khách review/bill). Chỉ nhận png/jpg/gif/webp và kiểm tra cả nội dung file."""
import os, uuid
from werkzeug.utils import secure_filename
import config

SIGS = (b"\x89PNG", b"\xff\xd8", b"GIF8", b"RIFF")

def save_image(fs):
    ext = os.path.splitext(secure_filename(fs.filename or ""))[1].lower()
    if ext not in config.ALLOWED_EXT:
        return None
    head = fs.stream.read(12); fs.stream.seek(0)
    if not head.startswith(SIGS):
        return None
    name = uuid.uuid4().hex + ext
    os.makedirs(config.UPLOAD_DIR, exist_ok=True)
    fs.save(os.path.join(config.UPLOAD_DIR, name))
    return name

def drop_file(name):
    try:
        os.remove(os.path.join(config.UPLOAD_DIR, name))
    except (OSError, TypeError):
        pass
