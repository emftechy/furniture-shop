import cloudinary.uploader

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 100
URL = "https://res.cloudinary.com/demo/image/upload/v1/furniture/desk.png"


def fake_cloudinary(monkeypatch):
    calls = []

    def fake_upload(file, **options):
        calls.append(options)
        return {"secure_url": URL}

    monkeypatch.setattr(cloudinary.uploader, "upload", fake_upload)
    return calls


def post_file(client, headers, content=PNG, content_type="image/png", name="desk.png"):
    return client.post("/admin/uploads", files={"file": (name, content, content_type)}, headers=headers)


def test_admin_can_upload_an_image(client, admin_headers, monkeypatch):
    calls = fake_cloudinary(monkeypatch)
    response = post_file(client, admin_headers)
    assert response.status_code == 201, response.text
    assert response.json() == {"url": URL}
    assert calls[0]["folder"] == "furniture"


def test_upload_needs_an_admin(client, user_headers, monkeypatch):
    fake_cloudinary(monkeypatch)
    assert post_file(client, user_headers).status_code == 403
    assert post_file(client, {}).status_code == 401


def test_wrong_file_type_is_rejected(client, admin_headers, monkeypatch):
    fake_cloudinary(monkeypatch)
    assert post_file(client, admin_headers, b"hello", "text/plain", "a.txt").status_code == 400


def test_fake_image_is_rejected(client, admin_headers, monkeypatch):
    fake_cloudinary(monkeypatch)
    # Claims to be a PNG but the bytes are plain text.
    assert post_file(client, admin_headers, b"<script>alert(1)</script>").status_code == 400


def test_huge_image_is_rejected(client, admin_headers, monkeypatch):
    fake_cloudinary(monkeypatch)
    big = b"\x89PNG\r\n\x1a\n" + b"0" * (5 * 1024 * 1024 + 10)
    assert post_file(client, admin_headers, big).status_code == 413
