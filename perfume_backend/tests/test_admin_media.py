from app.models import ProfileAvatar

def test_admin_media_upload_avatar(client, admin_headers, db):
    file_data = {"file": ("media_avatar.jpg", b"media-avatar-bytes", "image/jpeg")}
    response = client.post(
        "/api/v1/admin/media/avatar?gender=Unisex",
        files=file_data,
        headers=admin_headers
    )
    assert response.status_code == 200
    assert response.json()["gender"] == "Unisex"
    assert "mock_image.jpg" in response.json()["image_url"]

    # Verify exists in DB
    avatar_id = response.json()["id"]
    avatar = db.query(ProfileAvatar).filter(ProfileAvatar.id == avatar_id).first()
    assert avatar is not None
    assert avatar.gender == "Unisex"


def test_admin_media_list_and_toggle(client, admin_headers, db):
    # Setup avatar
    avatar = ProfileAvatar(gender="male", image_url="http://media.jpg", is_active=True)
    db.add(avatar)
    db.commit()

    # List media avatars
    response = client.get("/api/v1/admin/media/avatars", headers=admin_headers)
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == avatar.id

    # Toggle avatar status via PATCH
    response = client.patch(f"/api/v1/admin/media/avatar/{avatar.id}?is_active=false", headers=admin_headers)
    assert response.status_code == 200
    assert response.json() == {"message": "Avatar updated"}

    db.refresh(avatar)
    assert avatar.is_active is False
